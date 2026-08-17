import asyncio
import logging
from typing import Dict
from fastapi import APIRouter, HTTPException

from backend.app.schemas.agent import CommandRequest, CommandResponse, StatusResponse
from backend.app.services.agent_service import run_graph
from backend.app.services.memory_service import get_history
from backend.app.services.approval_service import resolve_approval
from backend.app.core.socket import emit_log

logger = logging.getLogger("jarvis.api.agent")

router = APIRouter(tags=["Agent"])

# Active tasks tracking
_running_tasks: Dict[str, asyncio.Task] = {}

@router.post("/command", response_model=CommandResponse, summary="Execute User Command")
async def run_command_endpoint(req: CommandRequest):
    """Accepts user command, spins up LangGraph state machine in the background, returns task_id."""
    command_text = req.command.strip()
    if not command_text:
        raise HTTPException(status_code=400, detail="Command cannot be empty")

    # task_id derived from database history size
    task_id = str(len(get_history()) + 1)
    
    async def task_wrapper():
        try:
            await run_graph(command_text, emit_log)
        except Exception as e:
            logger.exception("Error running agent graph")
            await emit_log("error", {"agent": "system", "error": str(e), "retry": 0})

    # Spin up task asynchronously
    bg_task = asyncio.create_task(task_wrapper())
    _running_tasks[task_id] = bg_task
    
    return {"task_id": task_id}

@router.get("/status", response_model=StatusResponse, summary="Get Active Tasks Status")
async def get_status():
    """Retrieve active running command tasks."""
    active_ids = [tid for tid, t in _running_tasks.items() if not t.done()]
    return {
        "active": len(active_ids) > 0,
        "current_tasks": active_ids,
        "completed": len(_running_tasks) - len(active_ids)
    }

@router.post("/approve", summary="Approve High Risk Action")
async def approve_endpoint():
    """Endpoint for user action approval."""
    resolve_approval(approved=True)
    return {"status": "approved"}

@router.post("/reject", summary="Reject High Risk Action")
async def reject_endpoint():
    """Endpoint for user action rejection."""
    resolve_approval(approved=False)
    return {"status": "rejected"}
