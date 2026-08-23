import json
import logging
import re
from typing import List, Dict, Any
from backend.app.core.config import settings
from backend.app.services.llm_service import execute_groq_completion

logger = logging.getLogger("jarvis.orchestrator")

ORCHESTRATOR_SYSTEM = (
    "You are JARVIS, the orchestrator for MUGEN-AI-OS: a general-purpose autonomous OS agent platform.\n"
    "Given a user command, respond with ONLY a JSON object shaped like {\"tasks\": [...]} containing a minimal dependency-aware task list.\n"
    "Each task: { \"id\": int, \"agent\": \"pc_controller|code_agent|research_agent|file_agent\", \"task\": \"description\", \"depends_on\": [task_ids], \"risk\": \"low|high\" }\n"
    "Planning goal: decompose complex OS workflows into safe goal-state tasks while keeping simple direct commands as one task.\n"
    "Independent tasks must have empty depends_on arrays so a scheduler can run them in parallel. Tasks that require prior state must depend on the producing task ids.\n"
    "Agent routing rules:\n"
    "- file_agent: create, read, write, edit, append, move, copy, delete, list, or inspect files/folders on disk. Any task mentioning .txt, .py, .json, .csv, .md, or a filesystem path must use file_agent.\n"
    "- pc_controller: GUI/browser/installer actions only, such as opening apps, clicking, typing into windows, hotkeys, scrolling, website interactions, downloads, installers, and loading files in apps. It runs its own screenshot-based adaptive loop and handles wrong pages, popups, slow loads, missed clicks, and extra installer dialogs. Do not plan individual clicks. Give it a verifiable goal state, not a click script. Do not use it for filesystem checks or file creation.\n"
    "- code_agent: coding projects, debugging code, or generating program logic beyond simple file writes. Use it for apps/scripts such as a Python Tkinter calculator.\n"
    "- research_agent: web research, factual lookup, official download/source discovery, and summarization tasks.\n"
    "For GUI-heavy commands, split pc_controller tasks only at independently verifiable checkpoints: app open, official page reached, installer downloaded, installer completed. Varying step count inside a pc_controller task is expected and is not by itself a failure.\n"
    "Specialized GUI routing: browser/Tinkercad web flows, Windows installers, and Cisco Packet Tracer topology/simulation tasks all use pc_controller, which automatically selects a specialist visual policy. Preserve the concrete goal in the task text (for example: 'at least three PCs connected through a switch and a visible Simple PDU simulation') so the visual specialist can verify it.\n"
    "Do not add pre-flight permission checks before direct file operations. If the user asks to create/write one file or folder, return exactly one file_agent task.\n"
    "Downloads and installers are high risk when they execute software or modify system state. Prefer official sources.\n"
    "Use dependencies only when a later task truly needs an earlier result."
)

VALID_AGENTS = {"pc_controller", "code_agent", "research_agent", "file_agent"}
WINDOWS_PATH_RE = r"[A-Za-z]:\\[^\s\"'\n]+"
FILE_EXTENSIONS = ("txt", "py", "json", "csv", "md")
FILE_EXT_RE = r"(?:txt|py|json|csv|md)"
RELATIVE_FILE_RE = rf"[\w.\\/:-]+\.{FILE_EXT_RE}"
COMPOUND_ACTION_RE = re.compile(
    r"\b(and|then|after|download|install|navigate|go to|open website|search for|from that|login|sign in)\b",
    flags=re.IGNORECASE,
)
HIGH_RISK_ACTION_RE = re.compile(
    r"\b(download|install|run installer|execute installer|setup\.exe|\.msi|modify system|system settings)\b",
    flags=re.IGNORECASE,
)
SIMPLE_APP_RE = re.compile(r"^[\w .+-]+(?:\.exe)?$", flags=re.IGNORECASE)
SOFTWARE_INSTALL_RE = re.compile(
    r"\b(?:open\s+chrome\s+and\s+)?(?:download|install|download\s+and\s+install)\s+(.+)$",
    flags=re.IGNORECASE,
)

