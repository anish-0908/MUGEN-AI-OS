import json
import logging
import subprocess
import pyautogui
from typing import Dict, Any
from groq import Groq
from backend.config import GROQ_API_KEY, VISION_MODEL
from backend.tools.screen import screenshot_to_base64

logger = logging.getLogger("jarvis.pc_controller")

# Initialize pyautogui settings
pyautogui.FAILSAFE = False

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

async def execute_pc_task(task: str, emit_log) -> Dict[str, Any]:
    """Execute a PC controller task using screenshot and Groq Vision model feedback."""
    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_key_here":
        err_msg = "Groq API key is missing or not set."
        logger.error(err_msg)
        return {"success": False, "error": err_msg}

    groq_client = Groq(api_key=GROQ_API_KEY)

    try:
        # 1. Take screenshot
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Capturing screen to analyze..."})
        b64_img = screenshot_to_base64()
        if not b64_img:
            return {"success": False, "error": "Failed to capture screenshot"}

        # 2. Query Groq Vision for next action
        prompt = (
            f"Given this screenshot, to accomplish the task: '{task}', what should I do next?\n"
            "Respond ONLY with a JSON object containing:\n"
            "{\n"
            "  \"action\": \"click|type|open_app|scroll|hotkey\",\n"
            "  \"target\": \"description of target element\",\n"
            "  \"value\": \"text to type, app path/name to open, scroll amount, or keys list separated by comma for hotkey\",\n"
            "  \"coordinates\": { \"x\": integer_x_coordinate, \"y\": integer_y_coordinate }\n"
            "}"
        )

        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Analyzing screen structure with vision model..."})
        completion = groq_client.chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{b64_img}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.2,
            max_tokens=300
        )

        response_text = completion.choices[0].message.content
        logger.info(f"Groq Vision action response: {response_text}")
        action_data = _parse_json_or_fallback(
            response_text,
            {"success": False, "error": "Vision model returned empty or non-JSON action output.", "output": (response_text or "").strip()},
        )
        if action_data.get("success") is False and action_data.get("error"):
            return action_data

        action_type = action_data.get("action")
        value = action_data.get("value", "")
        coords = action_data.get("coordinates", {})
        x = coords.get("x", 0)
        y = coords.get("y", 0)

        # 3. Execute PyAutoGUI actions
        msg = f"Executing action: {action_type} on target: {action_data.get('target', 'unknown')}"
        await emit_log("agent_progress", {"agent": "pc_controller", "message": msg})

        if action_type == "click":
            click(x, y)
        elif action_type == "type":
            type_text(value)
        elif action_type == "open_app":
            open_app(value)
        elif action_type == "scroll":
            # Extract int amount from value
            try:
                amt = int(value)
            except ValueError:
                amt = -100
            scroll(x, y, amt)
        elif action_type == "hotkey":
            keys = [k.strip() for k in value.split(",")]
            hotkey(*keys)
        else:
            return {"success": False, "error": f"Unknown action type proposed: {action_type}"}

        # 4. Verify completion
        await emit_log("agent_progress", {"agent": "pc_controller", "message": "Capturing verification screenshot..."})
        verify_b64 = screenshot_to_base64()

        verify_prompt = (
            f"Verify if the last action successfully accomplished or progressed the task: '{task}'.\n"
            "Respond ONLY with a JSON object in this format:\n"
            "{\n"
            "  \"success\": boolean,\n"
            "  \"reason\": \"explanation of success/failure\"\n"
            "}"
        )

        completion_verify = groq_client.chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": verify_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{verify_b64}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.2,
            max_tokens=200
        )

        verify_text = completion_verify.choices[0].message.content
        logger.info(f"Groq Vision verification response: {verify_text}")
        verify_data = _parse_json_or_fallback(
            verify_text,
            {"success": False, "reason": "Vision model returned empty or non-JSON verification output.", "output": (verify_text or "").strip()},
        )

        return {
            "success": verify_data.get("success", False),
            "reason": verify_data.get("reason", ""),
            "action_taken": action_type,
            "target": action_data.get("target")
        }

    except Exception as e:
        logger.error(f"execute_pc_task failed: {e}")
        return {"success": False, "error": str(e)}
