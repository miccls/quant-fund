from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from .interfaces import StrategyRunner
from .models import Bar, Position, SignalDecision


class MomentumStrategyRunner(StrategyRunner):
    """Simple deterministic v1 momentum baseline for MES."""

    def __init__(self, lookback: int = 5, target_size: int = 1) -> None:
        if lookback < 2:
            raise ValueError("lookback must be at least 2")
        self.lookback = lookback
        self.target_size = target_size

    def generate_signal(
        self,
        symbol: str,
        bars: Sequence[Bar],
        current_position: Position | None,
    ) -> SignalDecision:
        if len(bars) < self.lookback:
            return SignalDecision(
                symbol=symbol,
                target_position=current_position.quantity if current_position else 0,
                signal_strength=Decimal("0"),
                rationale="insufficient_history",
            )

        recent = bars[-self.lookback :]
        start = recent[0].close
        end = recent[-1].close
        momentum = (end - start) / start
        target = 0
        rationale = "flat"
        if momentum > Decimal("0.0025"):
            target = self.target_size
            rationale = "uptrend"
        elif momentum < Decimal("-0.0025"):
            target = -self.target_size
            rationale = "downtrend"

        return SignalDecision(
            symbol=symbol,
            target_position=target,
            signal_strength=momentum.quantize(Decimal("0.0001")),
            rationale=rationale,
        )
