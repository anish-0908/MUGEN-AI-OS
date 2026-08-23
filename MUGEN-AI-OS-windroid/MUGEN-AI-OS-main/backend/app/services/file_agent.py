import os
import shutil
import csv
import json
import logging
import re
import tempfile
from typing import Dict, Any, List
from backend.app.core.config import settings

logger = logging.getLogger("jarvis.file_agent")

CONTENT_GENERATION_RE = re.compile(
    r"\b(essay|paragraph|article|story|poem|letter|email|application|speech|report|summary|blog|content|description|note|notes)\b",
    flags=re.IGNORECASE,
)

def _resolve_path(path: str) -> str:
    """Ensure path is resolved, treating relative paths as relative to WORKSPACE_DIR."""
    path_str = str(path)
    if os.path.isabs(path_str):
        return os.path.normpath(path_str)
    return os.path.normpath(os.path.join(settings.WORKSPACE_DIR, path_str))

def read_file(path: str) -> dict:
    """Read a text file."""
    try:
        resolved = _resolve_path(path)
        with open(resolved, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        return {"success": True, "content": content}
    except Exception as e:
        logger.error(f"read_file failed: {e}")
        return {"success": False, "error": str(e)}

def path_exists(path: str) -> dict:
    """Check whether a path exists."""
    try:
        resolved = _resolve_path(path)
        exists = os.path.exists(resolved)
        return {
            "success": True,
            "exists": exists,
            "path": resolved,
            "action_taken": "exists",
            "verified": True,
            "summary": f"Path exists: {resolved}" if exists else f"Path does not exist: {resolved}",
        }
    except Exception as e:
        logger.error(f"path_exists failed: {e}")
        return {"success": False, "error": str(e), "action_taken": "exists", "verified": True}

def write_file(path: str, content: str) -> dict:
    """Write content to a file, creating directories if needed."""
    try:
        resolved = _resolve_path(path)
        os.makedirs(os.path.dirname(resolved), exist_ok=True)
        with open(resolved, "w", encoding="utf-8") as f:
            f.write(content)
        written = os.path.exists(resolved)
        return {
            "success": written,
            "path": resolved,
            "bytes": len(content.encode("utf-8")),
            "action_taken": "write",
            "verified": True,
            "summary": f"Wrote file: {resolved}",
        }
    except Exception as e:
        logger.error(f"write_file failed: {e}")
        return {"success": False, "error": str(e), "action_taken": "write", "verified": True}

def check_write_permission(path: str) -> dict:
    """Attempt a real temp-file write/delete in the target directory."""
    resolved = _resolve_path(path)
    target_dir = resolved if os.path.isdir(resolved) else os.path.dirname(resolved)
    if not target_dir:
        target_dir = str(settings.WORKSPACE_DIR)
    try:
        os.makedirs(target_dir, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(prefix="mugen_write_test_", suffix=".tmp", dir=target_dir)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("permission_check")
        os.remove(temp_path)
        return {
            "success": True,
            "path": target_dir,
            "action_taken": "check_write_permission",
            "verified": True,
            "summary": f"Write permission verified for: {target_dir}",
        }
    except Exception as e:
        logger.error(f"check_write_permission failed: {e}")
        return {
            "success": False,
            "path": target_dir,
            "error": str(e),
            "action_taken": "check_write_permission",
            "verified": True,
            "summary": f"Write permission check failed for: {target_dir}",
        }

def append_file(path: str, content: str) -> dict:
    """Append content to a file."""
    try:
        resolved = _resolve_path(path)
        with open(resolved, "a", encoding="utf-8") as f:
            f.write(content)
        return {"success": True, "path": resolved}
    except Exception as e:
        logger.error(f"append_file failed: {e}")
        return {"success": False, "error": str(e)}

def move_file(src: str, dst: str) -> dict:
    """Move a file or directory."""
    try:
        resolved_src = _resolve_path(src)
        resolved_dst = _resolve_path(dst)
        os.makedirs(os.path.dirname(resolved_dst), exist_ok=True)
        shutil.move(resolved_src, resolved_dst)
        return {"success": True, "src": resolved_src, "dst": resolved_dst}
    except Exception as e:
        logger.error(f"move_file failed: {e}")
        return {"success": False, "error": str(e)}

def copy_file(src: str, dst: str) -> dict:
    """Copy a file or directory."""
    try:
        resolved_src = _resolve_path(src)
        resolved_dst = _resolve_path(dst)
        os.makedirs(os.path.dirname(resolved_dst), exist_ok=True)
        if os.path.isdir(resolved_src):
            shutil.copytree(resolved_src, resolved_dst, dirs_exist_ok=True)
        else:
            shutil.copy2(resolved_src, resolved_dst)
        return {"success": True, "src": resolved_src, "dst": resolved_dst}
    except Exception as e:
        logger.error(f"copy_file failed: {e}")
        return {"success": False, "error": str(e)}

def delete_file(path: str) -> dict:
    """Delete a file or directory."""
    try:
        resolved = _resolve_path(path)
        if os.path.isdir(resolved):
            shutil.rmtree(resolved)
        elif os.path.isfile(resolved):
            os.remove(resolved)
        else:
            return {"success": False, "error": f"File or directory not found: {resolved}"}
        return {"success": True, "path": resolved}
    except Exception as e:
        logger.error(f"delete_file failed: {e}")
        return {"success": False, "error": str(e)}

def list_directory(path: str) -> dict:
    """List directory files with metadata."""
    try:
        resolved = _resolve_path(path)
        if not os.path.exists(resolved):
            return {"success": False, "error": "Directory does not exist"}
        files_info = []
        for entry in os.scandir(resolved):
            files_info.append({
                "name": entry.name,
                "type": "file" if entry.is_file() else "directory",
                "size": entry.stat().st_size if entry.is_file() else 0
            })
        return {"success": True, "files": files_info}
    except Exception as e:
        logger.error(f"list_directory failed: {e}")
        return {"success": False, "error": str(e)}

def create_directory(path: str) -> dict:
    """Create a directory recursively."""
    try:
        resolved = _resolve_path(path)
        os.makedirs(resolved, exist_ok=True)
        return {
            "success": True,
            "path": resolved,
            "action_taken": "create_dir",
            "verified": os.path.isdir(resolved),
            "summary": f"Created directory: {resolved}",
        }
    except Exception as e:
        logger.error(f"create_directory failed: {e}")
        return {"success": False, "error": str(e)}

def _run_operation(data: Dict[str, Any]) -> dict:
    op = data.get("operation")
    if op == "exists":     return path_exists(data["path"])
    if op == "check_write_permission": return check_write_permission(data["path"])
    if op == "read":       return read_file(data["path"])
    if op == "write":      return write_file(data["path"], data["content"])
    if op == "append":     return append_file(data["path"], data["content"])
    if op == "move":       return move_file(data["src"], data["dst"])
    if op == "copy":       return copy_file(data["src"], data["dst"])
    if op == "delete":     return delete_file(data["path"])
    if op == "list":       return list_directory(data["path"])
    if op == "create_dir": return create_directory(data["path"])
    if op == "search":     return search_content(data["directory"], data["query"])
    if op == "parse_pdf":  return parse_pdf(data["path"])
    if op == "parse_csv":  return parse_csv(data["path"])
    return {"success": False, "error": f"Unsupported file operation: {op}"}

def _should_generate_content(content: str) -> bool:
    if not content:
        return False
    if (content.startswith("\"") and content.endswith("\"")) or (content.startswith("'") and content.endswith("'")):
        return False
    return bool(CONTENT_GENERATION_RE.search(content))

async def _generate_file_content(prompt: str) -> str:
    from backend.app.services.llm_service import execute_groq_completion

    system_prompt = (
        "You are JARVIS's content generation model. Generate the actual text the user wants written to a file, "
        "not instructions about writing it. Return only the final content, with no markdown fences, no preface, "
        "and no explanation."
    )
    content = await execute_groq_completion(
        model=settings.CONTENT_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"User requested this content: {prompt}\n\nWrite the complete content now. If no length is specified, keep it concise but complete."},
        ],
        temperature=0.7,
        max_tokens=1200,
    )
    return content.strip().strip("`").strip()

