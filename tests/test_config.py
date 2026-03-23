from __future__ import annotations

from pathlib import Path

from agentic_quant_fund.config import AppConfig


def test_app_config_from_env(monkeypatch) -> None:
    monkeypatch.setenv("AQF_BROKER_MODE", "ibkr")
    monkeypatch.setenv("AQF_IBKR_HOST", "10.0.0.5")
    monkeypatch.setenv("AQF_IBKR_PORT", "4002")
    monkeypatch.setenv("AQF_IBKR_CLIENT_ID", "11")
    monkeypatch.setenv("AQF_IBKR_ACCOUNT", "DU123456")
    monkeypatch.setenv("AQF_IBKR_READONLY", "true")
    monkeypatch.setenv("AQF_IBKR_TIMEOUT", "9.5")

    config = AppConfig.from_env(base_dir=Path("/tmp/project"))

    assert config.base_dir == Path("/tmp/project")
    assert config.broker_mode == "ibkr"
    assert config.ibkr.host == "10.0.0.5"
    assert config.ibkr.port == 4002
    assert config.ibkr.client_id == 11
    assert config.ibkr.account == "DU123456"
    assert config.ibkr.readonly is True
    assert config.ibkr.timeout == 9.5
