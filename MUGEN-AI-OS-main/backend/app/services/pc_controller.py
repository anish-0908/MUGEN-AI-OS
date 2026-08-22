import json
import asyncio
import hashlib
import logging
import os
import re
import subprocess
import time
import pyautogui
from pathlib import Path
from typing import Dict, Any, List, Callable
from backend.app.core.config import settings
from backend.app.utils.screen import screenshot_to_base64
from backend.app.services.llm_service import execute_groq_completion

logger = logging.getLogger("jarvis.pc_controller")

# Initialize pyautogui settings
pyautogui.FAILSAFE = True
COMPOUND_LOCAL_ACTION_RE = re.compile(
    r"\b(and|then|after|download|install|navigate|go to|open website|search for|from that|login|sign in)\b",
    flags=re.IGNORECASE,
)
SIMPLE_APP_RE = re.compile(r"^[\w .+-]+(?:\.exe)?$", flags=re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s\])>\"']+", flags=re.IGNORECASE)
VSCODE_WIN_USER_INSTALLER_URL = "https://code.visualstudio.com/sha/download?build=stable&os=win32-x64-user"
APP_ALIASES = {
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "google chrome browser": "chrome.exe",
    "chrome browser": "chrome.exe",
    "visual studio code": "code",
    "vs code": "code",
    "vscode": "code",
}

def click(x: int, y: int):
    pyautogui.click(x, y)

def type_text(text: str):
    pyautogui.typewrite(text, interval=0.05)

def open_app(name: str):
    app_name = APP_ALIASES.get(name.strip().lower(), name.strip())
    try:
        return subprocess.Popen(app_name)
    except Exception:
        try:
            os.startfile(app_name)
            return None
        except Exception:
            return subprocess.Popen(["cmd", "/c", "start", "", app_name], shell=False)

def open_url(url: str):
    subprocess.Popen(["cmd", "/c", "start", "", url], shell=False)

def _downloads_dir() -> Path:
    return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Downloads"

def _latest_matching_file(directory: Path, patterns: List[str]) -> Path:
    matches = []
    for pattern in patterns:
        matches.extend(directory.glob(pattern))
    files = [path for path in matches if path.is_file()]
    return max(files, key=lambda path: path.stat().st_mtime) if files else Path()

async def _wait_for_latest_matching_file(directory: Path, patterns: List[str], timeout: float = 120.0) -> Path:
    deadline = asyncio.get_running_loop().time() + timeout
    last_seen = Path()
    last_size = -1
    stable_reads = 0

    while asyncio.get_running_loop().time() < deadline:
        latest = _latest_matching_file(directory, patterns)
        if latest:
            try:
                size = latest.stat().st_size
            except OSError:
                size = -1
            if latest == last_seen and size == last_size and size > 0:
                stable_reads += 1
                if stable_reads >= 2:
                    return latest
            else:
                stable_reads = 0
                last_seen = latest
                last_size = size
        await asyncio.sleep(1.0)

    return _latest_matching_file(directory, patterns)

def hotkey(*keys):
    pyautogui.hotkey(*keys)

def scroll(x: int, y: int, amount: int):
    pyautogui.scroll(amount, x=x, y=y)

