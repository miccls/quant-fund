from __future__ import annotations

import importlib
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .config import IBKRConfig
from .interfaces import BrokerAdapter
from .models import AccountSnapshot, BrokerOrder, Fill, OrderIntent, OrderSide, OrderType, Position


class BrokerDependencyError(RuntimeError):
    """Raised when the selected broker adapter requires an unavailable dependency."""


class BrokerConnectionError(RuntimeError):
    """Raised when the broker adapter is not connected or the connection fails."""


class SimulatedPaperBrokerAdapter(BrokerAdapter):
    """In-memory paper broker used until a real IBKR paper connection is configured."""

    def __init__(self) -> None:
        self._positions: dict[str, Position] = {}
        self._open_orders: dict[str, BrokerOrder] = {}
        self._fills: list[Fill] = []
        self._next_id = 1
        self._balances = AccountSnapshot(
            net_liquidation=Decimal("25000"),
            cash=Decimal("25000"),
            realized_pnl=Decimal("0"),
            unrealized_pnl=Decimal("0"),
            daily_pnl=Decimal("0"),
        )

    def connect(self) -> None:
        return None

    def disconnect(self) -> None:
        return None

    def is_connected(self) -> bool:
        return True

    def submit_order(self, order_intent: OrderIntent) -> BrokerOrder:
        broker_order = BrokerOrder(
            broker_order_id=f"paper-{self._next_id}",
            status="submitted",
            order_intent=order_intent,
        )
        self._next_id += 1
        self._open_orders[broker_order.broker_order_id] = broker_order
        return broker_order

    def cancel_order(self, broker_order_id: str) -> None:
        self._open_orders.pop(broker_order_id, None)

    def replace_order(self, broker_order_id: str, order_intent: OrderIntent) -> BrokerOrder:
        self.cancel_order(broker_order_id)
        return self.submit_order(order_intent)

    def get_positions(self) -> list[Position]:
        return list(self._positions.values())

    def get_balances(self) -> AccountSnapshot:
        return self._balances

    def get_open_orders(self) -> list[BrokerOrder]:
        return list(self._open_orders.values())

    def get_fills(self) -> list[Fill]:
        return list(self._fills)


@dataclass(slots=True)
class _IBObjects:
    IB: Any
    Future: Any
    MarketOrder: Any
    LimitOrder: Any


