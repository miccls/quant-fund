from __future__ import annotations

import importlib

import pytest

from agentic_quant_fund.broker import BrokerDependencyError, IBKRPaperBrokerAdapter, SimulatedPaperBrokerAdapter
from agentic_quant_fund.config import IBKRConfig


def test_simulated_broker_is_always_connected() -> None:
    broker = SimulatedPaperBrokerAdapter()
    broker.connect()
    assert broker.is_connected() is True


def test_ibkr_adapter_raises_when_dependency_missing(monkeypatch) -> None:
    real_import_module = importlib.import_module

    def fake_import_module(name: str):
        if name == "ib_insync":
            raise ModuleNotFoundError(name)
        return real_import_module(name)

    monkeypatch.setattr(importlib, "import_module", fake_import_module)
    with pytest.raises(BrokerDependencyError):
        IBKRPaperBrokerAdapter(IBKRConfig())
