from __future__ import annotations

from dataclasses import asdict
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from services.file_service import FileService, PathTraversalError, file_service

router = APIRouter(prefix="/files", tags=["files"])


def _handle_fs_error(e: Exception) -> None:
    if isinstance(e, PathTraversalError):
        raise HTTPException(status_code=400, detail=str(e))
    if isinstance(e, FileNotFoundError):
        raise HTTPException(status_code=404, detail=str(e))
    if isinstance(e, (NotADirectoryError, IsADirectoryError)):
        raise HTTPException(status_code=400, detail=str(e))
    raise HTTPException(status_code=500, detail=str(e))


# ------------------------------------------------------------------
# List directory
# ------------------------------------------------------------------

@router.get("")
def list_directory(path: str = Query(default="")):
    try:
        entries = file_service.list_directory(path)
        return {"path": path or "/", "entries": [asdict(e) for e in entries]}
    except Exception as e:
        _handle_fs_error(e)


# ------------------------------------------------------------------
# Read file
# ------------------------------------------------------------------

@router.get("/{path:path}")
def read_file(path: str):
    try:
        content = file_service.read_file(path)
        return {"path": path, "content": content}
    except Exception as e:
        _handle_fs_error(e)


# ------------------------------------------------------------------
# Create file or folder
# ------------------------------------------------------------------

class CreateRequest(BaseModel):
    path: str
    content: Optional[str] = ""
    is_folder: bool = False


@router.post("")
def create(body: CreateRequest):
    try:
        if body.is_folder:
            entry = file_service.create_folder(body.path)
        else:
            entry = file_service.create_file(body.path, body.content or "")
        return {"created": asdict(entry)}
    except Exception as e:
        _handle_fs_error(e)


# ------------------------------------------------------------------
# Move file
# ------------------------------------------------------------------

class MoveRequest(BaseModel):
    destination: str


@router.post("/{path:path}/move")
def move_file(path: str, body: MoveRequest):
    try:
        entry = file_service.move_file(path, body.destination)
        return {"moved": asdict(entry)}
    except Exception as e:
        _handle_fs_error(e)


# ------------------------------------------------------------------
# Todos (convenience endpoint)
# ------------------------------------------------------------------

todos_router = APIRouter(prefix="/todos", tags=["todos"])


@todos_router.get("")
def get_todos():
    try:
        content = file_service.read_file("todos.md")
        return {"content": content}
    except FileNotFoundError:
        return {"content": "# Todos\n\n"}


class TodoRequest(BaseModel):
    item: str


@todos_router.post("")
def add_todo(body: TodoRequest):
    item = file_service.append_todo(body.item)
    return {"added": item}