async def _prepare_write_content(data: Dict[str, Any], emit_log) -> Dict[str, Any]:
    if data.get("operation") not in {"write", "append"}:
        return data
    content = str(data.get("content", ""))
    if _should_generate_content(content):
        await emit_log("agent_progress", {"agent": "file_agent", "message": f"Generating file content with {settings.CONTENT_MODEL}..."})
        data = {**data, "content": await _generate_file_content(content)}
    return data

def _parse_local_file_task(task: str) -> Dict[str, Any]:
    text = task.strip()
    text = re.sub(r"^(hello|hi|hey)\s*,?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^(please|can you|could you|would you)\s+", "", text, flags=re.IGNORECASE)

    folder_path = _folder_path_from_text(text)
    if folder_path:
        return {"operation": "create_dir", "path": folder_path}

    path = _extract_file_path(text)
    lower = text.lower()
    if path and ("exists" in lower or "check if" in lower):
        return {"operation": "exists", "path": path}
    if "write permission" in lower or "write permissions" in lower:
        target = path or ("C:\\" if re.search(r"\bc\s*:\s*drive|\bc\s*drive|\bc:\\", lower) else ".")
        return {"operation": "check_write_permission", "path": target}
    if path and re.search(r"\b(create|write|edit|append|save)\b.*(?:\bfile\b|\.(?:txt|py|json|csv|md)\b)", lower):
        content = ""
        table_match = re.search(r"numbers?\s+(\d+)\s+to\s+(\d+)", text, flags=re.IGNORECASE)
        if table_match:
            start = int(table_match.group(1))
            end = int(table_match.group(2))
            step = 1 if start <= end else -1
            content = "\t".join(str(i) for i in range(start, end + step, step))
        if not content:
            content = _extract_write_content(text, path)
        return {"operation": "write", "path": path, "content": content}

    return {}

