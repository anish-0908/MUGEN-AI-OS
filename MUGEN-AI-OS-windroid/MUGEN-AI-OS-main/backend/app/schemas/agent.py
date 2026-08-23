from pydantic import BaseModel
from typing import List

class CommandRequest(BaseModel):
    command: str

class CommandResponse(BaseModel):
    task_id: str

class StatusResponse(BaseModel):
    active: bool
    current_tasks: List[str]
    completed: int
