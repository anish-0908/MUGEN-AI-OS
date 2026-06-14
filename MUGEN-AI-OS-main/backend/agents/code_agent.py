import json
import logging
import os
import httpx
from typing import Dict, Any, List
from backend.config import GROQ_CHAT_URL, GROQ_API_KEY, CODE_MODEL, MAX_RETRIES
from backend.tools import shell

logger = logging.getLogger("jarvis.code_agent")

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

async def execute_code_task(task: str, workspace: str, emit_log) -> Dict[str, Any]:
    """Execute a coding task by generating, running, and self-repairing code."""
    url = GROQ_CHAT_URL
    system_prompt = (
        "You are JARVIS, an expert software engineer.\n"
        "Generate a file plan to solve the given coding task. Respond ONLY with a JSON object in this format:\n"
        "{\n"
        "  \"files\": {\n"
        "    \"main.py\": \"python code here\",\n"
        "    \"utils.py\": \"optional helper code\"\n"
        "  },\n"
        "  \"entrypoint\": \"main.py\"\n"
        "}"
    )

    await emit_log("agent_progress", {"agent": "code_agent", "message": "Planning code structure..."})

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {
        "model": CODE_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Task: {task}"}
        ],
        "temperature": 0.2
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code != 200:
                return {"success": False, "error": f"Groq failed with status {response.status_code}"}
            
            result = response.json()
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            cleaned = _clean_json(content)
            plan = json.loads(cleaned)

            files = plan.get("files", {})
            entrypoint = plan.get("entrypoint", "")

            if not files:
                return {"success": False, "error": "No files generated in code plan"}

            # Write files
            files_created = await write_files(files, workspace)
            msg = f"Wrote {len(files_created)} file(s) to workspace: {', '.join(files_created)}"
            await emit_log("agent_progress", {"agent": "code_agent", "message": msg})

            # Run files
            entry_path = os.path.join(workspace, entrypoint)
            logger.info(f"Running entrypoint: {entry_path}")
            await emit_log("agent_progress", {"agent": "code_agent", "message": f"Running entrypoint {entrypoint}..."})
            
            run_result = shell.run_python("", cwd=workspace) # just default run
            # Wait, shell.run_python writes code to a file. 
            # We want to run the generated entrypoint file. So let's run it with shell.run_command:
            python_exe = "python" # or sys.executable
            import sys
            python_exe = sys.executable

            run_result = shell.run_command(f'"{python_exe}" "{entrypoint}"', cwd=workspace)

            attempts = 0
            while not run_result.get("success") and attempts < MAX_RETRIES:
                attempts += 1
                error_msg = run_result.get("stderr", "") or run_result.get("stdout", "")
                msg = f"Execution failed (Attempt {attempts}/{MAX_RETRIES}). Error: {error_msg[:100]}... Retrying repair..."
                await emit_log("agent_progress", {"agent": "code_agent", "message": msg})

                # Let's fix the code
                # For simplicity, we fix the entrypoint file
                old_code = files.get(entrypoint, "")
                fixed_code = await fix_code(old_code, error_msg, entrypoint)
                
                # Write the fixed code back
                files[entrypoint] = fixed_code
                await write_files({entrypoint: fixed_code}, workspace)

                # Re-run
                run_result = shell.run_command(f'"{python_exe}" "{entrypoint}"', cwd=workspace)

            if run_result.get("success"):
                output = run_result.get("stdout", "").strip()
                await emit_log("agent_progress", {"agent": "code_agent", "message": "Code ran successfully!"})
                if output:
                    await emit_log("agent_progress", {"agent": "code_agent", "message": f"Output:\n{output}"})
                return {
                    "success": True,
                    "files_created": files_created,
                    "output": output,
                    "error": None
                }
            else:
                return {
                    "success": False,
                    "files_created": files_created,
                    "output": run_result.get("stdout", ""),
                    "error": run_result.get("stderr", "")
                }

    except Exception as e:
        logger.error(f"execute_code_task failed: {e}")
        return {"success": False, "error": str(e)}

async def write_files(file_plan: Dict[str, str], workspace: str) -> List[str]:
    """Write files specified in file_plan to the workspace directory."""
    created_paths = []
    os.makedirs(workspace, exist_ok=True)
    for filename, content in file_plan.items():
        filepath = os.path.join(workspace, filename)
        # Ensure directories exist if name has subdirectories
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        created_paths.append(filename)
    return created_paths

async def fix_code(code: str, error: str, filename: str) -> str:
    """Ask Ollama to fix a code file based on a traceback/error message."""
    url = GROQ_CHAT_URL
    system_prompt = (
        "You are JARVIS, an expert software engineer.\n"
        "Fix the provided code file based on the traceback/error. Respond with ONLY the updated complete file content.\n"
        "Do NOT wrap the code in backticks or markdown, just return raw code."
    )
    user_prompt = (
        f"File Name: {filename}\n\n"
        f"Code:\n{code}\n\n"
        f"Traceback/Error:\n{error}\n\n"
        "Fixed Code:"
    )
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {
        "model": CODE_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.1
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                fixed_content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                # Clean code if model added markdown backticks regardless
                if fixed_content.startswith("```"):
                    fixed_content = _clean_json(fixed_content)
                return fixed_content
            return code
    except Exception as e:
        logger.error(f"fix_code failed: {e}")
        return code
