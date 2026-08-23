import os
import shutil
import csv
import json
import logging
import re
import httpx
from typing import Dict, Any, List
from backend.config import WORKSPACE_DIR, GROQ_API_KEY, GROQ_CHAT_URL, CONTENT_MODEL

logger = logging.getLogger("jarvis.file_agent")

CONTENT_GENERATION_RE = re.compile(
    r"\b(essay|paragraph|article|story|poem|letter|email|application|speech|report|summary|blog|content|description|note|notes)\b",
    flags=re.IGNORECASE,
)

def _resolve_path(path: str) -> str:
    """Ensure path is resolved, treating relative paths as relative to WORKSPACE_DIR."""
    path_str = str(path)
    if os.path.isabs(path_str):
        # Allow absolute path, but check if we should restrict to workspace
        return os.path.normpath(path_str)
    return os.path.normpath(os.path.join(WORKSPACE_DIR, path_str))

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

def write_file(path: str, content: str) -> dict:
    """Write content to a file, creating directories if needed."""
    try:
        resolved = _resolve_path(path)
        os.makedirs(os.path.dirname(resolved), exist_ok=True)
        with open(resolved, "w", encoding="utf-8") as f:
            f.write(content)
        return {"success": True, "path": resolved}
    except Exception as e:
        logger.error(f"write_file failed: {e}")
        return {"success": False, "error": str(e)}

def _should_generate_content(content: str) -> bool:
    if not content:
        return False
    if (content.startswith("\"") and content.endswith("\"")) or (content.startswith("'") and content.endswith("'")):
        return False
    return bool(CONTENT_GENERATION_RE.search(content))

async def _generate_file_content(prompt: str) -> str:
    system_prompt = (
        "You are JARVIS's content generation model. Generate the actual text the user wants written to a file, "
        "not instructions about writing it. Return only the final content, with no markdown fences, no preface, "
        "and no explanation."
    )
    payload = {
        "model": CONTENT_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"User requested this content: {prompt}\n\nWrite the complete content now. If no length is specified, keep it concise but complete."},
        ],
        "temperature": 0.7,
        "max_tokens": 1200,
    }
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=90.0, trust_env=False) as client:
        response = await client.post(GROQ_CHAT_URL, headers=headers, json=payload)
    response.raise_for_status()
    result = response.json()
    return result["choices"][0]["message"]["content"].strip().strip("`").strip()

async def _prepare_content(content: str, emit_log) -> str:
    if _should_generate_content(content):
        await emit_log("agent_progress", {"agent": "file_agent", "message": f"Generating file content with {CONTENT_MODEL}..."})
        return await _generate_file_content(content)
    return content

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
        return {"success": True, "path": resolved}
    except Exception as e:
        logger.error(f"create_directory failed: {e}")
        return {"success": False, "error": str(e)}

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

async def execute_file_task(task: str, emit_log) -> dict:
    """Parse task string to determine which operation, execute it, and return result."""
    await emit_log("agent_progress", {"agent": "file_agent", "message": f"Parsing file task: '{task}'"})

    # Try parsing as JSON first
    try:
        cleaned_task = task.strip()
        # Find JSON start if surrounded by text
        if "{" in cleaned_task and "}" in cleaned_task:
            cleaned_task = cleaned_task[cleaned_task.index("{"):cleaned_task.rindex("}")+1]
        data = json.loads(cleaned_task)
        op = data.get("operation")
        if op:
            await emit_log("agent_progress", {"agent": "file_agent", "message": f"Executing operation '{op}'"})
            if op == "read":
                return read_file(data["path"])
            elif op == "write":
                data["content"] = await _prepare_content(data["content"], emit_log)
                return write_file(data["path"], data["content"])
            elif op == "append":
                data["content"] = await _prepare_content(data["content"], emit_log)
                return append_file(data["path"], data["content"])
            elif op == "move":
                return move_file(data["src"], data["dst"])
            elif op == "copy":
                return copy_file(data["src"], data["dst"])
            elif op == "delete":
                return delete_file(data["path"])
            elif op == "list":
                return list_directory(data["path"])
            elif op == "create_dir":
                return create_directory(data["path"])
            elif op == "search":
                return search_content(data["directory"], data["query"])
            elif op == "parse_pdf":
                return parse_pdf(data["path"])
            elif op == "parse_csv":
                return parse_csv(data["path"])
    except Exception:
        pass

    # Regex/Keyword parsing fallback
    task_lower = task.lower()
    
    # Write file pattern
    write_match = re.search(r"(?:write|save|create)\s+['\"]?(.*?)['\"]?\s+to\s+['\"]?(.*?)['\"]?$", task, re.IGNORECASE)
    if not write_match:
        write_match = re.search(r"(?:write|save|create)\s+file\s+['\"]?(.*?)['\"]?\s+with\s+['\"]?(.*?)['\"]?$", task, re.IGNORECASE)
    
    # Simple write matcher
    if "write" in task_lower or "create file" in task_lower or "save" in task_lower:
        # Try to extract content and path
        # E.g. "Save the README to research-output/README.md"
        # Or "create a file called research-output/README.md with content X"
        path = None
        content = ""
        # Look for path
        path_match = re.search(r"(?:in|to|called|at)\s+['\"]?([a-zA-Z0-9_\-\.\/\\: ]+\.[a-zA-Z0-9]+)['\"]?", task, re.IGNORECASE)
        if path_match:
            path = path_match.group(1).strip()
        
        # Look for content in the task or check if it was stored in context/memory
        # If no path found, we try to grab any path-like string
        if not path:
            path_match = re.search(r"([a-zA-Z0-9_\-\.\/\\: ]+\.[a-zA-Z0-9]+)", task)
            if path_match:
                path = path_match.group(1).strip()
        
        if path:
            # Check if we have some content
            content_match = re.search(r"content\s+['\"]?(.*?)['\"]?$", task, re.IGNORECASE)
            if content_match:
                content = content_match.group(1)
            else:
                content = task # fallback to task itself as content or empty
            content = await _prepare_content(content, emit_log)
            return write_file(path, content)

    # Read file
    if "read" in task_lower or "view" in task_lower or "cat" in task_lower or "content" in task_lower:
        path_match = re.search(r"([a-zA-Z0-9_\-\.\/\\: ]+\.[a-zA-Z0-9]+)", task)
        if path_match:
            return read_file(path_match.group(1).strip())

    # Create directory
    if "create folder" in task_lower or "create directory" in task_lower or "mkdir" in task_lower or "folder called" in task_lower:
        path_match = re.search(r"(?:folder|directory|called|mkdir)\s+['\"]?([a-zA-Z0-9_\-\.\/\\: ]+)['\"]?", task, re.IGNORECASE)
        if path_match:
            return create_directory(path_match.group(1).strip())

    # Delete file
    if "delete" in task_lower or "remove" in task_lower or "rm" in task_lower:
        path_match = re.search(r"([a-zA-Z0-9_\-\.\/\\: ]+\.[a-zA-Z0-9]+)", task)
        if path_match:
            return delete_file(path_match.group(1).strip())

    # List directory
    if "list" in task_lower or "dir" in task_lower or "ls" in task_lower:
        path_match = re.search(r"(?:list|dir|ls)\s+['\"]?([a-zA-Z0-9_\-\.\/\\: ]+)['\"]?", task, re.IGNORECASE)
        path = path_match.group(1).strip() if path_match else "."
        return list_directory(path)

    # Fallback error
    err_msg = f"Pure python file_agent could not parse task string: '{task}'"
    logger.error(err_msg)
    return {"success": False, "error": err_msg}
