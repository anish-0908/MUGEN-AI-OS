import logging
import sounddevice as sd
import numpy as np
import whisper
from backend.app.core.config import settings

logger = logging.getLogger("jarvis.voice")

# Load model once at module import
logger.info(f"Loading Whisper model '{settings.WHISPER_MODEL_SIZE}'...")
try:
    model = whisper.load_model(settings.WHISPER_MODEL_SIZE)
    logger.info("Whisper model loaded successfully.")
except Exception as e:
    logger.error(f"Failed to load Whisper model: {e}")
    model = None

def record_and_transcribe(duration: float = 5, sample_rate: int = 16000) -> str:
    """Record audio and transcribe it offline using Whisper."""
    if model is None:
        logger.error("Whisper model not loaded, cannot transcribe.")
        return "Error: Whisper model not loaded"
    try:
        logger.info(f"Recording voice for {duration} seconds...")
        audio = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype='float32'
        )
        sd.wait()
        logger.info("Recording finished. Transcribing...")
        # Transcribe expects a flattened float32 numpy array
        result = model.transcribe(audio.flatten(), fp16=False)
        text = result.get("text", "").strip()
        logger.info(f"Transcription result: {text}")
        return text
    except Exception as e:
        logger.error(f"Voice recording/transcription failed: {e}")
        return f"Error transcribing: {e}"

def is_available() -> bool:
    """Check if microphone input is available."""
    try:
        devices = sd.query_devices()
        input_devices = [d for d in devices if d.get('max_input_channels', 0) > 0]
        return len(input_devices) > 0
    except Exception:
        return False
