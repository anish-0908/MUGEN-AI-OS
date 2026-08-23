import asyncio
import logging
from typing import Callable, Any, Optional
from backend.app.core.config import settings

logger = logging.getLogger("jarvis.approval")

# Global state
_approval_callback: Optional[Callable[[str, str, Any], None]] = None
_approval_response: asyncio.Event = asyncio.Event()
_approved: bool = False

def classify_risk(action: str) -> str:
    """Classify risk of an action based on HIGH_RISK_PATTERNS."""
    action_lower = action.lower()
    for pattern in settings.HIGH_RISK_PATTERNS:
        if pattern in action_lower:
            return "high"
    return "low"

def requires_approval(action: str) -> bool:
    """Return True if the action is high risk."""
    return classify_risk(action) == "high"

def set_approval_callback(cb: Callable[[str, str, Any], None]):
    """Set the callback used to emit approval request to the frontend."""
    global _approval_callback
    _approval_callback = cb

async def request_approval(action: str, context: Any = None) -> bool:
    """
    Request approval for an action.
    Blocks if high risk until resolve_approval is called or times out.
    """
    global _approved, _approval_callback, _approval_response
    risk = classify_risk(action)
    if risk == "low":
        return True

    if _approval_callback is None:
        logger.warning("No approval callback registered. Defaulting to reject.")
        return False

    _approved = False
    _approval_response.clear()

    # Call the callback (which usually emits to Socket.io)
    try:
        await _approval_callback(action, risk, context)
    except Exception as e:
        logger.error(f"Failed to trigger approval callback: {e}")
        return False

    logger.info(f"Awaiting user approval for action: {action} (Timeout: 60s)")
    try:
        await asyncio.wait_for(_approval_response.wait(), timeout=60.0)
        logger.info(f"Approval resolved. User decision: {_approved}")
        return _approved
    except asyncio.TimeoutError:
        logger.warning(f"Approval timed out after 60s for action: {action}")
        return False

def resolve_approval(approved: bool):
    """Set user choice and signal the blocked request_approval coroutine."""
    global _approved, _approval_response
    _approved = approved
    _approval_response.set()