class IBKRPaperBrokerAdapter(BrokerAdapter):
    """Optional real IBKR paper adapter built around ib_insync when available."""

    def __init__(self, config: IBKRConfig) -> None:
        self.config = config
        self._objects = self._load_ib_objects()
        self._ib: Any | None = None

    @staticmethod
    def _load_ib_objects() -> _IBObjects:
        try:
            module = importlib.import_module("ib_insync")
        except ModuleNotFoundError as exc:
            raise BrokerDependencyError(
                "ib_insync is not installed. Install it and run IBKR TWS or Gateway in paper mode."
            ) from exc
        return _IBObjects(
            IB=module.IB,
            Future=module.Future,
            MarketOrder=module.MarketOrder,
            LimitOrder=module.LimitOrder,
        )

    def connect(self) -> None:
        if self._ib is not None and self._ib.isConnected():
            return
        self._ib = self._objects.IB()
        try:
            connected = self._ib.connect(
                self.config.host,
                self.config.port,
                clientId=self.config.client_id,
                timeout=self.config.timeout,
                readonly=self.config.readonly,
            )
        except Exception as exc:
            raise BrokerConnectionError(str(exc)) from exc
        if not connected:
            raise BrokerConnectionError("failed to connect to IBKR TWS or Gateway")

    def disconnect(self) -> None:
        if self._ib is not None and self._ib.isConnected():
            self._ib.disconnect()

    def is_connected(self) -> bool:
        return self._ib is not None and bool(self._ib.isConnected())

    def submit_order(self, order_intent: OrderIntent) -> BrokerOrder:
        ib = self._require_connection()
        contract = self._to_contract(order_intent.symbol)
        order = self._to_order(order_intent)
        trade = ib.placeOrder(contract, order)
        broker_order_id = str(getattr(order, "orderId", "pending"))
        status = getattr(getattr(trade, "orderStatus", None), "status", "submitted")
        return BrokerOrder(broker_order_id=broker_order_id, status=status, order_intent=order_intent)

    def cancel_order(self, broker_order_id: str) -> None:
        ib = self._require_connection()
        for trade in ib.openTrades():
            order = getattr(trade, "order", None)
            if order is not None and str(getattr(order, "orderId", "")) == broker_order_id:
                ib.cancelOrder(order)
                return

    def replace_order(self, broker_order_id: str, order_intent: OrderIntent) -> BrokerOrder:
        self.cancel_order(broker_order_id)
        return self.submit_order(order_intent)

    def get_positions(self) -> list[Position]:
        ib = self._require_connection()
        results: list[Position] = []
        for item in ib.positions():
            account = getattr(item, "account", None)
            if self.config.account and account != self.config.account:
                continue
            contract = getattr(item, "contract", None)
            avg_cost = Decimal(str(getattr(item, "avgCost", 0)))
            position_size = int(getattr(item, "position", 0))
            results.append(
                Position(
                    symbol=str(getattr(contract, "localSymbol", getattr(contract, "symbol", "UNKNOWN"))),
                    quantity=position_size,
                    average_price=avg_cost,
                )
            )
        return results

    def get_balances(self) -> AccountSnapshot:
        ib = self._require_connection()
        values: dict[str, Decimal] = {}
        for item in ib.accountValues():
            if self.config.account and getattr(item, "account", None) != self.config.account:
                continue
            tag = str(getattr(item, "tag", ""))
            values[tag] = Decimal(str(getattr(item, "value", "0")))
        return AccountSnapshot(
            net_liquidation=values.get("NetLiquidation", Decimal("0")),
            cash=values.get("TotalCashValue", Decimal("0")),
            realized_pnl=values.get("RealizedPnL", Decimal("0")),
            unrealized_pnl=values.get("UnrealizedPnL", Decimal("0")),
            daily_pnl=values.get("DailyPnL", Decimal("0")),
        )

    def get_open_orders(self) -> list[BrokerOrder]:
        ib = self._require_connection()
        orders: list[BrokerOrder] = []
        for trade in ib.openTrades():
            contract = getattr(trade, "contract", None)
            order = getattr(trade, "order", None)
            side_value = str(getattr(order, "action", "BUY")).lower()
            side = OrderSide.BUY if side_value == "buy" else OrderSide.SELL
            order_type_value = str(getattr(order, "orderType", "MKT")).upper()
            order_type = OrderType.LIMIT if order_type_value == "LMT" else OrderType.MARKET
            order_id = str(getattr(order, "orderId", "pending"))
            intent = OrderIntent(
                symbol=str(getattr(contract, "localSymbol", getattr(contract, "symbol", "UNKNOWN"))),
                side=side,
                quantity=int(getattr(order, "totalQuantity", 0)),
                order_type=order_type,
                idempotency_key=f"ibkr-open-{order_id}",
                limit_price=Decimal(str(getattr(order, "lmtPrice", 0))) if order_type is OrderType.LIMIT else None,
            )
            status = getattr(getattr(trade, "orderStatus", None), "status", "submitted")
            orders.append(BrokerOrder(broker_order_id=order_id, status=status, order_intent=intent))
        return orders

    def get_fills(self) -> list[Fill]:
        ib = self._require_connection()
        fills: list[Fill] = []
        for item in ib.fills():
            contract = getattr(item.contract, "localSymbol", getattr(item.contract, "symbol", "UNKNOWN"))
            execution = item.execution
            fills.append(
                Fill(
                    broker_order_id=str(getattr(execution, "orderId", "unknown")),
                    symbol=str(contract),
                    quantity=int(getattr(execution, "shares", 0)),
                    price=Decimal(str(getattr(execution, "price", 0))),
                )
            )
        return fills

    def _require_connection(self) -> Any:
        if not self.is_connected():
            raise BrokerConnectionError("IBKR adapter is not connected")
        return self._ib

    def _to_contract(self, symbol: str) -> Any:
        root_symbol = "".join(ch for ch in symbol if ch.isalpha()) or symbol
        return self._objects.Future(symbol=root_symbol, exchange="CME", currency="USD")

    def _to_order(self, order_intent: OrderIntent) -> Any:
        action = order_intent.side.value.upper()
        if order_intent.order_type is OrderType.LIMIT:
            if order_intent.limit_price is None:
                raise ValueError("limit orders require a limit_price")
            return self._objects.LimitOrder(action, order_intent.quantity, float(order_intent.limit_price))
        return self._objects.MarketOrder(action, order_intent.quantity)
