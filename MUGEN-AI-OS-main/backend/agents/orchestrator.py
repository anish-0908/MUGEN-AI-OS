import json
import logging
import httpx
import re
from typing import List, Dict, Any
from backend.config import GROQ_CHAT_URL, GROQ_API_KEY, ORCHESTRATOR_MODEL

logger = logging.getLogger("jarvis.orchestrator")

ORCHESTRATOR_SYSTEM = (
    "You are JARVIS, the orchestrator for MUGEN-AI-OS: a general-purpose autonomous OS agent platform.\n"
    "Given a user command, respond with ONLY a minimal dependency-aware JSON array of tasks.\n"
    "Each task: { \"id\": int, \"agent\": \"pc_controller|code_agent|research_agent|file_agent\", \"task\": \"description\", \"depends_on\": [task_ids], \"risk\": \"low|high\" }\n"
    "Planning goal: decompose complex OS workflows into safe goal-state tasks while keeping simple direct commands as one task.\n"
    "Independent tasks must have empty depends_on arrays so a scheduler can run them in parallel. Tasks that require prior state must depend on the producing task ids.\n"
    "AGENT SELECTION RULES (follow strictly):\n"
    "- file_agent: Use for creating, reading, writing, editing, appending, moving, copying, deleting, listing, or inspecting files/folders. Any task mentioning .txt, .py, .json, .csv, .md, or a filesystem path must use file_agent.\n"
    "- pc_controller: Use for GUI/browser/installer automation: opening apps, clicking, typing into windows, hotkeys, scrolling, website interactions, downloads, installers, and loading files in apps. It runs its own screenshot-based adaptive loop and handles wrong pages, popups, slow loads, missed clicks, and extra installer dialogs. Do not plan individual clicks. Give it a verifiable goal state, not a click script. Do not use it for filesystem checks or file creation.\n"
    "- code_agent: Use for coding projects, debugging code, or generating program logic beyond simple file writes. Use it for apps/scripts such as a Python Tkinter calculator.\n"
    "- research_agent: Use for web research, factual lookup, official download/source discovery, and summarization tasks.\n"
    "- risk: Use 'high' for deleting files, sending data externally, executing installers, or modifying system settings; otherwise use 'low'.\n"
    "For GUI-heavy commands, split pc_controller tasks only at independently verifiable checkpoints: app open, official page reached, installer downloaded, installer completed. Varying step count inside a pc_controller task is expected and is not by itself a failure.\n"
    "Do not add pre-flight permission checks before direct file operations. If the user asks to create/write one file or folder, return exactly one file_agent task.\n"
    "Downloads and installers are high risk when they execute software or modify system state. Prefer official sources.\n"
    "Use dependencies only when a later task truly needs an earlier result."
)

def _plan_with_rules(command: str) -> List[Dict[str, Any]]:
    text = command.strip()
    notepad_write_match = re.fullmatch(
        r"(?:open\s+notepad(?:\.exe)?\s+(?:and\s+)?)?(?:write|draft|compose|create|generate|type)\s+(.+?)\s+(?:in|into|on)\s+notepad(?:\.exe)?",
        text,
        flags=re.IGNORECASE,
    )
    if notepad_write_match:
        request = notepad_write_match.group(1).strip().strip("\"'")
        return [{
            "id": 1,
            "agent": "pc_controller",
            "task": f"write {request} in notepad",
            "depends_on": [],
            "risk": "low",
        }]
    return []

def _clean_json_response(raw_text: str) -> str:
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

async def plan_tasks(command: str, context: List[Any] = []) -> List[Dict[str, Any]]:
    """Call Ollama with orchestrator system prompt and return a list of tasks."""
    rule_plan = _plan_with_rules(command)
    if rule_plan:
        return rule_plan

    url = GROQ_CHAT_URL
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {
        "model": ORCHESTRATOR_MODEL,
        "messages": [
            {"role": "system", "content": ORCHESTRATOR_SYSTEM},
            {"role": "user", "content": f"Command: {command}\nContext: {json.dumps(context)}"}
        ],
        "temperature": 0.1
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                content_clean = _clean_json_response(content)
                logger.info(f"Orchestrator plan: {content_clean}")
                tasks = json.loads(content_clean)
                if isinstance(tasks, list):
                    return tasks
                elif isinstance(tasks, dict) and "tasks" in tasks:
                    return tasks["tasks"]
                return []
            else:
                logger.error(f"Ollama returned status {response.status_code}: {response.text}")
                return []
    except Exception as e:
        logger.error(f"plan_tasks failed: {e}")
        return []

async def generate_summary(completed_tasks: list, failed_tasks: list) -> str:
    """Generate a friendly plain text summary of the execution results."""
    url = GROQ_CHAT_URL
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    completed_str = json.dumps(completed_tasks, default=str)
    failed_str = json.dumps(failed_tasks, default=str)
    system_prompt = "You are JARVIS, a helpful personal assistant. Generate a brief, friendly summary of what was completed and what failed."
    user_prompt = f"Completed tasks:\n{completed_str}\n\nFailed tasks:\n{failed_str}\n\nSummary:"
    payload = {
        "model": ORCHESTRATOR_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.5
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                return result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
            else:
                return f"Completed {len(completed_tasks)} tasks. Failed {len(failed_tasks)} tasks."
    except Exception as e:
        logger.error(f"generate_summary failed: {e}")
        return f"Completed {len(completed_tasks)} tasks. Failed {len(failed_tasks)} tasks."

async def replan_after_failure(original_plan: list, failed_task: dict, error: str) -> list:
    """Ask Ollama to generate an alternative approach or retry strategy for the failed task."""
    url = GROQ_CHAT_URL
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    system_prompt = (
        "You are JARVIS, an autonomous PC agent orchestrator.\n"
        "A task in the plan has failed. Replan or adjust the remaining task list using the failure details and pc_controller action history. Respond with ONLY the updated JSON array of tasks.\n"
        "Respond with a list in the same format: { \"id\": int, \"agent\": \"pc_controller|code_agent|research_agent|file_agent\", \"task\": \"description\", \"depends_on\": [task_ids], \"risk\": \"low|high\" }\n"
        "For pc_controller failures, do not blindly repeat the same task text. If history shows a wrong page, ask for direct URL navigation; if history shows missed clicks, ask for a keyboard shortcut or a more specific visible target; if history shows loading, add a wait/checkpoint; if history shows an installer dialog, continue from the visible installer state.\n"
        "Keep already completed checkpoints intact."
    )
    user_prompt = (
        f"Original Plan: {json.dumps(original_plan)}\n\n"
        f"Failed Task: {json.dumps(failed_task)}\n\n"
        f"Error: {error}\n\n"
        "Provide updated task list to recover:"
    )
    payload = {
        "model": ORCHESTRATOR_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                content_clean = _clean_json_response(content)
                logger.info(f"Replan: {content_clean}")
                tasks = json.loads(content_clean)
                if isinstance(tasks, list):
                    return tasks
                return original_plan
            else:
                return original_plan
    except Exception as e:
        logger.error(f"replan_after_failure failed: {e}")
        return original_plan