def _clean_json(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("```")
        for part in parts:
            part_clean = part.strip()
            lines = part_clean.splitlines()
            if lines:
                first_line = lines[0].strip().lower()
                if first_line in ["python", "py", "json", "js", "javascript", "html", "css", "bash", "sh", "node"]:
                    part_clean = "\n".join(lines[1:]).strip()
                elif first_line.startswith("json") or first_line.startswith("python"):
                    part_clean = "\n".join(lines[1:]).strip()
            if part_clean:
                return part_clean
    start_obj = text.find("{")
    start_arr = text.find("[")
    starts = [idx for idx in [start_obj, start_arr] if idx != -1]
    if starts:
        start = min(starts)
        end = max(text.rfind("}"), text.rfind("]"))
        if end > start:
            return text[start:end + 1].strip()
    return text

def _parse_json_or_fallback(raw_text: str, fallback: Dict[str, Any]) -> Dict[str, Any]:
    try:
        cleaned = _clean_json(raw_text or "")
        if not cleaned.strip():
            return fallback
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return fallback

def _extract_url(text: str) -> str:
    match = URL_RE.search(text)
    if not match:
        return ""
    return match.group(0).rstrip(").,]")

def _subprocess_result(command: str, completed: subprocess.CompletedProcess) -> Dict[str, Any]:
    stdout = (completed.stdout or "").strip()
    stderr = (completed.stderr or "").strip()
    fallback = {
        "success": completed.returncode == 0,
        "output": stdout,
        "error": stderr,
        "returncode": completed.returncode,
        "command": command,
        "action_taken": "run_command",
        "verified": True,
    }
    parsed = _parse_json_or_fallback(stdout, fallback)
    if "success" not in parsed:
        parsed["success"] = completed.returncode == 0
    parsed.setdefault("output", stdout)
    parsed.setdefault("error", stderr)
    parsed.setdefault("returncode", completed.returncode)
    parsed.setdefault("command", command)
    parsed.setdefault("action_taken", "run_command")
    parsed.setdefault("verified", True)
    return parsed

def _run_powershell(command: str, timeout: int = 60) -> Dict[str, Any]:
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return _subprocess_result(command, completed)

async def _ask_vision(prompt: str, b64_img: str, max_tokens: int = 300) -> str:
    """Send a screenshot + prompt to the vision model and return raw text."""
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_img}"}}
            ]
        }
    ]
    return await execute_groq_completion(
        model=settings.VISION_MODEL,
        messages=messages,
        temperature=0.2,
        max_tokens=max_tokens
    )

def _hash_image_b64(b64: str) -> str:
    return hashlib.sha1((b64 or "").encode("utf-8")).hexdigest()

