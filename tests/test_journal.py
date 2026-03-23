from __future__ import annotations

from pathlib import Path

from agentic_quant_fund.journal import EventJournal
from agentic_quant_fund.models import EventType


def test_event_journal_appends_and_reads(tmp_path: Path) -> None:
    journal = EventJournal(tmp_path / "events.jsonl")
    journal.append(EventType.INCIDENT, {"detail": "test incident"})
    journal.append(EventType.REPORT, {"summary": "ok"})

    events = journal.read_all()
    assert len(events) == 2
    assert events[0]["event_type"] == "incident"
    assert events[1]["event_type"] == "report"
