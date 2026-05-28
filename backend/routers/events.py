from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from services.sse import sse_service

router = APIRouter(tags=["events"])


@router.get("/events")
async def sse_stream():
    """Server-Sent Events stream for real-time file-drop notifications."""
    return StreamingResponse(
        sse_service.connect(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable nginx buffering
        },
    )
