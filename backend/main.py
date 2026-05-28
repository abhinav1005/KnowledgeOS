import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers.chat import router as chat_router
from routers.events import router as events_router
from routers.files import router as files_router, todos_router
from routers.history import router as history_router
from routers.search import router as search_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    from services.watcher import watcher_service
    loop = asyncio.get_event_loop()
    watcher_service.start(loop)
    yield
    watcher_service.stop()


app = FastAPI(title="KnowledgeOS", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": str(exc), "type": type(exc).__name__},
    )


app.include_router(files_router)
app.include_router(todos_router)
app.include_router(search_router)
app.include_router(events_router)
app.include_router(chat_router)
app.include_router(history_router)


@app.get("/health")
def health():
    from services.indexer import indexer_service
    return {"status": "ok", "indexed_chunks": indexer_service.collection_count()}
