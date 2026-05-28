from __future__ import annotations

import asyncio
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from config import get_settings
from services.indexer import SUPPORTED_EXTENSIONS, indexer_service
from services.sse import sse_service

DEBOUNCE_SECONDS = 1.0


class _KnowledgeBaseHandler(FileSystemEventHandler):
    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        super().__init__()
        self._loop = loop
        # Debounce: path → scheduled-at timestamp
        self._pending: dict[str, float] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # watchdog callbacks (run in the Observer thread)
    # ------------------------------------------------------------------

    def on_created(self, event):
        if not event.is_directory:
            self._schedule(event.src_path, "created")

    def on_modified(self, event):
        if not event.is_directory:
            self._schedule(event.src_path, "modified")

    def on_deleted(self, event):
        if not event.is_directory:
            self._handle_deleted(event.src_path)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _schedule(self, path: str, reason: str) -> None:
        p = Path(path)
        if p.suffix not in SUPPORTED_EXTENSIONS:
            return
        if any(part.startswith(".") for part in p.parts):
            return
        with self._lock:
            self._pending[path] = time.monotonic()
        threading.Timer(DEBOUNCE_SECONDS, self._fire, args=(path,)).start()

    def _fire(self, path: str) -> None:
        with self._lock:
            scheduled_at = self._pending.get(path)
            if scheduled_at is None:
                return
            # If a newer event was scheduled after this timer started, skip
            if time.monotonic() - scheduled_at < DEBOUNCE_SECONDS - 0.05:
                return
            del self._pending[path]

        p = Path(path)
        filename = p.name

        self._broadcast({"type": "detected", "filename": filename, "path": path})
        self._broadcast({"type": "indexing", "filename": filename})

        try:
            n_chunks = indexer_service.index_file(path)
            self._broadcast({"type": "indexed", "filename": filename, "chunks": n_chunks})
        except Exception as exc:
            self._broadcast({"type": "error", "filename": filename, "detail": str(exc)})

    def _handle_deleted(self, path: str) -> None:
        p = Path(path)
        if p.suffix not in SUPPORTED_EXTENSIONS:
            return
        indexer_service.remove_file(path)
        self._broadcast({"type": "deleted", "filename": p.name})

    def _broadcast(self, event: dict) -> None:
        """Thread-safe broadcast to the SSE service running on the asyncio event loop."""
        try:
            self._loop.call_soon_threadsafe(sse_service.broadcast, event)
        except RuntimeError:
            pass  # loop may be closed during shutdown


class WatcherService:
    def __init__(self) -> None:
        self._observer: Observer | None = None

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        root = str(get_settings().knowledge_base_root)
        handler = _KnowledgeBaseHandler(loop)
        self._observer = Observer()
        self._observer.schedule(handler, root, recursive=True)
        self._observer.start()

    def stop(self) -> None:
        if self._observer:
            self._observer.stop()
            self._observer.join()


watcher_service = WatcherService()
