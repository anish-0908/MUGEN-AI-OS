import json
import logging
import httpx
import os
from typing import Dict, Any
from backend.config import GROQ_CHAT_URL, GROQ_API_KEY, FAST_MODEL, WORKSPACE_DIR

logger = logging.getLogger("jarvis.verifier")

def _clean_json(raw_text: str) -> str:
    """Extract and strip markdown code blocks or brackets from raw text."""
    text = raw_text.strip()
    if "```" in text:
        parts = text.split("```")
        for i in range(1, len(parts), 2):
            part = parts[i].strip()
            lines = part.splitlines()
            if lines:
                first_line = lines[0].strip().lower()
                if first_line in ["python", "py", "json", "js", "javascript", "html", "css", "bash", "sh", "node"] or first_line.startswith("json") or first_line.startswith("python"):
                    part = "\n".join(lines[1:]).strip()
            if part.startswith("[") or part.startswith("{"):
                return part
    start_bracket_idx = min((text.find("[") if text.find("[") != -1 else len(text)), (text.find("{") if text.find("{") != -1 else len(text)))
    end_bracket_idx = max(text.rfind("]"), text.rfind("}"))
    if start_bracket_idx < end_bracket_idx:
        return text[start_bracket_idx:end_bracket_idx + 1].strip()
    return text

async def verify_action(action_description: str, stdout: str = "", stderr: str = "", screenshot_b64: str = "") -> Dict[str, Any]:
    """Verify if a generic agent action succeeded using the local fast verification model."""
    non_retryable_markers = [
        "expecting value: line 1 column 1",
        "jsondecodeerror",
        "empty action response",
        "empty verification response",
        "non-json",
    ]
    combined_output = f"{stdout}\n{stderr}".lower()
    if any(marker in combined_output for marker in non_retryable_markers):
        return {
            "success": False,
            "confidence": 0.95,
            "reason": "The agent returned empty or non-JSON output where structured data was expected. Retrying the same route is unlikely to fix the parsing/routing issue.",
            "retry_needed": False,
        }

    system_prompt = (
        "You are JARVIS's verification agent. Your job is to determine if an action succeeded.\n"
        "Respond ONLY with a JSON object in this format:\n"
        "{\n"
        "  \"success\": boolean,\n"
        "  \"confidence\": float,\n"
        "  \"reason\": \"explanation of your assessment\",\n"
        "  \"retry_needed\": boolean\n"
        "}"
    )
    user_prompt = (
        f"Action: {action_description}\n"
        f"Stdout: {stdout}\n"
        f"Stderr: {stderr}\n"
    )
    if screenshot_b64:
        user_prompt += "\nScreenshot is attached for visual verification."

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    # Include screenshot if available
    # Wait, Ollama supports multimodal models if the model supports it. Llama 3.2 3B is text-only. 
    # Since Llama 3.2 3b is text-only, we won't pass image bytes to it to prevent error.
    # Instead, we just indicate in text if a screenshot was captured.

    url = GROQ_CHAT_URL
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {
        "model": FAST_MODEL,
        "messages": messages,
        "temperature": 0.1
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                cleaned = _clean_json(content)
                logger.info(f"Verifier action evaluation: {cleaned}")
                return json.loads(cleaned)
            else:
                return {
                    "success": False,
                    "confidence": 0.0,
                    "reason": f"Ollama HTTP error {response.status_code}",
                    "retry_needed": True
                }
    except Exception as e:
        logger.error(f"verify_action failed: {e}")
        # Default fallback
        success = not bool(stderr)
        return {
            "success": success,
            "confidence": 0.5,
            "reason": f"Fallback verification due to error: {e}",
            "retry_needed": not success and not any(marker in combined_output for marker in non_retryable_markers)
        }

async def verify_file_exists(path: str) -> Dict[str, Any]:
    """Verify if a file exists in the workspace."""
    try:
        resolved = path
        if not os.path.isabs(path):
            resolved = os.path.join(WORKSPACE_DIR, path)
        exists = os.path.exists(resolved)
        return {
            "success": exists,
            "exists": exists,
            "path": resolved
        }
    except Exception as e:
        logger.error(f"verify_file_exists failed: {e}")
        return {"success": False, "exists": False, "path": path, "error": str(e)}

async def verify_command_output(command: str, output: str) -> Dict[str, Any]:
    """Verify if command output indicates success using fast verification model."""
    url = GROQ_CHAT_URL
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    system_prompt = (
        "You are JARVIS's verification agent. Decide if this command output indicates success.\n"
        "Respond ONLY with a JSON object in this format:\n"
        "{\n"
        "  \"success\": boolean,\n"
        "  \"confidence\": float,\n"
        "  \"reason\": \"brief explanation\",\n"
        "  \"retry_needed\": boolean\n"
        "}"
    )
    user_prompt = f"Command: {command}\nOutput:\n{output}"
    payload = {
        "model": FAST_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.1
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                cleaned = _clean_json(content)
                logger.info(f"Verifier command evaluation: {cleaned}")
                return json.loads(cleaned)
            else:
                return {"success": False, "confidence": 0.0, "reason": "Ollama service unavailable", "retry_needed": True}
    except Exception as e:
        logger.error(f"verify_command_output failed: {e}")
        return {"success": "error" not in output.lower(), "confidence": 0.5, "reason": f"Fallback: {e}", "retry_needed": "error" in output.lower()}
