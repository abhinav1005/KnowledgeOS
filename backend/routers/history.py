from fastapi import APIRouter, Query

from services.history import history_service

router = APIRouter(tags=["history"])


@router.get("/history")
def get_history(n: int = Query(default=20, ge=1, le=100)):
    """Return the last N conversation turns from persistent session history."""
    return {"entries": history_service.get_recent(n)}
