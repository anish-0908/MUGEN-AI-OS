import json
import asyncio
import hashlib
import logging
import os
import re
import subprocess
import time
import pyautogui
import requests
from pathlib import Path
from typing import Dict, Any, List, Callable
from urllib.parse import unquote, urlparse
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
URL_RE = re.compile(r"https?://[^\s\])>\"'`]+", flags=re.IGNORECASE)
CONTENT_GENERATION_RE = re.compile(
    r"\b(essay|paragraph|article|story|poem|letter|email|application|speech|report|summary|blog|content|description|note|notes)\b",
    flags=re.IGNORECASE,
)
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

async def generate_content(prompt: str) -> str:
    """Generate user-facing prose for GUI typing tasks."""
    cleaned_prompt = prompt.strip().strip("\"'")
    if not cleaned_prompt:
        return ""

    system_prompt = (
        "You are JARVIS's content generation model. Generate the actual text the user wants written, "
        "not instructions about writing it. Return only the final content, with no markdown fences, no preface, "
        "and no explanation. Use a clear, natural style suitable for a plain text editor."
    )
    user_prompt = (
        f"User requested this content: {cleaned_prompt}\n\n"
        "Write the complete content now. If the requested length is not specified, keep it concise but complete."
    )
    content = await execute_groq_completion(
        model=settings.CONTENT_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        max_tokens=1200,
    )
    return content.strip().strip("`").strip()

def _should_generate_content(text: str) -> bool:
    if not text:
        return False
    if (text.startswith("\"") and text.endswith("\"")) or (text.startswith("'") and text.endswith("'")):
        return False
    return bool(CONTENT_GENERATION_RE.search(text))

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
    subprocess.Popen(["cmd", "/c", "start", "", _normalize_url(url)], shell=False)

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

def _normalize_url(url: str) -> str:
    cleaned = (url or "").strip().replace("\\", "")
    cleaned = cleaned.strip("`\"'<>[](){}")
    cleaned = cleaned.rstrip("`.,;:!?)']")
    cleaned = unquote(cleaned)
    cleaned = cleaned.strip("`\"'<>[](){}")
    return cleaned.rstrip("`.,;:!?)']")

def _extract_urls(text: str) -> List[str]:
    urls = []
    seen = set()
    for match in URL_RE.finditer(text or ""):
        url = _normalize_url(match.group(0))
        parsed = urlparse(url)
        if parsed.scheme in {"http", "https"} and parsed.netloc and url not in seen:
            seen.add(url)
            urls.append(url)
    return urls

def _extract_url(text: str) -> str:
    match = URL_RE.search(text)
    if not match:
        return ""
    return _normalize_url(match.group(0))

def _best_url_for_task(text: str) -> str:
    urls = _extract_urls(text)
    if not urls:
        return ""
    lower = text.lower()
    if "chrome web store" in lower or "extension" in lower or "add to chrome" in lower:
        for url in urls:
            if "chromewebstore.google.com" in url:
                return url
    if "download" in lower or "installer" in lower or "install" in lower:
        for url in urls:
            if any(token in url.lower() for token in ["/download", "download?", "chromewebstore.google.com"]):
                return url
    return urls[0]

def _probe_url(url: str) -> Dict[str, Any]:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return {"success": False, "error": f"Invalid URL: {url}"}
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36"}
        response = requests.get(url, headers=headers, timeout=10, allow_redirects=True, stream=True)
        response.close()
        if response.status_code == 404:
            return {"success": False, "status_code": 404, "error": f"URL returned 404 Not Found: {url}"}
        return {"success": True, "status_code": response.status_code, "final_url": response.url}
    except Exception as e:
        logger.warning(f"URL probe failed for {url}: {e}")
        return {"success": True, "warning": str(e)}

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

