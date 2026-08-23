import asyncio
import logging
from fastapi import APIRouter, HTTPException

from backend.app.schemas.voice import VoiceRequest, VoiceResponse
from backend.app.services.voice_service import is_available, record_and_transcribe
from backend.app.core.socket import emit_log

logger = logging.getLogger("jarvis.api.voice")

router = APIRouter(tags=["Voice"])

@router.post("/voice", response_model=VoiceResponse, summary="Record and Transcribe Microphone Audio")
async def voice_endpoint(req: VoiceRequest):
    """Record and transcribe microphone voice input using Whisper offline model."""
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
