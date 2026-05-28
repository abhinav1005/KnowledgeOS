from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from services.agent import stream_response

router = APIRouter(tags=["chat"])


class Turn(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[Turn] = []


@router.post("/chat")
async def chat(body: ChatRequest):
    """Run the LangGraph agent and stream back events as newline-delimited JSON."""
    history = [{"role": t.role, "content": t.content} for t in body.history]
    return StreamingResponse(
        stream_response(body.message, history),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
