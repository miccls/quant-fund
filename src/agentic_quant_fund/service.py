from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from .broker import IBKRPaperBrokerAdapter, SimulatedPaperBrokerAdapter
from .config import AppConfig
from .data import InMemoryMarketDataProvider
from .interfaces import BrokerAdapter
from .journal import EventJournal
from .models import (
    AccountSnapshot,
    EventType,
    OrderIntent,
    OrderSide,
    OrderType,
    PlatformState,
    Position,
)
from .ops import ReportingOpsAgent
from .risk import DeterministicRiskEngine, RiskLimits
from .strategy import MomentumStrategyRunner


@dataclass(slots=True)
class Platform:
    data_provider: InMemoryMarketDataProvider
    broker: BrokerAdapter
    strategy: MomentumStrategyRunner
    risk: DeterministicRiskEngine
    ops: ReportingOpsAgent
    journal: EventJournal
    state: PlatformState

    def paper_trade_cycle(self, symbol: str = "MES") -> str:
        bars = self.data_provider.get_historical_bars(
            symbol=symbol,
            start=datetime.now(tz=UTC) - timedelta(days=10),
            end=datetime.now(tz=UTC),
            interval="1d",
        )
        latest_bar = bars[-1]
        self.state.latest_bars[symbol] = latest_bar
        self.state.last_data_at = latest_bar.timestamp
        self.journal.append(EventType.MARKET_SNAPSHOT, {"bar": latest_bar})

        current_position = self.state.positions.get(symbol)
        signal = self.strategy.generate_signal(symbol=symbol, bars=bars, current_position=current_position)
        self.journal.append(EventType.SIGNAL, {"signal": signal})

        delta = signal.target_position - (current_position.quantity if current_position else 0)
        if delta == 0:
            return "no trade required"

        order = OrderIntent(
            symbol=symbol,
            side=OrderSide.BUY if delta > 0 else OrderSide.SELL,
            quantity=abs(delta),
            order_type=OrderType.MARKET,
            idempotency_key=f"{symbol}-{signal.timestamp.isoformat()}",
        )
        self.journal.append(EventType.ORDER_INTENT, {"order": order})

        risk_decision = self.risk.evaluate(
            proposed_order=order,
            latest_bar=latest_bar,
            position=current_position,
            account=self.state.account,
            broker_connected=self.broker.is_connected(),
        )
        self.journal.append(EventType.RISK_DECISION, {"risk_decision": risk_decision})
        if not risk_decision.approved:
            return f"blocked by risk: {risk_decision.reason.value}"

        broker_order = self.broker.submit_order(order)
        self.journal.append(EventType.BROKER_ACK, {"broker_order": broker_order})

        self.state.positions[symbol] = Position(symbol=symbol, quantity=signal.target_position, average_price=latest_bar.close)
        return f"paper order submitted: {broker_order.broker_order_id}"


def build_platform(config: AppConfig) -> Platform:
    root = config.base_dir
    journal = EventJournal(root / "var" / "event_journal.jsonl")
    account = AccountSnapshot(
        net_liquidation=Decimal("25000"),
        cash=Decimal("25000"),
        realized_pnl=Decimal("0"),
        unrealized_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
    )
    state = PlatformState(latest_bars={}, positions={}, account=account, trading_enabled=False)
    broker: BrokerAdapter
    if config.broker_mode == "ibkr":
        broker = IBKRPaperBrokerAdapter(config.ibkr)
    else:
        broker = SimulatedPaperBrokerAdapter()
    return Platform(
        data_provider=InMemoryMarketDataProvider(),
        broker=broker,
        strategy=MomentumStrategyRunner(),
        risk=DeterministicRiskEngine(limits=RiskLimits()),
        ops=ReportingOpsAgent(journal),
        journal=journal,
        state=state,
    )


def build_default_platform(base_dir: Path | None = None) -> Platform:
    return build_platform(AppConfig.from_env(base_dir=base_dir))
