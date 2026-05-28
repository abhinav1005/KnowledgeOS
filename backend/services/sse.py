from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator


class SSEService:
    """Manages Server-Sent Events connections and broadcasts file-watch events to all clients."""

    def __init__(self) -> None:
        self._queues: list[asyncio.Queue] = []

    async def connect(self) -> AsyncGenerator[str, None]:
        """Yield SSE-formatted strings for a single client connection."""
        queue: asyncio.Queue = asyncio.Queue()
        self._queues.append(queue)
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    if event is None:
                        break
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    # Heartbeat keeps the connection alive through proxies / load balancers
                    yield ": ping\n\n"
        finally:
            self._queues.remove(queue)

    def broadcast(self, event: dict) -> None:
        """Push an event to all connected clients (thread-safe)."""
        for q in list(self._queues):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass


sse_service = SSEService()