def _task(task_id: int, agent: str, task: str, risk: str = "low", depends_on: List[int] = None) -> Dict[str, Any]:
    return {
        "id": task_id,
        "agent": agent,
        "task": task,
        "depends_on": depends_on or [],
        "risk": risk,
    }

def _strip_polite_prefix(command: str) -> str:
    text = command.strip()
    text = re.sub(r"^(hello|hi|hey)\s*,?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^(please|can you|could you|would you)\s+", "", text, flags=re.IGNORECASE)
    return text.strip()

def _is_simple_app_name(text: str) -> bool:
    candidate = text.strip().strip("\"'")
    if not candidate or COMPOUND_ACTION_RE.search(candidate):
        return False
    return bool(SIMPLE_APP_RE.fullmatch(candidate))

def _plan_with_rules(command: str) -> List[Dict[str, Any]]:
    """Deterministic plans for common local operations that should not need an LLM."""
    text = _strip_polite_prefix(command)

    folder_path = _folder_path_from_text(text)
    if folder_path:
        return [_task(1, "file_agent", json.dumps({"operation": "create_dir", "path": folder_path}))]

    write_file_plan = _structured_file_task(text)
    if write_file_plan:
        return [_task(1, "file_agent", write_file_plan)]

    notepad_match = re.fullmatch(
        r"(?:open|launch|start)\s+notepad(?:\.exe)?(?:\s+and\s+type\s+(.+))?",
        text,
        flags=re.IGNORECASE,
    )
    if notepad_match:
        typed_text = (notepad_match.group(1) or "").strip().strip("\"'")
        task_text = f"open notepad and type {typed_text}" if typed_text else "open notepad"
        return [_task(1, "pc_controller", task_text)]

    notepad_write_match = re.fullmatch(
        r"(?:open\s+notepad(?:\.exe)?\s+(?:and\s+)?)?(?:write|draft|compose|create|generate|type)\s+(.+?)\s+(?:in|into|on)\s+notepad(?:\.exe)?",
        text,
        flags=re.IGNORECASE,
    )
    if notepad_write_match:
        request = notepad_write_match.group(1).strip().strip("\"'")
        return [_task(1, "pc_controller", f"write {request} in notepad")]

    install_match = SOFTWARE_INSTALL_RE.search(text)
    if install_match:
        software = install_match.group(1).strip().strip("\"'. ")
        software = re.sub(r"^(?:and\s+install|install)\s+", "", software, flags=re.IGNORECASE).strip()
        if software:
            return [
                _task(1, "research_agent", f"Locate the official download page or Chrome Web Store URL for {software}."),
                _task(2, "pc_controller", "Open Google Chrome browser."),
                _task(
                    3,
                    "pc_controller",
                    f"Navigate to the official URL discovered in task 1 and initiate the {software} download or extension installation.",
                    "high",
                    [1, 2],
                ),
                _task(
                    4,
                    "pc_controller",
                    f"Run the downloaded installer or complete the browser extension installation for {software}.",
                    "high",
                    [3],
                ),
            ]

    app_match = re.fullmatch(r"(?:open|launch|start)\s+(.+)", text, flags=re.IGNORECASE)
    if app_match:
        app_name = app_match.group(1).strip()
        if _is_simple_app_name(app_name):
            return [_task(1, "pc_controller", f"open app {app_name}")]

    if re.search(r"\b(search|research|look up|find information|google)\b", text, flags=re.IGNORECASE):
        return [_task(1, "research_agent", text)]

    return []

def _extract_windows_path(text: str) -> str:
    quoted = re.search(r"[\"']([A-Za-z]:\\[^\"'\n]+)[\"']", text)
    if quoted:
        return quoted.group(1).rstrip(". ")
    raw = re.search(WINDOWS_PATH_RE, text)
    return raw.group(0).rstrip(". ") if raw else ""