def _extract_path(text: str) -> str:
    quoted_path = re.search(r"[\"']([A-Za-z]:\\[^\"'\n]+)[\"']", text)
    if quoted_path:
        return quoted_path.group(1).rstrip(". ")
    path_match = re.search(r"[A-Za-z]:\\[^\s\"'\n]+", text)
    return path_match.group(0).rstrip(". ") if path_match else ""

def _extract_file_path(text: str) -> str:
    absolute_path = _extract_path(text)
    if absolute_path:
        return absolute_path
    quoted_path = re.search(r"[\"']([\w .\\/:-]+\.(?:txt|py|json|csv|md))[\"']", text, flags=re.IGNORECASE)
    if quoted_path:
        return quoted_path.group(1).strip().rstrip(". ")
    path_match = re.search(r"[\w.\\/:-]+\.(?:txt|py|json|csv|md)", text, flags=re.IGNORECASE)
    return path_match.group(0).strip().rstrip(". ") if path_match else ""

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

def _folder_path_from_text(text: str) -> str:
    if not re.search(r"\b(create|make|mkdir)\b.*\b(folder|directory|dir)\b", text, flags=re.IGNORECASE):
        return ""

    absolute_path = _extract_path(text)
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

def search_content(directory: str, query: str) -> dict:
    """Grep-style search for query string within files in directory."""
    try:
        resolved_dir = _resolve_path(directory)
        matches = []
        for root, _, files in os.walk(resolved_dir):
            for file in files:
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        for i, line in enumerate(f, 1):
                            if query.lower() in line.lower():
                                matches.append({
                                    "file": os.path.relpath(filepath, resolved_dir),
                                    "line": i,
                                    "content": line.strip()
                                })
                except Exception:
                    continue
        return {"success": True, "matches": matches}
    except Exception as e:
        logger.error(f"search_content failed: {e}")
        return {"success": False, "error": str(e)}

def parse_pdf(path: str) -> dict:
    """Extract text from PDF file."""
    try:
        import pdfplumber
        resolved = _resolve_path(path)
        text = ""
        with pdfplumber.open(resolved) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        return {"success": True, "content": text}
    except Exception as e:
        logger.error(f"parse_pdf failed: {e}")
        return {"success": False, "error": str(e)}

