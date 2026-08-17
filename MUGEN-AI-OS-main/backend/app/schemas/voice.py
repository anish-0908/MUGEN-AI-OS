from pydantic import BaseModel

class VoiceRequest(BaseModel):
    duration: float = 5.0

class VoiceResponse(BaseModel):
    text: str
