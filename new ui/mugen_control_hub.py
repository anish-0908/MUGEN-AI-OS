import sys
import os
import json
import datetime
import subprocess
import time
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings
from PyQt5.QtCore import QUrl, QObject, pyqtSlot, pyqtSignal, Qt
from PyQt5.QtWebChannel import QWebChannel


# Import original companion files
from config import Config
from widget_app import JarvisApp
from game_loop import GameLoop

class MugenBridge(QObject):
    # PyQt signals to communicate events to Javascript
    agentStateChanged = pyqtSignal(bool)
    logAdded = pyqtSignal(str, str, str, str) # timestamp, type, text, status

    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.jarvis_app = None
        self.game_loop = None
        
        # Paths for persistent application state
        self.logs_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "mugen_execution.log"))
        self.settings_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "mugen_settings.json"))
        
        # Initialize log file if empty
        if not os.path.exists(self.logs_path) or os.path.getsize(self.logs_path) == 0:
            self.write_log("System", "system", "Daemon initialized. System ready.", "success")

    def write_log(self, module, type_, text, status="success"):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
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
            logs = []
            if os.path.exists(self.logs_path) and os.path.getsize(self.logs_path) > 0:
                with open(self.logs_path, "r") as f:
                    logs = json.load(f)
            
            # Insert at the beginning of the list
            logs.insert(0, log_entry)
            logs = logs[:100] # Limit cache to 100 items
            
            with open(self.logs_path, "w") as f:
                json.dump(logs, f, indent=2)
        except Exception as e:
            print(f"[Bridge Error] Failed to write log: {e}")
            
        self.logAdded.emit(timestamp, type_, text, status)

    @pyqtSlot(result=bool)
    def isAgentRunning(self):
        return self.jarvis_app is not None and self.jarvis_app.isVisible()

    @pyqtSlot()
    def launchAgent(self):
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

    @pyqtSlot(result=str)
    def getLogs(self):
        try:
            if os.path.exists(self.logs_path) and os.path.getsize(self.logs_path) > 0:
                with open(self.logs_path, "r") as f:
                    return f.read()
        except Exception as e:
            print(f"[Bridge Error] Failed to read logs: {e}")
        return "[]"

    @pyqtSlot()
    def clearLogs(self):
        try:
            with open(self.logs_path, "w") as f:
                json.dump([], f)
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
            
            # Restart backend server to load updated environment settings
            self.parent_window.restart_backend_server()
        except Exception as e:
            print(f"[Bridge Error] Failed to save config: {e}")



class MugenControlHubWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AGENT MUGEN // System Control Hub")
        self.resize(1240, 820)
        
        # Embed WebEngineView
        self.view = QWebEngineView()
        
        # Configure WebEngine security to read local assets (css, js, maps)
        settings = self.view.settings()
        assert settings is not None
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
        page = self.view.page()
        assert page is not None
        page.setWebChannel(self.channel)
        
        # Load local HTML document
        html_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "frontend", "index.html"))
        self.view.load(QUrl.fromLocalFile(html_file))

        # Spawn backend FastAPI subprocess
        self.backend_process = None
        self.start_backend_server()

    def start_backend_server(self):
        """Spawns the LangGraph FastAPI backend server using saved configuration environment variables."""
        if self.backend_process is not None:
            return

        current_dir = os.path.dirname(os.path.abspath(__file__))
        # MUGEN-AI-OS-main backend folder relative path
        backend_dir = os.path.abspath(os.path.join(current_dir, "..", "MUGEN-AI-OS-main"))
        
        env = os.environ.copy()
        env["PYTHONPATH"] = backend_dir

        # Try to read keys & workspace from saved settings
        settings_path = os.path.join(current_dir, "mugen_settings.json")
        if os.path.exists(settings_path) and os.path.getsize(settings_path) > 0:
            try:
                with open(settings_path, "r") as f:
                    config = json.load(f)
                
                # Setup workspace directory
                if config.get("workspacePath"):
                    env["WORKSPACE_DIR"] = os.path.abspath(config.get("workspacePath"))
                
                # Setup API keys
                keys = config.get("keys", {})
                if keys.get("gemini") and not keys.get("gemini").startswith("1234567890"):
                    # Use gemini field as GROQ_API_KEY for Groq model calls in the backend
                    env["GROQ_API_KEY"] = keys.get("gemini")
                if keys.get("tavily"):
                    env["TAVILY_API_KEY"] = keys.get("tavily")
                
                # Map selected model presets to env models in config.py
                agent_model = config.get("agentModel", "custom-local")
                if "gemini" in agent_model:
                    # Cloud Mode via Groq (configured to use Qwen 3.6 as requested)
                    env["ORCHESTRATOR_MODEL"] = "qwen/qwen3.6-27b"
                    env["CODE_MODEL"] = "qwen/qwen3.6-27b"
                    env["FAST_MODEL"] = "llama-3.3-70b-versatile"
                    env["VISION_MODEL"] = "qwen/qwen3.6-27b"
                else:
                    # Local Mode via Ollama
                    env["ORCHESTRATOR_MODEL"] = "llama3.1:8b"
                    env["CODE_MODEL"] = "qwen2.5-coder:7b"
                    env["FAST_MODEL"] = "llama3.2:3b"
            except Exception as e:
                print(f"[Hub Backend Setup] Failed to read config for env vars: {e}")

        # Start python uvicorn
        cmd = [sys.executable, "-m", "uvicorn", "backend.main:socket_app", "--host", "127.0.0.1", "--port", "8001"]
        try:
            self.backend_process = subprocess.Popen(
                cmd,
                cwd=backend_dir,
                env=env,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            self.bridge.write_log("System", "system", "Server Launch // FastAPI & Socket.io backend started on http://127.0.0.1:8001.", "success")
        except Exception as e:
            self.bridge.write_log("System", "system", f"Server Launch Failure // Error: {str(e)}", "danger")

    def stop_backend_server(self):
        """Terminates the FastAPI backend server process."""
        if self.backend_process is not None:
            self.bridge.write_log("System", "system", "Server Stop // Suspending FastAPI backend server process...", "warning")
            try:
                self.backend_process.terminate()
                self.backend_process.wait(timeout=2)
            except Exception:
                try:
                    self.backend_process.kill()
                except Exception:
                    pass
            self.backend_process = None

    def restart_backend_server(self):
        """Restarts the FastAPI backend server to apply settings updates."""
        self.stop_backend_server()
        time.sleep(1)
        self.start_backend_server()

    def closeEvent(self, a0):
        # Shutdown PyQt companion
        if self.bridge.jarvis_app is not None:
            self.bridge.stopAgent()
        # Shutdown backend process
        self.stop_backend_server()
        super().closeEvent(a0)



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
