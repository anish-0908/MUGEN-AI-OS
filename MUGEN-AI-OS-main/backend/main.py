import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import socketio

from backend.config import HOST, PORT
from backend.tools.approval import resolve_approval
from backend.tools.memory import get_history, get_preference, set_preference
from backend.tools.voice import record_and_transcribe, is_available
from backend.graph import run_graph

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s"
)
logger = logging.getLogger("jarvis.main")

app = FastAPI(title="JARVIS Personal AI OS")
sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')
socket_app = socketio.ASGIApp(sio, app, socketio_path="/socket.io")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Active tasks tracking
_running_tasks: Dict[str, asyncio.Task] = {}

class CommandRequest(BaseModel):
    command: str

class VoiceRequest(BaseModel):
    duration: float = 5.0

class UIConfigRequest(BaseModel):
    agentName: Optional[str] = None
    activeTheme: Optional[str] = None
    avatarStyle: Optional[str] = None
    skills: Optional[Dict[str, bool]] = None
    animationSpeed: Optional[float] = None
    workspacePath: Optional[str] = None
    agentModel: Optional[str] = None

class CredentialRequest(BaseModel):
    provider: str
    value: str

async def emit_log(event: str, data: dict):
    """Emit logs and events to the frontend client through Socket.io."""
    try:
        payload = {**data, "timestamp": datetime.now().isoformat()}
        await sio.emit(event, payload)
    except Exception as e:
        logger.error(f"Socket.io emit failed: {e}")

@sio.event
async def connect(sid, environ):
    logger.info(f"Client connected: {sid}")
    await emit_log("agent_progress", {"agent": "system", "message": "🟢 JARVIS connected and ready."})

@sio.event
async def disconnect(sid):
    logger.info(f"Client disconnected: {sid}")

@app.post("/command")
async def run_command_endpoint(req: CommandRequest):
    """Accepts user command, spins up LangGraph state machine, returns task_id."""
    command_text = req.command.strip()
    if not command_text:
        raise HTTPException(status_code=400, detail="Command cannot be empty")

    task_id = str(len(get_history()) + 1)
    
    async def task_wrapper():
        try:
            # Run LangGraph run_graph async function
            await run_graph(command_text, emit_log)
        except Exception as e:
            logger.exception("Error running agent graph")
            await emit_log("error", {"agent": "system", "error": str(e), "retry": 0})

    # Spin up in the background
    bg_task = asyncio.create_task(task_wrapper())
    _running_tasks[task_id] = bg_task
    
    return {"task_id": task_id}

@app.get("/status")
async def get_status():
    """Retrieve active running command tasks."""
    active_ids = [tid for tid, t in _running_tasks.items() if not t.done()]
    return {
        "active": len(active_ids) > 0,
        "current_tasks": active_ids,
        "completed": len(_running_tasks) - len(active_ids)
    }

@app.post("/approve")
async def approve_endpoint():
    """Endpoint for user action approval."""
    resolve_approval(approved=True)
    return {"status": "approved"}

@app.post("/reject")
async def reject_endpoint():
    """Endpoint for user action rejection."""
    resolve_approval(approved=False)
    return {"status": "rejected"}

@app.get("/history")
async def get_history_endpoint():
    """Retrieve the last 20 logged tasks from the database."""
    return {"history": get_history(20)}

@app.get("/ui/config")
async def get_ui_config():
    """Return settings managed by the desktop control hub."""
    return {
        "config": get_preference("ui_config") or {},
        "credentials": get_preference("credential_providers") or []
    }

@app.post("/ui/config")
async def save_ui_config(req: UIConfigRequest):
    """Persist UI-selected agent name, model, workspace, theme, and enabled skills."""
    payload = req.dict(exclude_none=True)
    current = get_preference("ui_config") or {}
    current.update(payload)
    set_preference("ui_config", current)
    return {"status": "saved", "config": current}

@app.post("/ui/skills")
async def save_ui_skills(skills: Dict[str, bool]):
    """Persist enabled/disabled modules from the dashboard."""
    current = get_preference("ui_config") or {}
    current["skills"] = skills
    set_preference("ui_config", current)
    return {"status": "saved", "skills": skills}

@app.post("/ui/credentials")
async def save_credential(req: CredentialRequest):
    """Store credential values locally for prototype integrations.

    This prototype stores values in the local SQLite preference table. For a
    production build, replace this with OS credential storage or encrypted vaults.
    """
    provider = req.provider.strip().lower()
    if not provider:
        raise HTTPException(status_code=400, detail="Provider is required")
    credentials = get_preference("credentials") or {}
    credentials[provider] = req.value
    set_preference("credentials", credentials)
    providers = sorted(credentials.keys())
    set_preference("credential_providers", providers)
    return {"status": "saved", "provider": provider}

@app.delete("/history")
async def delete_history_endpoint():
    """Wipe SQLite task history."""
    try:
        from backend.tools.memory import _get_db
        conn = _get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM actions")
        cursor.execute("DELETE FROM tasks")
        conn.commit()
        return {"status": "cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/voice")
async def voice_endpoint(req: VoiceRequest):
    """Record and transcribe microphone voice input."""
    if not is_available():
        raise HTTPException(status_code=400, detail="Microphone is not accessible or not found.")
    try:
        await emit_log("agent_progress", {"agent": "voice", "message": "🎤 Recording..."})
        loop = asyncio.get_running_loop()
        # Run record in executor because it is blocking
        text = await loop.run_in_executor(
            None,
            lambda: record_and_transcribe(duration=req.duration)
        )
        return {"text": text}
    except Exception as e:
        logger.error(f"Voice recording endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check for service monitoring."""
    return {"status": "ok", "service": "JARVIS Backend", "version": "1.0.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:socket_app", host=HOST, port=PORT, reload=False)