async def wait_for_screen_stable(
    screenshot_fn: Callable[[], str],
    timeout: float = 8.0,
    poll_interval: float = 0.35,
    stable_reads: int = 2,
) -> str:
    """Return the latest screenshot after the screen stops changing or timeout."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    last_hash = None
    stable_count = 0
    b64 = screenshot_fn()

    while loop.time() < deadline:
        current_hash = _hash_image_b64(b64)
        if current_hash == last_hash:
            stable_count += 1
            if stable_count >= stable_reads:
                return b64
        else:
            stable_count = 0

        last_hash = current_hash
        await asyncio.sleep(poll_interval)
        b64 = screenshot_fn()

    return b64

def _format_history(history: List[Dict[str, Any]], last_n: int = 5) -> str:
    if not history:
        return "(no actions taken yet)"

    lines = []
    for item in history[-last_n:]:
        outcome = "screen changed" if item.get("screen_changed") else "NO VISIBLE CHANGE"
        target = item.get("target") or ""
        reasoning = item.get("reasoning") or ""
        suffix = f" - {reasoning}" if reasoning else ""
        lines.append(f"- step {item.get('step')}: {item.get('action')} -> {target} ({outcome}){suffix}")
    return "\n".join(lines)

ACTION_PROMPT_TEMPLATE = (
    "You are controlling a Windows computer to accomplish this task: '{task}'\n\n"
    "Recent actions and their observed outcomes:\n{history}\n\n"
    "Analyze the whole CURRENT screenshot before choosing the next action. "
    "Choose exactly one atomic GUI action. If a previous action produced "
    "'NO VISIBLE CHANGE', do not repeat the same target blindly; inspect the "
    "screen and choose a better target or a different approach. If the task is "
    "already fully complete, set action to \"done\".\n"
    "Respond ONLY with a JSON object:\n"
    "{{\n"
    "  \"reasoning\": \"one short sentence describing what you see and why this action is next\",\n"
    "  \"action\": \"click|type|open_app|scroll|hotkey|done\",\n"
    "  \"target\": \"description of target element\",\n"
    "  \"value\": \"text/app/keys/scroll amount\",\n"
    "  \"coordinates\": {{\"x\": int, \"y\": int}}\n"
    "}}"
)

VERIFY_PROMPT_TEMPLATE = (
    "Has the task '{task}' been fully completed based on this screenshot?\n"
    "Be strict. Only answer true if the completed state is clearly visible.\n"
    "Respond ONLY with JSON: {{\"done\": boolean, \"reason\": \"brief explanation\"}}"
)

async def _verify_done(task: str) -> Dict[str, Any]:
    b64 = screenshot_to_base64()
    if not b64:
        return {"done": False, "reason": "Failed to capture verification screenshot."}

    raw = await _ask_vision(VERIFY_PROMPT_TEMPLATE.format(task=task), b64, max_tokens=150)
    if not raw or not raw.strip():
        return {"done": False, "reason": "Vision model returned an empty verification response."}

    return _parse_json_or_fallback(
        raw,
        {
            "done": False,
            "reason": "Vision model returned non-JSON verification response.",
            "raw_output": raw,
        },
    )

async def _execute_action(action_data: dict) -> bool:
    """Dispatch a single action dict to pyautogui. Returns False if action unknown."""
    action_type = action_data.get("action")
    value = action_data.get("value", "")
    coords = action_data.get("coordinates") or {}
    try:
        x = int(coords.get("x", 0))
        y = int(coords.get("y", 0))
    except (TypeError, ValueError, AttributeError):
        return False

    if action_type == "click":
        if "x" not in coords or "y" not in coords:
            return False
        click(x, y)
    elif action_type == "type":
        type_text(str(value))
    elif action_type == "open_app":
        open_app(str(value))
    elif action_type == "scroll":
        try:
            amt = int(value)
        except (ValueError, TypeError):
            amt = -3
        scroll(x, y, amt)
    elif action_type == "hotkey":
        if isinstance(value, list):
            keys = [str(k).strip() for k in value]
        else:
            keys = [k.strip() for k in str(value).replace("+", ",").split(",")]
        keys = [k for k in keys if k]
        if not keys:
            return False
        hotkey(*keys)
    else:
        return False
    return True

def _parse_local_pc_task(task: str) -> Dict[str, Any]:
    text = task.strip()
    powershell_match = re.search(
        r"(?:execute|run)\s+(?:a\s+)?powershell\s+command(?:\s+that)?\s+(.+)$",
        text,
        flags=re.IGNORECASE,
    )
    if powershell_match:
        return {"action": "run_powershell", "command": powershell_match.group(1).strip()}

    url = _extract_url(text)
    if url and re.search(r"\b(navigate|go to|open|visit|browse)\b", text, flags=re.IGNORECASE):
        return {"action": "open_url", "url": url}

    lower = text.lower()
    if "vs code" in lower or "visual studio code" in lower or "vscode" in lower:
        if re.search(r"\b(download|download button|windows installer|start the .*download)\b", lower):
            return {"action": "open_url", "url": VSCODE_WIN_USER_INSTALLER_URL}
        if re.search(r"\b(run|launch|start|execute)\b.*\b(installer|setup)\b", lower):
            return {"action": "run_latest_installer", "patterns": ["VSCodeUserSetup*.exe", "VSCodeSetup*.exe"]}

    notepad_match = re.fullmatch(
        r"open\s+notepad(?:\.exe)?(?:\s+and\s+type\s+(.+))?",
        text,
        flags=re.IGNORECASE,
    )
    if notepad_match:
        return {
            "action": "open_notepad_and_type",
            "app": "notepad.exe",
            "text": (notepad_match.group(1) or "").strip().strip("\"'"),
        }

    open_app_match = re.fullmatch(
        r"(?:open|launch|start)\s+(?:the\s+)?(.+?)(?:\s+browser)?",
        text,
        flags=re.IGNORECASE,
    )
    if open_app_match:
        app = open_app_match.group(1).strip().strip("\"'")
        if app.lower().startswith("app "):
            app = app[4:].strip()
        if app and not COMPOUND_LOCAL_ACTION_RE.search(app) and SIMPLE_APP_RE.fullmatch(app):
            return {"action": "open_app", "app": APP_ALIASES.get(app.lower(), app)}

    app_match = re.fullmatch(r"open\s+app\s+(.+)", text, flags=re.IGNORECASE)
    if app_match:
        app = app_match.group(1).strip().strip("\"'")
        if app and not COMPOUND_LOCAL_ACTION_RE.search(app) and SIMPLE_APP_RE.fullmatch(app):
            return {"action": "open_app", "app": APP_ALIASES.get(app.lower(), app)}

    return {}

async def _execute_local_pc_task(parsed: Dict[str, Any], emit_log) -> Dict[str, Any]:
    action = parsed["action"]
    app = parsed.get("app", "")
    if action == "open_app":
        await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Opening {app}..."})
        try:
            open_app(app)
        except Exception as e:
            return {
                "success": False,
                "error": f"Could not open app '{app}': {e}",
                "action_taken": "open_app",
                "verified": True,
                "target": app,
            }
        return {
            "success": True,
            "action_taken": "open_app",
            "verified": True,
            "target": app,
            "summary": f"Opened {app}.",
        }

    if action == "open_notepad_and_type":
        text = parsed.get("text", "")
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Opening Notepad..."})
        open_app(app)
        time.sleep(0.8)
        if text:
            await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Typing {len(text)} character(s) into Notepad..."})
            original_failsafe = pyautogui.FAILSAFE
            try:
                pyautogui.FAILSAFE = False
                type_text(text)
            finally:
                pyautogui.FAILSAFE = original_failsafe
        summary = f"Opened Notepad{f' and typed: {text}' if text else ''}."
        return {
            "success": True,
            "action_taken": "open_notepad_and_type",
            "verified": True,
            "output": text,
            "summary": summary,
        }

    if action == "run_powershell":
        command = parsed.get("command", "")
        if not command:
            return {"success": False, "error": "No PowerShell command was provided.", "action_taken": action, "verified": True}
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Running PowerShell command..."})
        try:
            return _run_powershell(command)
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "PowerShell command timed out.", "command": command, "action_taken": action, "verified": True}
        except Exception as e:
            return {"success": False, "error": str(e), "command": command, "action_taken": action, "verified": True}

    if action == "open_url":
        url = parsed.get("url", "")
        if not url:
            return {"success": False, "error": "No URL was provided.", "action_taken": action, "verified": True}
        await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Opening URL: {url}"})
        try:
            open_url(url)
            return {
                "success": True,
                "action_taken": "open_url",
                "verified": True,
                "target": url,
                "summary": f"Opened URL: {url}",
            }
        except Exception as e:
            return {"success": False, "error": f"Could not open URL '{url}': {e}", "action_taken": action, "verified": True}

    if action == "run_latest_installer":
        downloads = _downloads_dir()
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Waiting for installer download to finish..."})
        installer = await _wait_for_latest_matching_file(downloads, parsed.get("patterns", []))
        if not installer:
            return {
                "success": False,
                "error": f"No matching installer found in {downloads}.",
                "action_taken": action,
                "verified": True,
            }
        await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Running installer: {installer.name}"})
        try:
            os.startfile(str(installer))
            return {
                "success": True,
                "action_taken": "run_latest_installer",
                "verified": False,
                "target": str(installer),
                "summary": f"Started installer: {installer.name}",
            }
        except Exception as e:
            return {"success": False, "error": f"Could not run installer '{installer}': {e}", "action_taken": action, "verified": True}

    return {"success": False, "error": f"Unsupported local PC action: {action}", "action_taken": action, "verified": True}

async def execute_pc_task(task: str, emit_log, max_steps: int = 20) -> Dict[str, Any]:
    """Execute a PC controller task in a vision-action loop until done or max_steps reached."""
    local_task = _parse_local_pc_task(task)
    if local_task:
        local_result = await _execute_local_pc_task(local_task, emit_log)
        if local_task.get("action") != "run_latest_installer" or not local_result.get("success"):
            return local_result
        task = (
            f"{task}\n\n"
            f"The installer has been started from: {local_result.get('target')}. "
            "Continue by using the visible installer window to complete the installation. "
            "Accept normal default options unless a choice is unsafe or asks for credentials."
        )
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Installer started. Continuing with visual setup flow..."})

    history: List[Dict[str, Any]] = []
    no_change_streak = 0
    try:
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Capturing initial screen..."})
        b64 = screenshot_to_base64()
        if not b64:
            return {"success": False, "error": "Failed to capture screenshot"}

        for step in range(1, max_steps + 1):
            await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Step {step}: analysing screen..."})
            raw = await _ask_vision(
                ACTION_PROMPT_TEMPLATE.format(task=task, history=_format_history(history)),
                b64,
                max_tokens=350,
            )
            if not raw or not raw.strip():
                return {"success": False, "error": "Vision model returned an empty action response.", "steps": step, "history": history}
            action_data = _parse_json_or_fallback(raw, {"success": False, "error": "Vision model returned non-JSON action response.", "raw_output": raw})
            if action_data.get("success") is False and action_data.get("error"):
                return {**action_data, "steps": step, "history": history}
            logger.info(f"PC step {step} action: {action_data}")

            action_type = action_data.get("action")
            reasoning = action_data.get("reasoning", "")

            if action_type == "done":
                await emit_log("agent_progress", {"agent": "pc_controller", "message": "Model reports task complete. Verifying..."})
                verify_data = await _verify_done(task)
                if verify_data.get("done"):
                    return {
                        "success": True,
                        "action_taken": "done",
                        "steps": step,
                        "reason": verify_data.get("reason", ""),
                        "history": history,
                    }

                history.append({
                    "step": step,
                    "action": "done_rejected",
                    "target": verify_data.get("reason", ""),
                    "reasoning": reasoning,
                    "screen_changed": False,
                })
                await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Not done yet: {verify_data.get('reason', '')}"})
                continue

            msg = f"Step {step}: {reasoning or action_type} -> {action_data.get('target', '')}"
            await emit_log("agent_progress", {"agent": "pc_controller", "message": msg})
            valid = await _execute_action(action_data)
            if not valid:
                return {"success": False, "error": f"Unknown action type: {action_type}", "steps": step, "history": history}

            await emit_log("agent_progress", {"agent": "pc_controller", "message": "Waiting for UI to settle..."})
            next_b64 = await wait_for_screen_stable(screenshot_to_base64)
            screen_changed = _hash_image_b64(next_b64) != _hash_image_b64(b64)

            history.append({
                "step": step,
                "action": action_type,
                "target": action_data.get("target", ""),
                "reasoning": reasoning,
                "screen_changed": screen_changed,
            })

            if screen_changed:
                no_change_streak = 0
            else:
                no_change_streak += 1
                if no_change_streak >= 3:
                    await emit_log("agent_progress", {"agent": "pc_controller", "message": "No visible progress for 3 steps. Stopping early."})
                    return {
                        "success": False,
                        "error": "No visible screen change after 3 consecutive actions. Likely stuck.",
                        "steps": step,
                        "history": history,
                    }

            b64 = next_b64

        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Max steps reached. Verifying final state..."})
        verify_data = await _verify_done(task)
        return {
            "success": verify_data.get("done", False),
            "reason": verify_data.get("reason", ""),
            "action_taken": history[-1]["action"] if history else "none",
            "steps": max_steps,
            "history": history,
        }

    except Exception as e:
        logger.error(f"execute_pc_task failed: {e}")
        return {"success": False, "error": str(e)}
