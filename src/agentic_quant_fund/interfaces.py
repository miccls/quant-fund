from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from .models import (
    AccountSnapshot,
    Bar,
    BrokerOrder,
    Contract,
    Fill,
    OrderIntent,
    Position,
    Quote,
    RiskDecision,
    SignalDecision,
)


class MarketDataProvider(Protocol):
    def get_historical_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str,
    ) -> Sequence[Bar]:
        ...

    def get_latest_quote(self, symbol: str) -> Quote:
        ...

    def get_contract_metadata(self, symbol: str) -> Contract:
        ...

    def get_trading_windows(self, symbol: str) -> Sequence[tuple[int, int]]:
        ...

    def resolve_roll_symbol(self, root_symbol: str, as_of: datetime) -> str:
        ...


class BrokerAdapter(Protocol):
    def connect(self) -> None:
        ...

    def disconnect(self) -> None:
        ...

    def is_connected(self) -> bool:
        ...

    def submit_order(self, order_intent: OrderIntent) -> BrokerOrder:
        ...

    def cancel_order(self, broker_order_id: str) -> None:
        ...

    def replace_order(self, broker_order_id: str, order_intent: OrderIntent) -> BrokerOrder:
        ...

    def get_positions(self) -> Sequence[Position]:
        ...

    def get_balances(self) -> AccountSnapshot:
        ...

    def get_open_orders(self) -> Sequence[BrokerOrder]:
        ...

    def get_fills(self) -> Sequence[Fill]:
        ...


class StrategyRunner(Protocol):
    def generate_signal(
        self,
        symbol: str,
        bars: Sequence[Bar],
        current_position: Position | None,
    ) -> SignalDecision:
        ...


class RiskEngine(Protocol):
    def evaluate(
        self,
        proposed_order: OrderIntent,
        latest_bar: Bar,
        position: Position | None,
        account: AccountSnapshot,
        broker_connected: bool,
    ) -> RiskDecision:
        ...


class OpsAgent(Protocol):
    def reconcile(self, internal_positions: Sequence[Position], broker_positions: Sequence[Position]) -> str:
        ...

    def daily_report(self) -> str:
        ...
