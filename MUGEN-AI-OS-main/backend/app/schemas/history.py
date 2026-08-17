from pydantic import BaseModel
from typing import List, Optional

class HistoryItem(BaseModel):
    id: int
    timestamp: str
    user_command: str
    task_plan: Optional[str] = None
    duration: Optional[float] = None
    success: int

class HistoryResponse(BaseModel):
    history: List[HistoryItem]
