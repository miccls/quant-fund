from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from agentic_quant_fund.models import Bar
from agentic_quant_fund.strategy import MomentumStrategyRunner


def make_bars(prices: list[str]) -> list[Bar]:
    start = datetime.now(tz=UTC) - timedelta(days=len(prices))
    bars = []
    for index, price in enumerate(prices):
        close = Decimal(price)
        bars.append(
            Bar(
                symbol="MES",
                timestamp=start + timedelta(days=index),
                open=close,
                high=close,
                low=close,
                close=close,
                volume=1000,
            )
        )
    return bars


def test_momentum_strategy_goes_long_on_uptrend() -> None:
    runner = MomentumStrategyRunner(lookback=5, target_size=1)
    signal = runner.generate_signal("MES", make_bars(["5000", "5010", "5025", "5035", "5050"]), None)
    assert signal.target_position == 1
    assert signal.rationale == "uptrend"


def test_momentum_strategy_goes_flat_without_history() -> None:
    runner = MomentumStrategyRunner(lookback=5, target_size=1)
    signal = runner.generate_signal("MES", make_bars(["5000", "5010", "5025"]), None)
    assert signal.target_position == 0
    assert signal.rationale == "insufficient_history"
