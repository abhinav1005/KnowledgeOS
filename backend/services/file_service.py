from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config import get_settings


@dataclass
class FileEntry:
    name: str
    relative_path: str
    is_dir: bool
    size: int
    modified_at: datetime
    child_count: int | None  # set for directories


class PathTraversalError(ValueError):
    pass


class FileService:
    def __init__(self) -> None:
        self.root: Path = get_settings().knowledge_base_root

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve(self, path: str) -> Path:
        """Resolve path relative to root and guard against traversal."""
        clean = path.lstrip("/")
        resolved = (self.root / clean).resolve()
        if self.root not in resolved.parents and resolved != self.root:
            raise PathTraversalError(f"Path outside knowledge base: {path}")
        return resolved

    def _entry(self, abs_path: Path) -> FileEntry:
        stat = abs_path.stat()
        relative = str(abs_path.relative_to(self.root))
        child_count = None
        if abs_path.is_dir():
            child_count = sum(1 for _ in abs_path.iterdir())
        return FileEntry(
            name=abs_path.name,
            relative_path=relative,
            is_dir=abs_path.is_dir(),
            size=stat.st_size,
            modified_at=datetime.fromtimestamp(stat.st_mtime),
            child_count=child_count,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def list_directory(self, path: str = "") -> list[FileEntry]:
        target = self._resolve(path)
        if not target.exists():
            raise FileNotFoundError(f"Directory not found: {path}")
        if not target.is_dir():
            raise NotADirectoryError(f"Not a directory: {path}")
        entries = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        return [self._entry(e) for e in entries]

    def read_file(self, path: str) -> str:
        target = self._resolve(path)
        if not target.exists():
            raise FileNotFoundError(f"File not found: {path}")
        if target.is_dir():
            raise IsADirectoryError(f"Path is a directory: {path}")
        return target.read_text(encoding="utf-8")

    def create_file(self, path: str, content: str = "") -> FileEntry:
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return self._entry(target)

    def create_folder(self, path: str) -> FileEntry:
        target = self._resolve(path)
        target.mkdir(parents=True, exist_ok=True)
        return self._entry(target)

    def move_file(self, src: str, dst: str) -> FileEntry:
        src_path = self._resolve(src)
        dst_path = self._resolve(dst)
        if not src_path.exists():
            raise FileNotFoundError(f"Source not found: {src}")
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_path), str(dst_path))
        return self._entry(dst_path)

    def append_todo(self, item: str) -> str:
        todos_path = self.root / "todos.md"
        if not todos_path.exists():
            todos_path.write_text("# Todos\n\n", encoding="utf-8")
        with todos_path.open("a", encoding="utf-8") as f:
            f.write(f"- [ ] {item}\n")
        return item

    def exists(self, path: str) -> bool:
        try:
            return self._resolve(path).exists()
        except PathTraversalError:
            return False


# Module-level singleton — imported by routers and tools
file_service = FileService()
