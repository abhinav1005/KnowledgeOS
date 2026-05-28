from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from config import get_settings


class HistoryService:
    def __init__(self) -> None:
        root = get_settings().knowledge_base_root
        self.history_dir = root / ".history"
        self.history_dir.mkdir(exist_ok=True)
        self.log_path = self.history_dir / "sessions.jsonl"

    def append(self, role: str, content: str, entry_type: str = "qa") -> None:
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "role": role,
            "content": content,
            "type": entry_type,
        }
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

    def get_recent(self, n: int = 20) -> list[dict]:
        if not self.log_path.exists():
            return []
        lines = self.log_path.read_text(encoding="utf-8").strip().split("\n")
        lines = [l for l in lines if l.strip()]
        records = []
        for line in lines[-n:]:
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        return list(reversed(records))


history_service = HistoryService()
