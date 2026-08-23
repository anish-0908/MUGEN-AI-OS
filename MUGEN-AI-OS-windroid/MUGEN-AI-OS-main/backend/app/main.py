import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import socketio

from backend.app.core.config import settings
from backend.app.core.logging import setup_logging
from backend.app.core.socket import sio, emit_log

# Import Routers
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.agent import router as agent_router
from backend.app.api.routes.history import router as history_router
from backend.app.api.routes.voice import router as voice_router

# Configure system logging
setup_logging()
logger = logging.getLogger("jarvis.app")

# Initialize FastAPI App
app = FastAPI(
    title="MUGEN AI - System Control Hub Backend",
    description="Refactored modular FastAPI backend orchestration service for MUGEN AI.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Register API Routers
app.include_router(health_router)
app.include_router(agent_router)
app.include_router(history_router)
app.include_router(voice_router)

# Mount Socket.io ASGI wrapper
socket_app = socketio.ASGIApp(sio, app, socketio_path="/socket.io")

# Socket.io connection handlers
@sio.event
async def connect(sid, environ):
    logger.info(f"Client connected: {sid}")
    await emit_log("agent_progress", {"agent": "system", "message": "🟢 JARVIS connected and ready."})

@sio.event
async def disconnect(sid):
    logger.info(f"Client disconnected: {sid}")

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting server at http://{settings.HOST}:{settings.PORT}")
    uvicorn.run("backend.app.main:socket_app", host=settings.HOST, port=settings.PORT, reload=False)
