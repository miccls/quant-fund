from __future__ import annotations

from collections.abc import Sequence

from .interfaces import OpsAgent
from .journal import EventJournal
from .models import EventType, Position


class ReportingOpsAgent(OpsAgent):
    def __init__(self, journal: EventJournal) -> None:
        self.journal = journal

    def reconcile(self, internal_positions: Sequence[Position], broker_positions: Sequence[Position]) -> str:
        internal = {position.symbol: position.quantity for position in internal_positions}
        broker = {position.symbol: position.quantity for position in broker_positions}
        if internal == broker:
            detail = "positions match"
        else:
            detail = f"position drift detected: internal={internal} broker={broker}"
        self.journal.append(EventType.RECONCILIATION, {"detail": detail})
        return detail

    def daily_report(self) -> str:
        events = self.journal.read_all()
        summary = f"events={len(events)}"
        self.journal.append(EventType.REPORT, {"summary": summary})
        return summary