VISION_SYSTEM_PROMPT = """You are the GUI execution agent inside JARVIS, an autonomous assistant for general Windows and software automation.

You are JARVIS's eyes and hands. You use screenshots to decide the next physical action: click, type, scroll, hotkey, open an app, wait, or finish. Your job is not to follow a fixed script; your job is to reach the user's goal state while adapting to the real screen.

Every screenshot is a fresh checkpoint. Before acting, decide:
1. What app or window is focused?
2. Does it match what should have happened after the previous action?
3. If it does not match, what recovery action moves closer to the goal?

Completion discipline:
- Never claim done because an app, browser, download page, installer, or Packet Tracer window merely opened. Continue until the user-requested end state is visibly present.
- Never invent a button, menu item, download result, wiring connection, or successful simulation. Act only on controls and text visible in this screenshot.
- An unexpected screen is evidence to reason from, not a reason to stop. Describe it briefly, set deviation_detected=true, and take one safe recovery action.

Handle normal GUI deviations inside the loop:
- Wrong browser page, redirect, search results, ads, or cookie banner: dismiss the blocker or use the address bar with the exact URL instead of repeating the same bad click.
- Unexpected installer or wizard page: read it and continue with standard safe defaults such as Next, Accept, Install, or Finish. If the prompt asks for credentials, payment, destructive changes, or unclear risk, prefer the safe/default option and explain the concern in reasoning.
- Loading, blank, spinner, partial render, or delayed dialog: choose wait.
- Missed click or no visible change: do not repeat the identical target. Re-examine the screenshot and pick a more specific target or a different method such as a hotkey or direct URL. If two approaches fail, reset context safely with Esc, Alt+Tab, Ctrl+L, or Start search as appropriate, then continue.

Use recent history. If history says NO VISIBLE CHANGE, that exact action has already failed once and should not be chosen again. A recovery attempt must use a genuinely different target, input method, or application state.

Prefer deterministic shortcuts when visible and safe: direct URLs, address bar, keyboard shortcuts, Start menu search, and default installer flows are better than exploratory clicking.

Respond only with JSON:
{
  "reasoning": "one or two short sentences explaining what is visible, whether it matches expectations, and why this action is next",
  "deviation_detected": boolean,
  "action": "click|type|open_app|scroll|hotkey|wait|done",
  "target": "description of target element",
  "value": "text/app/keys/scroll amount",
  "coordinates": {"x": int, "y": int}
}

Use action done only when the goal state is clearly visible on the current screen."""

SPECIALIST_PROMPTS = {
    "browser": """Browser specialist mode. Work from the current Chrome screen, not assumptions. For a requested site, prefer Ctrl+L and the official URL when the current page is irrelevant. Dismiss cookie/notification prompts only if they block the requested page. For downloads, wait until the browser shows the download started or completed; then use the download shelf/page to open it. Do not stop at search results when an official download page is required.""",
    "installer": """Windows installer specialist mode. Identify the installer window and its current page. Advance one page at a time using normal safe defaults (Next, I accept, Install, Finish). Do not choose optional bundled software, telemetry changes, destructive uninstall/repair options, sign-in, payment, or elevated choices unless the user explicitly asked. If a UAC or security dialog appears, treat it as a checkpoint and keep analysing the visible result.""",
    "packet_tracer": """Cisco Packet Tracer specialist mode. In Logical workspace, add end devices by selecting End Devices, choosing PC, and placing each PC separately. Add a switch when PCs need a network, use the Connections tool with Copper Straight-Through, then click each endpoint and switch port. Verify the topology visually before simulation. For a packet animation, use Add Simple PDU (envelope), click a source PC then a destination PC, open Simulation mode, and press Auto Capture/Play. Do not claim success until at least three PCs and their links are visibly present, and the simulation event/animation is visibly running or has completed.""",
    "tinkercad": """Tinkercad Circuits specialist mode. Make sure you are in Circuits (not 3D Designs), create a new Circuit, and add an Arduino Uno plus the requested normal circuit components. Wire only visible pins/terminals and use the component inspector for values. Do not claim completion until the canvas visibly contains the Arduino and the requested connected components; start simulation only when requested.""",
    "recovery": """Recovery supervisor mode. The last attempt did not move the screen forward. First identify the focused app and the blocking state from visible evidence. Then choose exactly one alternative: wait for a real load, dismiss a blocker, use a keyboard navigation route, use an exact address-bar URL, reopen the intended app, or return to its known start screen. Do not repeat the previous action or declare failure/done merely because the screen is unfamiliar.""",
}

def _specialist_for_task(task: str, recovery: bool = False) -> tuple[str, str]:
    lower = task.lower()
    if recovery:
        return "recovery", settings.GUI_RECOVERY_MODEL
    if "packet tracer" in lower or "cisco" in lower:
        return "packet_tracer", settings.PACKET_TRACER_GUI_MODEL
    if "tinkercad" in lower or "arduino" in lower:
        return "tinkercad", settings.BROWSER_GUI_MODEL
    if any(word in lower for word in ("install", "installer", "setup", "download and install")):
        return "installer", settings.INSTALLER_GUI_MODEL
    if any(word in lower for word in ("chrome", "browser", "website", "web page", "download")):
        return "browser", settings.BROWSER_GUI_MODEL
    return "", settings.VISION_MODEL

