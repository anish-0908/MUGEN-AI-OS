import json
import asyncio
import hashlib
import logging
import subprocess
import pyautogui
import httpx
from typing import Dict, Any, List, Callable
from backend.config import GROQ_API_KEY, VISION_MODEL, GROQ_CHAT_URL
from backend.tools.screen import screenshot_to_base64

logger = logging.getLogger("jarvis.pc_controller")

# Initialize pyautogui settings
pyautogui.FAILSAFE = True

def click(x: int, y: int):
    pyautogui.click(x, y)

def type_text(text: str):
    pyautogui.typewrite(text, interval=0.05)

def open_app(name: str):
    subprocess.Popen(name, shell=True)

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

async def _ask_vision(api_key: str, prompt: str, b64_img: str, max_tokens: int = 300) -> str:
    payload = {
        "model": VISION_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
                ],
            }
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=90.0, trust_env=False) as client:
        response = await client.post(GROQ_CHAT_URL, headers=headers, json=payload)
    response.raise_for_status()
    result = response.json()
    return result["choices"][0]["message"]["content"]

async def _verify_done(api_key: str, task: str) -> Dict[str, Any]:
    b64 = screenshot_to_base64()
    if not b64:
        return {"done": False, "reason": "Failed to capture verification screenshot."}

    raw = await _ask_vision(api_key, VERIFY_PROMPT_TEMPLATE.format(task=task), b64, max_tokens=150)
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

async def _execute_action(action_data: Dict[str, Any]) -> bool:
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
            amount = int(value)
        except (TypeError, ValueError):
            amount = -3
        scroll(x, y, amount)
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

async def execute_pc_task(task: str, emit_log, max_steps: int = 20) -> Dict[str, Any]:
    """Execute a PC controller task using a screenshot, action, settle, verify loop."""
    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_key_here":
        err_msg = "Groq API key is missing or not set."
        logger.error(err_msg)
        return {"success": False, "error": err_msg}

    history: List[Dict[str, Any]] = []
    no_change_streak = 0

    try:
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Capturing initial screen..."})
        b64_img = screenshot_to_base64()
        if not b64_img:
            return {"success": False, "error": "Failed to capture screenshot"}

        for step in range(1, max_steps + 1):
            await emit_log("agent_progress", {"agent": "pc_controller", "message": f"Step {step}: analysing screen..."})
            raw = await _ask_vision(
                GROQ_API_KEY,
                ACTION_PROMPT_TEMPLATE.format(task=task, history=_format_history(history)),
                b64_img,
                max_tokens=350,
            )
            action_data = _parse_json_or_fallback(
                raw,
                {"success": False, "error": "Vision model returned empty or non-JSON action output.", "output": (raw or "").strip()},
            )
            if action_data.get("success") is False and action_data.get("error"):
                return {**action_data, "steps": step, "history": history}

            action_type = action_data.get("action")
            reasoning = action_data.get("reasoning", "")
            logger.info(f"Groq Vision action response: {action_data}")

            if action_type == "done":
                await emit_log("agent_progress", {"agent": "pc_controller", "message": "Model reports task complete. Verifying..."})
                verify_data = await _verify_done(GROQ_API_KEY, task)
                if verify_data.get("done"):
                    return {
                        "success": True,
                        "reason": verify_data.get("reason", ""),
                        "action_taken": "done",
                        "steps": step,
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

            msg = f"Step {step}: {reasoning or action_type} -> {action_data.get('target', 'unknown')}"
            await emit_log("agent_progress", {"agent": "pc_controller", "message": msg})
            valid = await _execute_action(action_data)
            if not valid:
                return {"success": False, "error": f"Unknown or invalid action proposed: {action_type}", "steps": step, "history": history}

            await emit_log("agent_progress", {"agent": "pc_controller", "message": "Waiting for UI to settle..."})
            new_b64 = await wait_for_screen_stable(screenshot_to_base64)
            screen_changed = _hash_image_b64(new_b64) != _hash_image_b64(b64_img)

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
                    return {
                        "success": False,
                        "error": "No visible screen change after 3 consecutive actions. Likely stuck.",
                        "steps": step,
                        "history": history,
                    }

            b64_img = new_b64

        verify_data = await _verify_done(GROQ_API_KEY, task)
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
