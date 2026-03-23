from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class IBKRConfig:
    host: str = "127.0.0.1"
    port: int = 7497
    client_id: int = 7
    account: str | None = None
    readonly: bool = False
    timeout: float = 5.0


@dataclass(slots=True)
class AppConfig:
    base_dir: Path
    broker_mode: str = "stub"
    ibkr: IBKRConfig = field(default_factory=IBKRConfig)

    @classmethod
    def from_env(cls, base_dir: Path | None = None) -> "AppConfig":
        return cls(
            base_dir=base_dir or Path.cwd(),
            broker_mode=os.getenv("AQF_BROKER_MODE", "stub").strip().lower(),
            ibkr=IBKRConfig(
                host=os.getenv("AQF_IBKR_HOST", "127.0.0.1"),
                port=int(os.getenv("AQF_IBKR_PORT", "7497")),
                client_id=int(os.getenv("AQF_IBKR_CLIENT_ID", "7")),
                account=os.getenv("AQF_IBKR_ACCOUNT") or None,
                readonly=os.getenv("AQF_IBKR_READONLY", "false").strip().lower() in {"1", "true", "yes", "on"},
                timeout=float(os.getenv("AQF_IBKR_TIMEOUT", "5.0")),
            ),
        )
