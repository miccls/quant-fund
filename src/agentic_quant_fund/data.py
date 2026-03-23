from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from .interfaces import MarketDataProvider
from .models import Bar, Contract, Quote


class InMemoryMarketDataProvider(MarketDataProvider):
    """Normalized placeholder provider for local development and tests."""

    def __init__(self) -> None:
        self._contract = Contract(
            symbol="MES",
            exchange="CME",
            multiplier=Decimal("5"),
            tick_size=Decimal("0.25"),
            front_month="M26",
        )

    def get_historical_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str,
    ) -> Sequence[Bar]:
        if symbol != self._contract.symbol:
            raise KeyError(f"unsupported symbol: {symbol}")
        step = timedelta(days=1 if interval == "1d" else 0)
        if step == timedelta(0):
            raise ValueError(f"unsupported interval: {interval}")

        bars: list[Bar] = []
        current = start.astimezone(UTC)
        price = Decimal("5000")
        while current <= end.astimezone(UTC):
            bars.append(
                Bar(
                    symbol=symbol,
                    timestamp=current,
                    open=price,
                    high=price + Decimal("20"),
                    low=price - Decimal("15"),
                    close=price + Decimal("5"),
                    volume=1000,
                )
            )
            current += step
            price += Decimal("3")
        return bars

    def get_latest_quote(self, symbol: str) -> Quote:
        if symbol != self._contract.symbol:
            raise KeyError(f"unsupported symbol: {symbol}")
        return Quote(
            symbol=symbol,
            timestamp=datetime.now(tz=UTC),
            bid=Decimal("5299.75"),
            ask=Decimal("5300.00"),
            last=Decimal("5299.75"),
        )

    def get_contract_metadata(self, symbol: str) -> Contract:
        if symbol != self._contract.symbol:
            raise KeyError(f"unsupported symbol: {symbol}")
        return self._contract

    def get_trading_windows(self, symbol: str) -> Sequence[tuple[int, int]]:
        if symbol != self._contract.symbol:
            raise KeyError(f"unsupported symbol: {symbol}")
        return [(14, 21)]

    def resolve_roll_symbol(self, root_symbol: str, as_of: datetime) -> str:
        if root_symbol != "MES":
            raise KeyError(f"unsupported root symbol: {root_symbol}")
        quarter = ((as_of.month - 1) // 3) + 1
        month_code = {1: "H", 2: "M", 3: "U", 4: "Z"}[quarter]
        return f"{root_symbol}{month_code}{str(as_of.year)[-2:]}"