def _extract_file_path(text: str) -> str:
    absolute_path = _extract_windows_path(text)
    if absolute_path:
        return absolute_path
    quoted = re.search(rf"[\"']({RELATIVE_FILE_RE})[\"']", text, flags=re.IGNORECASE)
    if quoted:
        return quoted.group(1).strip().rstrip(". ")
    raw = re.search(RELATIVE_FILE_RE, text, flags=re.IGNORECASE)
    return raw.group(0).strip().rstrip(". ") if raw else ""

def _folder_path_from_text(text: str) -> str:
    if not re.search(r"\b(create|make|mkdir)\b.*\b(folder|directory|dir)\b", text, flags=re.IGNORECASE):
        return ""

    absolute_path = _extract_windows_path(text)
    if absolute_path:
        return absolute_path

    name_match = re.search(
        r"(?:with\s+name\s+of|named|called|name)\s+[\"']?([^\"']+?)[\"']?$",
        text,
        flags=re.IGNORECASE,
    )
    name = name_match.group(1).strip().strip(".") if name_match else ""
    if not name:
        tail_match = re.search(r"\b(?:folder|directory|dir)\s+[\"']?([^\"']+?)[\"']?$", text, flags=re.IGNORECASE)
        name = tail_match.group(1).strip().strip(".") if tail_match else ""
    if not name:
        return ""

    drive_match = re.search(r"\b(?:in|on)\s+(?:the\s+)?([A-Za-z])\s*(?:drive|:)\b", text, flags=re.IGNORECASE)
    if drive_match:
        return f"{drive_match.group(1).upper()}:\\{name}"
    return name

def _structured_file_task(text: str) -> str:
    path = _extract_file_path(text)
    lower = text.lower()
    if path and ("exists" in lower or "check if" in lower):
        return json.dumps({"operation": "exists", "path": path})
    if path and re.search(r"\b(create|make)\b.*\b(directory|folder)\b", lower):
        return json.dumps({"operation": "create_dir", "path": path})
    if "write permission" in lower or "write permissions" in lower:
        target = path or ("C:\\" if re.search(r"\bc\s*:\s*drive|\bc\s*drive|\bc:\\", lower) else ".")
        return json.dumps({"operation": "check_write_permission", "path": target})
    if path and re.search(rf"\b(create|write|edit|append|save)\b.*(?:\bfile\b|\.{FILE_EXT_RE}\b)", lower):
        content = ""
        table_match = re.search(r"numbers?\s+(\d+)\s+to\s+(\d+)", text, flags=re.IGNORECASE)
        if table_match:
            start = int(table_match.group(1))
            end = int(table_match.group(2))
            step = 1 if start <= end else -1
            content = "\t".join(str(i) for i in range(start, end + step, step))
        if not content:
            content = _extract_write_content(text, path)
        return json.dumps({"operation": "write", "path": path, "content": content})
    return ""

def _extract_write_content(text: str, path: str) -> str:
    escaped_path = re.escape(path)
    write_to_match = re.search(rf"\bwrite\s+(.+?)\s+to\s+[\"']?{escaped_path}[\"']?", text, flags=re.IGNORECASE)
    if write_to_match:
        return write_to_match.group(1).strip()
    write_after_path = re.search(rf"[\"']?{escaped_path}[\"']?.*?\bwrite\s+(.+?)(?:\s+into\s+it)?$", text, flags=re.IGNORECASE)
    if write_after_path:
        return write_after_path.group(1).strip()
    content_match = re.search(r"(?:content)\s+(.+)$", text, flags=re.IGNORECASE)
    return content_match.group(1).strip() if content_match else ""

def _normalize_task(agent: str, task_text: str) -> Dict[str, str]:
    structured_file_task = _structured_file_task(task_text)
    if structured_file_task:
        return {"agent": "file_agent", "task": structured_file_task}
    return {"agent": agent, "task": task_text}

