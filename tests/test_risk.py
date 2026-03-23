from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from agentic_quant_fund.models import AccountSnapshot, Bar, OrderIntent, OrderSide, OrderType, Position, RiskReason
from agentic_quant_fund.risk import DeterministicRiskEngine, RiskLimits


def make_bar(hours_ago: int = 0, close: str = "5300") -> Bar:
    return Bar(
        symbol="MES",
        timestamp=datetime.now(tz=UTC) - timedelta(hours=hours_ago),
        open=Decimal(close),
        high=Decimal(close),
        low=Decimal(close),
        close=Decimal(close),
        volume=1000,
    )


def make_account(daily_pnl: str = "0") -> AccountSnapshot:
    return AccountSnapshot(
        net_liquidation=Decimal("25000"),
        cash=Decimal("25000"),
        realized_pnl=Decimal("0"),
        unrealized_pnl=Decimal("0"),
        daily_pnl=Decimal(daily_pnl),
    )


def make_order(side: OrderSide = OrderSide.BUY, quantity: int = 1) -> OrderIntent:
    return OrderIntent(
        symbol="MES",
        side=side,
        quantity=quantity,
        order_type=OrderType.MARKET,
        idempotency_key="test-order",
    )


def test_risk_approves_valid_order() -> None:
    engine = DeterministicRiskEngine()
    decision = engine.evaluate(make_order(), make_bar(), None, make_account(), broker_connected=True)
    assert decision.approved is True
    assert decision.reason is RiskReason.APPROVED


def test_risk_blocks_stale_data() -> None:
    engine = DeterministicRiskEngine()
    decision = engine.evaluate(make_order(), make_bar(hours_ago=1), None, make_account(), broker_connected=True)
    assert decision.approved is False
    assert decision.reason is RiskReason.STALE_DATA


def test_risk_blocks_position_limit() -> None:
    engine = DeterministicRiskEngine()
    position = Position(symbol="MES", quantity=1, average_price=Decimal("5250"))
    decision = engine.evaluate(make_order(), make_bar(), position, make_account(), broker_connected=True)
    assert decision.approved is False
    assert decision.reason is RiskReason.POSITION_LIMIT


def test_risk_blocks_daily_loss_limit() -> None:
    engine = DeterministicRiskEngine(limits=RiskLimits(max_daily_loss=Decimal("500")))
    decision = engine.evaluate(make_order(), make_bar(), None, make_account(daily_pnl="-600"), broker_connected=True)
    assert decision.approved is False
    assert decision.reason is RiskReason.DAILY_LOSS_LIMIT
