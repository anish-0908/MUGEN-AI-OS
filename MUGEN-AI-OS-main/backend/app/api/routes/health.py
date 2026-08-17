from fastapi import APIRouter

router = APIRouter(tags=["Health"])

@router.get("/health", summary="Perform Health Check")
async def health_check():
    """Health check for service monitoring."""
    return {"status": "ok", "service": "JARVIS Backend", "version": "1.0.0"}
