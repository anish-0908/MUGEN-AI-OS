import json
import logging
from typing import List, Dict, Any
from backend.app.core.config import settings
from backend.app.services.llm_service import execute_groq_completion

logger = logging.getLogger("jarvis.orchestrator")

ORCHESTRATOR_SYSTEM = (
    "You are JARVIS, an autonomous PC agent orchestrator.\n"
    "Given a user command, respond with ONLY a JSON array of tasks.\n"
    "Each task: { \"id\": int, \"agent\": \"pc_controller|code_agent|research_agent|file_agent\", \"task\": \"description\", \"depends_on\": [task_ids], \"risk\": \"low|high\" }\n"
    "Break into the smallest atomic steps. Identify which can run in parallel (depends_on=[])."
)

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
    """Call Groq with orchestrator system prompt and return a list of tasks."""
    try:
        content = await execute_groq_completion(
            model=settings.ORCHESTRATOR_MODEL,
            messages=[
                {"role": "system", "content": ORCHESTRATOR_SYSTEM},
                {"role": "user", "content": f"Command: {command}\nContext: {json.dumps(context)}"},
            ],
            temperature=0.1,
            max_tokens=1200,
        )
        content_clean = _clean_json_response(content)
        logger.info(f"Orchestrator plan: {content_clean}")
        tasks = json.loads(content_clean)
        if isinstance(tasks, list):
            return tasks
        elif isinstance(tasks, dict) and "tasks" in tasks:
            return tasks["tasks"]
        return []
    except Exception as e:
        logger.error(f"plan_tasks failed: {e}")
        return []

async def generate_summary(completed_tasks: list, failed_tasks: list) -> str:
    """Generate a friendly plain text summary of the execution results."""
    completed_str = json.dumps(completed_tasks, default=str)
    failed_str = json.dumps(failed_tasks, default=str)
    system_prompt = "You are JARVIS, a helpful personal assistant. Generate a brief, friendly summary of what was completed and what failed."
    user_prompt = f"Completed tasks:\n{completed_str}\n\nFailed tasks:\n{failed_str}\n\nSummary:"
    try:
        return (await execute_groq_completion(
            model=settings.ORCHESTRATOR_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.5,
            max_tokens=500,
        )).strip()
    except Exception as e:
        logger.error(f"generate_summary failed: {e}")
        return f"Completed {len(completed_tasks)} tasks. Failed {len(failed_tasks)} tasks."

async def replan_after_failure(original_plan: list, failed_task: dict, error: str) -> list:
    """Ask Groq to generate an alternative approach or retry strategy for the failed task."""
    system_prompt = (
        "You are JARVIS, an autonomous PC agent orchestrator.\n"
        "A task in the plan has failed. Replan or adjust the remaining task list. Respond with ONLY the updated JSON array of tasks.\n"
        "Respond with a list in the same format: { \"id\": int, \"agent\": \"pc_controller|code_agent|research_agent|file_agent\", \"task\": \"description\", \"depends_on\": [task_ids], \"risk\": \"low|high\" }"
    )
    user_prompt = (
        f"Original Plan: {json.dumps(original_plan)}\n\n"
        f"Failed Task: {json.dumps(failed_task)}\n\n"
        f"Error: {error}\n\n"
        "Provide updated task list to recover:"
    )
    try:
        content = await execute_groq_completion(
            model=settings.ORCHESTRATOR_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=1200,
        )
        content_clean = _clean_json_response(content)
        logger.info(f"Replan: {content_clean}")
        tasks = json.loads(content_clean)
        if isinstance(tasks, list):
            return tasks
        return original_plan
    except Exception as e:
        logger.error(f"replan_after_failure failed: {e}")
        return original_plan
