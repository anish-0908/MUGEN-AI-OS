from fastapi import APIRouter, HTTPException
from backend.app.schemas.history import HistoryResponse
from backend.app.services.memory_service import get_history, _get_db

router = APIRouter(tags=["History"])

@router.get("/history", response_model=HistoryResponse, summary="Retrieve Task History")
async def get_history_endpoint():
    """Retrieve the last 20 logged tasks from the database."""
    return {"history": get_history(20)}

@router.delete("/history", summary="Wipe SQLite Task History")
async def delete_history_endpoint():
    """Wipe SQLite task history completely."""
    try:
        conn = _get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM actions")
        cursor.execute("DELETE FROM tasks")
        conn.commit()
        return {"status": "cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