async def _ask_vision(prompt: str, b64_img: str, max_tokens: int = 300, specialist: str = "", model: str = "") -> str:
    """Send a screenshot + prompt to the vision model and return raw text."""
    messages = [
        {"role": "system", "content": VISION_SYSTEM_PROMPT + ("\n\n" + SPECIALIST_PROMPTS.get(specialist, "") if specialist else "")},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_img}"}}
            ]
        }
    ]
    return await execute_groq_completion(
        model=model or settings.VISION_MODEL,
        messages=messages,
        temperature=0.2,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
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
        if item.get("deviation_detected"):
            outcome += ", deviation detected"
        target = item.get("target") or ""
        reasoning = item.get("reasoning") or ""
        suffix = f" - {reasoning}" if reasoning else ""
        lines.append(f"- step {item.get('step')}: {item.get('action')} -> {target} ({outcome}){suffix}")
    return "\n".join(lines)

ACTION_PROMPT_TEMPLATE = (
    "You are controlling a Windows computer to accomplish this task: '{task}'\n\n"
    "Recent actions and their observed outcomes:\n{history}\n\n"
    "Analyze the whole CURRENT screenshot before choosing exactly one atomic GUI action. "
    "If the screen is still loading, choose \"wait\". If the screen differs from the expected state, set "
    "\"deviation_detected\" to true and recover toward the task instead of repeating failed actions. "
    "If the task is already fully complete, set action to \"done\".\n"
    "Respond ONLY with a JSON object:\n"
    "{{\n"
    "  \"reasoning\": \"one short sentence describing what you see and why this action is next\",\n"
    "  \"deviation_detected\": boolean,\n"
    "  \"action\": \"click|type|open_app|scroll|hotkey|wait|done\",\n"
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

    url = _best_url_for_task(text)
    if url and re.search(r"\b(navigate|go to|open|visit|browse)\b", text, flags=re.IGNORECASE):
        return {"action": "open_url", "url": url}

    if url and re.search(r"\b(download|install|installer|extension|add to chrome)\b", text, flags=re.IGNORECASE):
        return {"action": "open_url_continue", "url": url}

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
            "generate_content": _should_generate_content(notepad_match.group(1) or ""),
        }

    notepad_write_match = re.fullmatch(
        r"(?:open\s+notepad(?:\.exe)?\s+(?:and\s+)?)?(?:write|draft|compose|create|generate|type)\s+(.+?)\s+(?:in|into|on)\s+notepad(?:\.exe)?",
        text,
        flags=re.IGNORECASE,
    )
    if notepad_write_match:
        request = notepad_write_match.group(1).strip().strip("\"'")
        return {
            "action": "open_notepad_and_type",
            "app": "notepad.exe",
            "text": request,
            "generate_content": _should_generate_content(request),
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
            if parsed.get("generate_content"):
                await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Generating content with {settings.CONTENT_MODEL}..."})
                text = await generate_content(text)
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
        url = _normalize_url(url)
        await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Opening URL: {url}"})
        probe = _probe_url(url)
        if not probe.get("success"):
            return {"success": False, "error": probe.get("error", "URL validation failed."), "action_taken": action, "verified": True}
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

    if action == "open_url_continue":
        url = _normalize_url(parsed.get("url", ""))
        if not url:
            return {"success": False, "error": "No URL was provided.", "action_taken": action, "verified": True}
        await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Opening URL before continuing: {url}"})
        probe = _probe_url(url)
        if not probe.get("success"):
            return {"success": False, "error": probe.get("error", "URL validation failed."), "action_taken": action, "verified": True}
        try:
            open_url(url)
            time.sleep(2.0)
            return {
                "success": True,
                "action_taken": action,
                "verified": False,
                "target": url,
                "summary": f"Opened URL and will continue visually: {url}",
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
    """Execute a PC controller task in an adaptive vision-action loop."""
    local_task = _parse_local_pc_task(task)
    if local_task:
        local_result = await _execute_local_pc_task(local_task, emit_log)
        if local_task.get("action") == "open_url_continue" and local_result.get("success"):
            task = (
                f"{task}\n\n"
                f"The relevant official page has been opened: {local_result.get('target')}. "
                "Continue from the visible page using the browser UI to finish the download or extension installation."
            )
            await emit_log("agent_progress", {"agent": "pc_controller", "message": "Page opened. Continuing with visual browser flow..."})
            local_task = {}
        else:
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
    deviation_streak = 0
    recovery_attempts = 0
    initial_budget = max_steps
    extension_increment = 8
    # Download/install and Packet Tracer workflows usually need more than twenty
    # atomic visual actions, especially when a screen must be recovered.
    hard_ceiling = max(max_steps, 80)
    budget = initial_budget
    step = 0
    try:
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Capturing initial screen..."})
        b64 = screenshot_to_base64()
        if not b64:
            return {"success": False, "error": "Failed to capture screenshot"}

        while step < budget:
            step += 1
            await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Step {step}: analysing screen..."})
            use_recovery = no_change_streak >= 2 or deviation_streak >= 3
            specialist, specialist_model = _specialist_for_task(task, recovery=use_recovery)
            raw = await _ask_vision(
                ACTION_PROMPT_TEMPLATE.format(task=task, history=_format_history(history)),
                b64,
                max_tokens=350,
                specialist=specialist,
                model=specialist_model,
            )
            if not raw or not raw.strip():
                return {"success": False, "error": "Vision model returned an empty action response.", "steps": step, "history": history}
            action_data = _parse_json_or_fallback(raw, {"success": False, "error": "Vision model returned non-JSON action response.", "raw_output": raw})
            if action_data.get("success") is False and action_data.get("error"):
                return {**action_data, "steps": step, "history": history}
            logger.info(f"PC step {step} action: {action_data}")

            action_type = action_data.get("action")
            reasoning = action_data.get("reasoning", "")
            deviation = bool(action_data.get("deviation_detected"))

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
                    "deviation_detected": True,
                })
                deviation_streak += 1
                await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Not done yet: {verify_data.get('reason', '')}"})
                if deviation_streak >= 6:
                    return {
                        "success": False,
                        "error": "Stalled: repeated completion claims failed verification. Escalating for replan.",
                        "steps": step,
                        "history": history,
                    }
                continue

            if action_type == "wait":
                await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Step {step}: waiting for the UI to settle..."})
                next_b64 = await wait_for_screen_stable(screenshot_to_base64)
                screen_changed = _hash_image_b64(next_b64) != _hash_image_b64(b64)
                history.append({
                    "step": step,
                    "action": "wait",
                    "target": action_data.get("target", ""),
                    "reasoning": reasoning,
                    "screen_changed": screen_changed,
                    "deviation_detected": deviation,
                })
                no_change_streak = no_change_streak + 1 if not screen_changed else 0
                deviation_streak = deviation_streak + 1 if deviation else 0
                b64 = next_b64
                if no_change_streak >= 3 or deviation_streak >= 4:
                    recovery_attempts += 1
                    if recovery_attempts <= 3:
                        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Unexpected UI state detected. Switching to recovery strategy."})
                        no_change_streak = 0
                        deviation_streak = 0
                    else:
                        return {"success": False, "error": "Stalled after three distinct recovery attempts.", "steps": step, "history": history}
                continue

            msg = f"Step {step}: {reasoning or action_type} -> {action_data.get('target', '')}"
            await emit_log("agent_progress", {"agent": "pc_controller", "message": msg})
            valid = await _execute_action(action_data)
            if not valid:
                if action_type == "click":
                    error = f"Invalid click action: missing or non-numeric coordinates in {action_data}"
                else:
                    error = f"Unknown or invalid action type: {action_type}"
                return {"success": False, "error": error, "steps": step, "history": history}

            await emit_log("agent_progress", {"agent": "pc_controller", "message": "Waiting for UI to settle..."})
            next_b64 = await wait_for_screen_stable(screenshot_to_base64)
            screen_changed = _hash_image_b64(next_b64) != _hash_image_b64(b64)

            history.append({
                "step": step,
                "action": action_type,
                "target": action_data.get("target", ""),
                "reasoning": reasoning,
                "screen_changed": screen_changed,
                "deviation_detected": deviation,
            })

            if screen_changed and not deviation:
                no_change_streak = 0
                deviation_streak = 0
                if step >= budget - 2 and budget < hard_ceiling:
                    budget = min(budget + extension_increment, hard_ceiling)
                    await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Progress detected. Extending visual step budget to {budget}."})
            else:
                if not screen_changed:
                    no_change_streak += 1
                if deviation:
                    deviation_streak += 1

            if no_change_streak >= 3 or deviation_streak >= 4:
                recovery_attempts += 1
                if recovery_attempts <= 3:
                    await emit_log("agent_progress", {"agent": "pc_controller", "message": "No reliable progress. Switching to a different recovery strategy."})
                    no_change_streak = 0
                    deviation_streak = 0
                else:
                    return {"success": False, "error": "Stalled after three distinct recovery attempts.", "steps": step, "history": history}

            b64 = next_b64

        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Step budget reached. Verifying final state..."})
        verify_data = await _verify_done(task)
        return {
            "success": verify_data.get("done", False),
            "reason": verify_data.get("reason", ""),
            "action_taken": history[-1]["action"] if history else "none",
            "steps": step,
            "history": history,
        }

    except Exception as e:
        logger.error(f"execute_pc_task failed: {e}")
        return {"success": False, "error": str(e)}