def parse_csv(path: str) -> dict:
    """Parse CSV file."""
    try:
        resolved = _resolve_path(path)
        rows = []
        with open(resolved, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(dict(row))
        return {"success": True, "rows": rows}
    except Exception as e:
        logger.error(f"parse_csv failed: {e}")
        return {"success": False, "error": str(e)}

async def execute_file_task(task: str, emit_log, state=None) -> dict:
    """Parse task string to determine which operation, execute it, and return result."""
    await emit_log("agent_progress", {"agent": "file_agent", "message": f"Parsing file task: '{task}'"})

    local_op = _parse_local_file_task(task)
    if local_op:
        await emit_log("agent_progress", {"agent": "file_agent", "message": f"Executing local operation '{local_op['operation']}'"})
        local_op = await _prepare_write_content(local_op, emit_log)
        return _run_operation(local_op)

    # 1. Try parsing as JSON first
    try:
        cleaned_task = task.strip()
        if "{" in cleaned_task and "}" in cleaned_task:
            cleaned_task = cleaned_task[cleaned_task.index("{"):cleaned_task.rindex("}")+1]
        data = json.loads(cleaned_task)
        op = data.get("operation")
        if op:
            await emit_log("agent_progress", {"agent": "file_agent", "message": f"Executing operation '{op}'"})
            data = await _prepare_write_content(data, emit_log)
            return _run_operation(data)
    except Exception:
        pass

    # 2. Use LLM to parse natural language into a structured operation
    await emit_log("agent_progress", {"agent": "file_agent", "message": "Using LLM to parse natural language task..."})
    try:
        from backend.app.services.llm_service import execute_groq_completion
        from backend.app.core.config import settings
        system_prompt = (
            "You are a file operation parser. Convert the user's natural language file task into a JSON object.\n"
            "Respond ONLY with a JSON object with an 'operation' field and the required fields for that operation:\n"
            "- read:       {\"operation\": \"read\", \"path\": \"...\"}\n"
            "- exists:     {\"operation\": \"exists\", \"path\": \"...\"}\n"
            "- check_write_permission: {\"operation\": \"check_write_permission\", \"path\": \"...\"}\n"
            "- write:      {\"operation\": \"write\", \"path\": \"...\", \"content\": \"...\"}\n"
            "- append:     {\"operation\": \"append\", \"path\": \"...\", \"content\": \"...\"}\n"
            "- delete:     {\"operation\": \"delete\", \"path\": \"...\"}\n"
            "- move:       {\"operation\": \"move\", \"src\": \"...\", \"dst\": \"...\"}\n"
            "- copy:       {\"operation\": \"copy\", \"src\": \"...\", \"dst\": \"...\"}\n"
            "- list:       {\"operation\": \"list\", \"path\": \"...\"}\n"
            "- create_dir: {\"operation\": \"create_dir\", \"path\": \"...\"}\n"
            "- search:     {\"operation\": \"search\", \"directory\": \"...\", \"query\": \"...\"}\n"
            "Use relative paths unless an absolute path is clearly specified."
        )
        raw = await execute_groq_completion(
            model=settings.FAST_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": task}
            ],
            temperature=0.1,
            max_tokens=300
        )
        # Strip markdown if present
        raw = raw.strip()
        if "```" in raw:
            parts = raw.split("```")
            for part in parts[1::2]:
                part = part.strip()
                lines = part.splitlines()
                if lines and lines[0].strip().lower() in ["json", "python"]:
                    part = "\n".join(lines[1:]).strip()
                if part.startswith("{"):
                    raw = part
                    break
        if "{" in raw:
            raw = raw[raw.index("{"):raw.rindex("}")+1]
        data = json.loads(raw)
        op = data.get("operation")
        if op:
            await emit_log("agent_progress", {"agent": "file_agent", "message": f"LLM parsed operation: '{op}'"})
            data = await _prepare_write_content(data, emit_log)
            return _run_operation(data)
    except Exception as e:
        logger.warning(f"LLM file task parsing failed: {e}")

    err_msg = f"File agent could not parse task: '{task}'"
    logger.error(err_msg)
    return {"success": False, "error": err_msg}
