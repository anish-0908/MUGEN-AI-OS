import subprocess
import os
import sys
import tempfile
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("jarvis.shell")

def run_command(command: str, cwd: Optional[str] = None, timeout: int = 60) -> Dict[str, Any]:
    """Execute a shell command with a timeout."""
    try:
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        try:
            stdout, stderr = process.communicate(timeout=timeout)
            return {
                "success": process.returncode == 0,
                "stdout": stdout,
                "stderr": stderr,
                "returncode": process.returncode
            }
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
            return {
                "success": False,
                "stdout": stdout,
                "stderr": stderr + f"\n[Command timed out after {timeout}s]",
                "returncode": -1
            }
    except FileNotFoundError as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "returncode": -1
        }
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "returncode": -1
        }

def run_python(code: str, cwd: Optional[str] = None, timeout: int = 60) -> Dict[str, Any]:
    """Write Python code to a temp file and execute it."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code)
        tmp_path = f.name
    try:
        python_exe = sys.executable
        return run_command(f'"{python_exe}" "{tmp_path}"', cwd=cwd, timeout=timeout)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

def run_node(code: str, cwd: Optional[str] = None, timeout: int = 60) -> Dict[str, Any]:
    """Write Node.js code to a temp file and execute it."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(code)
        tmp_path = f.name
    try:
        return run_command(f'node "{tmp_path}"', cwd=cwd, timeout=timeout)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
