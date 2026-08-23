import sys
import os
import json
import datetime
import subprocess
import threading
import time
import requests
import socketio
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings
from PyQt5.QtCore import QUrl, QObject, pyqtSlot, pyqtSignal, Qt
from PyQt5.QtWebChannel import QWebChannel

# Import original companion files
from config import Config
from app import JarvisApp
from game_loop import GameLoop

class MugenBridge(QObject):
    # PyQt signals to communicate events to Javascript
    agentStateChanged = pyqtSignal(bool)
    logAdded = pyqtSignal(str, str, str, str) # timestamp, type, text, status
    backendConnectionChanged = pyqtSignal(bool, str)

    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.jarvis_app = None
        self.game_loop = None
        self.backend_url = os.getenv("MUGEN_BACKEND_URL", "http://127.0.0.1:8001")
        self.backend_process = None
        self.socket_client = None
        self.socket_thread = None
        self.socket_connected = False
        self.log_lock = threading.RLock()
        
        # Paths for persistent application state
        self.logs_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "mugen_execution.log"))
        self.settings_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "mugen_settings.json"))
        
        # Initialize log file if empty
        if not os.path.exists(self.logs_path) or os.path.getsize(self.logs_path) == 0:
            self.write_log("System", "system", "Daemon initialized. System ready.", "success")

        self.start_socket_listener()

    def _coerce_log_text(self, value):
        if isinstance(value, str):
            return value
        try:
            return json.dumps(value, ensure_ascii=False)
        except Exception:
            return str(value)

    def _read_logs_unlocked(self):
        if not os.path.exists(self.logs_path) or os.path.getsize(self.logs_path) == 0:
            return []

        with open(self.logs_path, "r", encoding="utf-8") as f:
            raw = f.read().strip()

        if not raw:
            return []

        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, list) else []
        except json.JSONDecodeError:
            decoder = json.JSONDecoder()
            idx = 0
            recovered = []
            while idx < len(raw):
                while idx < len(raw) and raw[idx].isspace():
                    idx += 1
                if idx >= len(raw):
                    break
                try:
                    value, end = decoder.raw_decode(raw, idx)
                except json.JSONDecodeError:
                    break
                if isinstance(value, list):
                    recovered.extend(item for item in value if isinstance(item, dict))
                elif isinstance(value, dict):
                    recovered.append(value)
                idx = end
            return recovered[:100]

    def _write_logs_unlocked(self, logs):
        tmp_path = f"{self.logs_path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, self.logs_path)

    @pyqtSlot(str, str, str, str)
    def write_log(self, module, type_, text, status="success"):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        module = self._coerce_log_text(module)
        type_ = self._coerce_log_text(type_)
        text = self._coerce_log_text(text)
        status = self._coerce_log_text(status)
        log_entry = {
            "timestamp": timestamp,
            "module": module,
            "type": type_,
            "action": text.split(" // ")[0],
            "details": text.split(" // ")[1] if " // " in text else text,
            "status": status
        }
        
        # Append to log list and persist
        try:
            with self.log_lock:
                logs = self._read_logs_unlocked()
                logs.insert(0, log_entry)
                self._write_logs_unlocked(logs[:100])
        except Exception as e:
            print(f"[Bridge Error] Failed to write log: {e}")
            
        self.logAdded.emit(timestamp, type_, text, status)

    def _backend_root(self):
        return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "MUGEN-AI-OS-main"))

    def _request(self, method, path, **kwargs):
        url = f"{self.backend_url}{path}"
        return requests.request(method, url, timeout=15, **kwargs)

    def ensure_backend(self):
        try:
            response = self._request("GET", "/health")
            if response.ok:
                self.backendConnectionChanged.emit(True, self.backend_url)
                return True
        except Exception:
            pass

        backend_root = self._backend_root()
        main_file = os.path.join(backend_root, "backend", "main.py")
        if not os.path.exists(main_file):
            self.write_log("Backend", "system", "Backend Missing // Could not find MUGEN-AI-OS-main backend.", "danger")
            self.backendConnectionChanged.emit(False, self.backend_url)
            return False

        if self.backend_process is None or self.backend_process.poll() is not None:
            self.write_log("Backend", "system", "Backend Startup // Launching FastAPI and Socket.IO service.", "warning")
            self.backend_process = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "backend.main:socket_app", "--host", "127.0.0.1", "--port", "8001"],
                cwd=backend_root,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )

        for _ in range(20):
            try:
                response = self._request("GET", "/health")
                if response.ok:
                    self.backendConnectionChanged.emit(True, self.backend_url)
                    self.write_log("Backend", "system", "Backend Online // API and socket service connected.", "success")
                    self.start_socket_listener()
                    return True
            except Exception:
                time.sleep(0.5)

        self.backendConnectionChanged.emit(False, self.backend_url)
        self.write_log("Backend", "system", "Backend Offline // Service did not respond on port 8001.", "danger")
        return False

    def start_socket_listener(self):
        if self.socket_thread is not None and self.socket_thread.is_alive():
            return
        self.socket_thread = threading.Thread(target=self._socket_worker, daemon=True)
        self.socket_thread.start()

    def _socket_worker(self):
        client = socketio.Client(reconnection=True, reconnection_attempts=0, logger=False, engineio_logger=False)
        self.socket_client = client

        @client.event
        def connect():
            self.socket_connected = True
            self.backendConnectionChanged.emit(True, self.backend_url)
            self.write_log("Backend", "system", "Socket Connected // Live agent events are streaming.", "success")

        @client.event
        def disconnect():
            self.socket_connected = False
            self.backendConnectionChanged.emit(False, self.backend_url)

        @client.on("agent_progress")
        def agent_progress(data):
            agent = data.get("agent", "agent")
            message = data.get("message", "")
            self.write_log(agent, "system", f"Agent Progress // {message}", "success")

        @client.on("approval_needed")
        def approval_needed(data):
            action = data.get("action", "Unknown action")
            risk = data.get("risk", "high")
            self.write_log("Approval", "system", f"Approval Required // {action} ({risk} risk)", "warning")

        @client.on("task_complete")
        def task_complete(data):
            summary = data.get("summary", "Task complete")
            self.write_log("System", "system", f"Task Complete // {summary}", "success")

        @client.on("error")
        def socket_error(data):
            error = data.get("error", str(data))
            self.write_log("Backend", "system", f"Backend Error // {error}", "danger")

        try:
            client.connect(self.backend_url, socketio_path="/socket.io", wait_timeout=3)
            client.wait()
        except Exception:
            self.socket_connected = False
            self.backendConnectionChanged.emit(False, self.backend_url)

    @pyqtSlot(result=bool)
    def isAgentRunning(self):
        return self.jarvis_app is not None and self.jarvis_app.isVisible()

    @pyqtSlot()
    def launchAgent(self):
        self.ensure_backend()
        # Prevent multiple instantiations
        if self.jarvis_app is not None:
            self.jarvis_app.show()
            self.jarvis_app.raise_()
            return
            
        self.write_log("System", "system", "Launch trigger // Initializing companion window...", "success")
        try:
            # Instantiate actual PyQt companion app from app.py
            self.jarvis_app = JarvisApp()
            self.game_loop = GameLoop(self.jarvis_app)
            self.jarvis_app.game_loop = self.game_loop
            self.jarvis_app.show()
            
            # Emit state shift to JavaScript UI
            self.agentStateChanged.emit(True)
            self.write_log("System", "system", "Daemon Session Open // MUGEN-01 went online.", "success")
        except Exception as e:
            self.write_log("System", "system", f"Launch Failure // Error: {str(e)}", "danger")

    @pyqtSlot()
    def stopAgent(self):
        if self.jarvis_app is not None:
            self.write_log("System", "system", "Suspension trigger // Initiating suspension sequence...", "warning")
            try:
                self.jarvis_app.close()
                self.jarvis_app = None
                self.game_loop = None
                
                # Emit state shift to JavaScript UI
                self.agentStateChanged.emit(False)
                self.write_log("System", "system", "Daemon Session Close // MUGEN-01 went offline.", "system")
            except Exception as e:
                self.write_log("System", "system", f"Suspension Failure // Error: {str(e)}", "danger")
        if self.backend_process is not None and self.backend_process.poll() is None:
            self.write_log("Backend", "system", "Backend Shutdown // Stopping UI-managed API process.", "warning")
            self.backend_process.terminate()
            self.backend_process = None
            self.backendConnectionChanged.emit(False, self.backend_url)

    @pyqtSlot(result=str)
    def getLogs(self):
        try:
            with self.log_lock:
                logs = self._read_logs_unlocked()
                self._write_logs_unlocked(logs[:100])
                return json.dumps(logs[:100], ensure_ascii=False)
        except Exception as e:
            print(f"[Bridge Error] Failed to read logs: {e}")
        return "[]"

    @pyqtSlot()
    def clearLogs(self):
        try:
            with self.log_lock:
                self._write_logs_unlocked([])
            self.write_log("System", "system", "Flush Database // Log database cleared.", "warning")
        except Exception as e:
            print(f"[Bridge Error] Failed to flush logs: {e}")

    @pyqtSlot(str, result=str)
    def loadConfig(self, default_val):
        try:
            if os.path.exists(self.settings_path) and os.path.getsize(self.settings_path) > 0:
                with open(self.settings_path, "r") as f:
                    return f.read()
        except Exception as e:
            print(f"[Bridge Error] Failed to load config: {e}")
        return default_val

    @pyqtSlot(str)
    def saveConfig(self, config_str):
        try:
            # Parse configuration payload to log modifications
            new_config = json.loads(config_str)
            old_config = {}
            if os.path.exists(self.settings_path) and os.path.getsize(self.settings_path) > 0:
                with open(self.settings_path, "r") as f:
                    old_config = json.load(f)
            
            with open(self.settings_path, "w") as f:
                f.write(config_str)
                
            # Log specific changes
            if old_config.get("agentName") != new_config.get("agentName"):
                self.write_log("System", "system", f"Identity Shift // Moniker updated to '{new_config.get('agentName')}'", "warning")
            else:
                self.write_log("System", "system", "Config Sync // Settings flushed to persistent storage.", "success")
            self.syncBackendConfig(config_str)
        except Exception as e:
            print(f"[Bridge Error] Failed to save config: {e}")

    @pyqtSlot(str)
    def syncBackendConfig(self, config_str):
        if not self.ensure_backend():
            return
        try:
            response = self._request("POST", "/ui/config", json=json.loads(config_str))
            if response.ok:
                self.write_log("Backend", "system", "Backend Config Sync // UI preferences saved to agent backend.", "success")
            else:
                self.write_log("Backend", "system", f"Backend Config Sync Failed // HTTP {response.status_code}", "danger")
        except Exception as e:
            self.write_log("Backend", "system", f"Backend Config Sync Failed // {str(e)}", "danger")

    @pyqtSlot(str)
    def sendCommand(self, command):
        command = command.strip()
        if not command:
            return
        if not self.ensure_backend():
            return
        try:
            self.write_log("Command", "system", f"Command Submitted // {command}", "warning")
            response = self._request("POST", "/command", json={"command": command})
            if response.ok:
                task_id = response.json().get("task_id", "unknown")
                self.write_log("Backend", "system", f"Task Accepted // Backend task id {task_id}", "success")
            else:
                self.write_log("Backend", "system", f"Command Failed // HTTP {response.status_code}: {response.text}", "danger")
        except Exception as e:
            self.write_log("Backend", "system", f"Command Failed // {str(e)}", "danger")

    @pyqtSlot()
    def approveAction(self):
        if self.ensure_backend():
            self._request("POST", "/approve")
            self.write_log("Approval", "system", "Approval Sent // Pending backend action approved.", "success")

    @pyqtSlot()
    def rejectAction(self):
        if self.ensure_backend():
            self._request("POST", "/reject")
            self.write_log("Approval", "system", "Rejection Sent // Pending backend action rejected.", "warning")

    @pyqtSlot(float)
    def transcribeVoice(self, duration):
        if not self.ensure_backend():
            return
        def worker():
            try:
                self.write_log("Voice", "system", "Voice Capture // Listening for command.", "warning")
                response = self._request("POST", "/voice", json={"duration": duration})
                if response.ok:
                    text = response.json().get("text", "")
                    self.write_log("Voice", "system", f"Voice Transcribed // {text}", "success")
                    if text and not text.lower().startswith("error"):
                        self.sendCommand(text)
                else:
                    self.write_log("Voice", "system", f"Voice Failed // HTTP {response.status_code}: {response.text}", "danger")
            except Exception as e:
                self.write_log("Voice", "system", f"Voice Failed // {str(e)}", "danger")
        threading.Thread(target=worker, daemon=True).start()

    @pyqtSlot(result=str)
    def getBackendStatus(self):
        try:
            response = self._request("GET", "/status")
            if response.ok:
                self.backendConnectionChanged.emit(True, self.backend_url)
                return json.dumps(response.json())
        except Exception:
            pass
        self.backendConnectionChanged.emit(False, self.backend_url)
        return json.dumps({"active": False, "current_tasks": [], "completed": 0, "offline": True})


class MugenControlHubWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AGENT MUGEN // System Control Hub")
        self.resize(1240, 820)
        
        # Embed WebEngineView
        self.view = QWebEngineView()
        
        # Configure WebEngine security to read local assets (css, js, maps)
        settings = self.view.settings()
        settings.setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)
        settings.setAttribute(QWebEngineSettings.LocalStorageEnabled, True)
        
        # Set central widget
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        
        # Establish WebChannel Communication
        self.channel = QWebChannel()
        self.bridge = MugenBridge(self)
        self.channel.registerObject("pybridge", self.bridge)
        self.view.page().setWebChannel(self.channel)
        
        # Load local HTML document
        html_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "frontend", "index.html"))
        self.view.load(QUrl.fromLocalFile(html_file))

    def closeEvent(self, event):
        # If dashboard closes, shutdown the companion as well
        if self.bridge.jarvis_app is not None:
            self.bridge.stopAgent()
        if self.bridge.socket_client is not None:
            try:
                self.bridge.socket_client.disconnect()
            except Exception:
                pass
        if self.bridge.backend_process is not None and self.bridge.backend_process.poll() is None:
            self.bridge.backend_process.terminate()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    
    # Initialize screens Config
    Config.initialize(app)
    
    # Show main control dashboard
    hub = MugenControlHubWindow()
    hub.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
