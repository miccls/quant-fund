from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import EventType, JournalEvent


class EventJournal:
    """Append-only JSONL event journal."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, event_type: EventType, payload: dict[str, Any]) -> JournalEvent:
        event = JournalEvent(event_type=event_type, payload=payload)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.to_dict(), default=str))
            handle.write("\n")
        return event

    def read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        with self.path.open("r", encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]