def _validate_tasks(tasks: Any) -> List[Dict[str, Any]]:
    if isinstance(tasks, dict) and "tasks" in tasks:
        tasks = tasks["tasks"]
    if not isinstance(tasks, list):
        return []

    normalized_items = []
    for index, item in enumerate(tasks, start=1):
        if not isinstance(item, dict):
            continue
        agent = item.get("agent")
        task = item.get("task")
        if agent not in VALID_AGENTS or not isinstance(task, str) or not task.strip():
            continue
        normalized = _normalize_task(agent, task.strip())
        normalized_items.append({
            "id": int(item.get("id") or index),
            "agent": normalized["agent"],
            "task": normalized["task"],
            "depends_on": item.get("depends_on") if isinstance(item.get("depends_on"), list) else [],
            "risk": "high" if item.get("risk") == "high" else "low",
        })

    file_write_or_create = [
        item for item in normalized_items
        if item["agent"] == "file_agent"
        and any(op in item["task"] for op in ['"operation": "write"', '"operation": "create_dir"', '"operation": "append"'])
    ]
    preflight_ids = {
        item["id"] for item in normalized_items
        if item["agent"] == "file_agent"
        and any(op in item["task"] for op in ['"operation": "exists"', '"operation": "check_write_permission"'])
    }

    valid_tasks = []
    for item in normalized_items:
        if file_write_or_create and item["id"] in preflight_ids:
            logger.info(f"Dropping unnecessary file preflight task: {item}")
            continue
        item["depends_on"] = [dep for dep in item["depends_on"] if dep not in preflight_ids]
        valid_tasks.append(item)

    return valid_tasks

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
    rule_plan = _plan_with_rules(command)
    if rule_plan:
        logger.info(f"Rule-based orchestrator plan: {rule_plan}")
        return rule_plan

    try:
        content = await execute_groq_completion(
            model=settings.ORCHESTRATOR_MODEL,
            messages=[
                {"role": "system", "content": ORCHESTRATOR_SYSTEM},
                {"role": "user", "content": f"Command: {command}\nContext: {json.dumps(context)}"},
            ],
            temperature=0.1,
            max_tokens=1200,
            response_format={"type": "json_object"},
        )
        content_clean = _clean_json_response(content)
        logger.info(f"Orchestrator plan: {content_clean}")
        return _validate_tasks(json.loads(content_clean))
    except Exception as e:
        logger.error(f"plan_tasks failed: {e}")
        fallback_task = _strip_polite_prefix(command)
        return [_task(1, "pc_controller", fallback_task, "high" if HIGH_RISK_ACTION_RE.search(fallback_task) else "low")]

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
    if failed_task.get("agent") == "pc_controller" and "json" in error.lower():
        logger.info("Skipping LLM replan for non-JSON pc_controller failure.")
        return original_plan

    system_prompt = (
        "You are JARVIS, an autonomous PC agent orchestrator.\n"
        "A task in the plan has failed. Replan or adjust the remaining task list using the failure details and pc_controller action history. Respond with ONLY a JSON object shaped like {\"tasks\": [...]}.\n"
        "Each task uses this format: { \"id\": int, \"agent\": \"pc_controller|code_agent|research_agent|file_agent\", \"task\": \"description\", \"depends_on\": [task_ids], \"risk\": \"low|high\" }\n"
        "For pc_controller failures, do not blindly repeat the same task text. If history shows a wrong page, ask for direct URL navigation; if history shows missed clicks, ask for a keyboard shortcut or a more specific visible target; if history shows loading, add a wait/checkpoint; if history shows an installer dialog, continue from the visible installer state.\n"
        "Keep already completed checkpoints intact. Do not add permission preflight tasks for direct file writes/creates. Route filesystem work to file_agent, not pc_controller."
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
            response_format={"type": "json_object"},
        )
        content_clean = _clean_json_response(content)
        logger.info(f"Replan: {content_clean}")
        replanned = _validate_tasks(json.loads(content_clean))
        return replanned or original_plan
    except Exception as e:
        logger.error(f"replan_after_failure failed: {e}")
        return original_plan
