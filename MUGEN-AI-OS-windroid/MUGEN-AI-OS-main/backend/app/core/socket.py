import socketio
import logging
from datetime import datetime

logger = logging.getLogger("jarvis.socket")

# Concurrency-safe, singleton Socket.io async server instance
sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')

async def emit_log(event: str, data: dict):
    """Emit logs and events to the frontend client through Socket.io."""
    try:
        payload = {**data, "timestamp": datetime.now().isoformat()}
        await sio.emit(event, payload)
    except Exception as e:
        logger.error(f"Socket.io emit failed: {e}")
