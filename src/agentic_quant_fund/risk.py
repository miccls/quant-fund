from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from .interfaces import RiskEngine
from .models import AccountSnapshot, Bar, OrderIntent, Position, RiskDecision, RiskReason


@dataclass(slots=True)
class RiskLimits:
    allowed_symbols: frozenset[str] = frozenset({"MES"})
    max_abs_position: int = 1
    max_gross_exposure: Decimal = Decimal("30000")
    max_daily_loss: Decimal = Decimal("750")
    stale_after: timedelta = timedelta(minutes=10)
    trading_window_start_hour_utc: int = 14
    trading_window_end_hour_utc: int = 21
    kill_switch_active: bool = False


class DeterministicRiskEngine(RiskEngine):
    def __init__(self, limits: RiskLimits | None = None) -> None:
        self.limits = limits or RiskLimits()

    def evaluate(
        self,
        proposed_order: OrderIntent,
        latest_bar: Bar,
        position: Position | None,
        account: AccountSnapshot,
        broker_connected: bool,
    ) -> RiskDecision:
        now = datetime.now(tz=UTC)
        if self.limits.kill_switch_active:
            return self._deny(RiskReason.KILL_SWITCH, "kill switch active")

        if not broker_connected:
            return self._deny(RiskReason.DISCONNECTED, "broker disconnected")

        if proposed_order.symbol not in self.limits.allowed_symbols:
            return self._deny(RiskReason.CONTRACT_NOT_ALLOWED, "contract not whitelisted")

        if now - latest_bar.timestamp.astimezone(UTC) > self.limits.stale_after:
            return self._deny(RiskReason.STALE_DATA, "latest bar is stale")

        hour = now.hour
        if not (self.limits.trading_window_start_hour_utc <= hour < self.limits.trading_window_end_hour_utc):
            return self._deny(RiskReason.OUTSIDE_WINDOW, "outside trading window")

        signed_qty = proposed_order.quantity if proposed_order.side.value == "buy" else -proposed_order.quantity
        current_qty = position.quantity if position else 0
        new_qty = current_qty + signed_qty
        if abs(new_qty) > self.limits.max_abs_position:
            return self._deny(RiskReason.POSITION_LIMIT, "position limit exceeded")

        gross_exposure = abs(Decimal(new_qty) * latest_bar.close * Decimal("5"))
        if gross_exposure > self.limits.max_gross_exposure:
            return self._deny(RiskReason.GROSS_EXPOSURE_LIMIT, "gross exposure limit exceeded")

        if account.daily_pnl <= -self.limits.max_daily_loss:
            return self._deny(RiskReason.DAILY_LOSS_LIMIT, "daily loss limit exceeded")

        return RiskDecision(
            approved=True,
            reason=RiskReason.APPROVED,
            order_intent=proposed_order,
            detail="approved",
        )

    @staticmethod
    def _deny(reason: RiskReason, detail: str) -> RiskDecision:
        return RiskDecision(
            approved=False,
            reason=reason,
            order_intent=None,
            detail=detail,
        )
