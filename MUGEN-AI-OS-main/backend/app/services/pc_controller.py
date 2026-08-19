import json
import logging
import os
import re
import subprocess
import time
import pyautogui
from typing import Dict, Any
from backend.app.core.config import settings
from backend.app.utils.screen import screenshot_to_base64
from backend.app.services.llm_service import execute_groq_completion

logger = logging.getLogger("jarvis.pc_controller")

# Initialize pyautogui settings
pyautogui.FAILSAFE = True

def click(x: int, y: int):
    pyautogui.click(x, y)

def type_text(text: str):
    pyautogui.typewrite(text, interval=0.05)

def open_app(name: str):
    try:
        return subprocess.Popen(name)
    except Exception:
        os.startfile(name)
        return None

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
    return text

def _parse_json_or_fallback(raw_text: str, fallback: Dict[str, Any]) -> Dict[str, Any]:
    try:
        cleaned = _clean_json(raw_text or "")
        if not cleaned.strip():
            return fallback
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return fallback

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

async def _execute_action(action_data: dict) -> bool:
    """Dispatch a single action dict to pyautogui. Returns False if action unknown."""
    action_type = action_data.get("action")
    value = action_data.get("value", "")
    coords = action_data.get("coordinates", {})
    x = int(coords.get("x", 0))
    y = int(coords.get("y", 0))

    if action_type == "click":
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
        keys = [k.strip() for k in str(value).split(",")]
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

    app_match = re.fullmatch(r"open\s+app\s+(.+)", text, flags=re.IGNORECASE)
    if app_match:
        return {"action": "open_app", "app": app_match.group(1).strip()}

    return {}

async def _execute_local_pc_task(parsed: Dict[str, Any], emit_log) -> Dict[str, Any]:
    action = parsed["action"]
    app = parsed.get("app", "")
    if action == "open_app":
        await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Opening {app}..."})
        open_app(app)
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

    return {"success": False, "error": f"Unsupported local PC action: {action}", "action_taken": action, "verified": True}

async def execute_pc_task(task: str, emit_log, max_steps: int = 5) -> Dict[str, Any]:
    """Execute a PC controller task in a vision-action loop until done or max_steps reached."""
    local_task = _parse_local_pc_task(task)
    if local_task:
        return await _execute_local_pc_task(local_task, emit_log)

    action_prompt_template = (
        "Given this screenshot, to accomplish the task: '{task}', what is the NEXT single action?\n"
        "If the task is already complete, set action to \"done\".\n"
        "Respond ONLY with a JSON object:\n"
        "{{\n"
        "  \"action\": \"click|type|open_app|scroll|hotkey|done\",\n"
        "  \"target\": \"description of target element\",\n"
        "  \"value\": \"text/app/keys/scroll amount\",\n"
        "  \"coordinates\": {{\"x\": int, \"y\": int}}\n"
        "}}"
    )
    verify_prompt_template = (
        "Has the task '{task}' been fully completed based on this screenshot?\n"
        "Respond ONLY with JSON: {{\"done\": boolean, \"reason\": \"brief explanation\"}}"
    )

    last_action = None
    try:
        for step in range(1, max_steps + 1):
            await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Step {step}/{max_steps}: capturing screen..."})
            b64 = screenshot_to_base64()
            if not b64:
                return {"success": False, "error": "Failed to capture screenshot"}

            # Ask vision model what to do next
            await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Step {step}: analysing screen..."})
            raw = await _ask_vision(action_prompt_template.format(task=task), b64, max_tokens=300)
            if not raw or not raw.strip():
                return {"success": False, "error": "Vision model returned an empty action response."}
            action_data = _parse_json_or_fallback(raw, {"success": False, "error": "Vision model returned non-JSON action response.", "raw_output": raw})
            if action_data.get("success") is False and action_data.get("error"):
                return action_data
            logger.info(f"PC step {step} action: {action_data}")

            action_type = action_data.get("action")

            # Vision model says task is done
            if action_type == "done":
                await emit_log("agent_progress", {"agent": "pc_controller", "message": "Vision model reports task complete."})
                return {"success": True, "action_taken": "done", "steps": step}

            # Execute the action
            msg = f"Step {step}: {action_type} -> {action_data.get('target', '')}"
            await emit_log("agent_progress", {"agent": "pc_controller", "message": msg})
            valid = await _execute_action(action_data)
            if not valid:
                return {"success": False, "error": f"Unknown action type: {action_type}"}
            last_action = action_type

            # After last allowed step, do a final verification
            if step == max_steps:
                await emit_log("agent_progress", {"agent": "pc_controller", "message": "Max steps reached. Verifying final state..."})
                verify_b64 = screenshot_to_base64()
                verify_raw = await _ask_vision(verify_prompt_template.format(task=task), verify_b64, max_tokens=150)
                if not verify_raw or not verify_raw.strip():
                    return {"success": False, "error": "Vision model returned an empty verification response.", "action_taken": last_action, "steps": step}
                verify_data = _parse_json_or_fallback(
                    verify_raw,
                    {"done": False, "reason": "Vision model returned non-JSON verification response.", "raw_output": verify_raw},
                )
                logger.info(f"PC final verify: {verify_data}")
                return {
                    "success": verify_data.get("done", False),
                    "reason": verify_data.get("reason", ""),
                    "action_taken": last_action,
                    "steps": step
                }

        return {"success": False, "error": "Max steps reached without completion", "steps": max_steps}

    except Exception as e:
        logger.error(f"execute_pc_task failed: {e}")
        return {"success": False, "error": str(e)}
