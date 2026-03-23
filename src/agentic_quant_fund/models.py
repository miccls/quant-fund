from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any


def utc_now() -> datetime:
    return datetime.now(tz=UTC)


class EventType(StrEnum):
    MARKET_SNAPSHOT = "market_snapshot"
    SIGNAL = "signal"
    RISK_DECISION = "risk_decision"
    ORDER_INTENT = "order_intent"
    BROKER_ACK = "broker_ack"
    FILL = "fill"
    RECONCILIATION = "reconciliation"
    INCIDENT = "incident"
    REPORT = "report"


class OrderSide(StrEnum):
    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    MARKET = "market"
    LIMIT = "limit"


class RiskReason(StrEnum):
    APPROVED = "approved"
    STALE_DATA = "stale_data"
    OUTSIDE_WINDOW = "outside_window"
    CONTRACT_NOT_ALLOWED = "contract_not_allowed"
    POSITION_LIMIT = "position_limit"
    GROSS_EXPOSURE_LIMIT = "gross_exposure_limit"
    DAILY_LOSS_LIMIT = "daily_loss_limit"
    KILL_SWITCH = "kill_switch"
    DISCONNECTED = "disconnected"


@dataclass(slots=True)
class Contract:
    symbol: str
    exchange: str
    multiplier: Decimal
    tick_size: Decimal
    currency: str = "USD"
    front_month: str = ""


@dataclass(slots=True)
class Bar:
    symbol: str
    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


@dataclass(slots=True)
class Quote:
    symbol: str
    timestamp: datetime
    bid: Decimal
    ask: Decimal
    last: Decimal


@dataclass(slots=True)
class Position:
    symbol: str
    quantity: int
    average_price: Decimal


@dataclass(slots=True)
class AccountSnapshot:
    net_liquidation: Decimal
    cash: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    daily_pnl: Decimal
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class SignalDecision:
    symbol: str
    target_position: int
    signal_strength: Decimal
    rationale: str
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class OrderIntent:
    symbol: str
    side: OrderSide
    quantity: int
    order_type: OrderType
    idempotency_key: str
    limit_price: Decimal | None = None
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class RiskDecision:
    approved: bool
    reason: RiskReason
    order_intent: OrderIntent | None
    detail: str
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class BrokerOrder:
    broker_order_id: str
    status: str
    order_intent: OrderIntent
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class Fill:
    broker_order_id: str
    symbol: str
    quantity: int
    price: Decimal
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class PlatformState:
    latest_bars: dict[str, Bar]
    positions: dict[str, Position]
    account: AccountSnapshot
    trading_enabled: bool = False
    broker_connected: bool = True
    last_data_at: datetime | None = None
    kill_switch_active: bool = False


@dataclass(slots=True)
class JournalEvent:
    event_type: EventType
    payload: dict[str, Any]
    timestamp: datetime = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        payload = {}
        for key, value in self.payload.items():
            if hasattr(value, "__dataclass_fields__"):
                payload[key] = asdict(value)
            elif isinstance(value, datetime):
                payload[key] = value.isoformat()
            else:
                payload[key] = value
        return {
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "payload": payload,
        }
