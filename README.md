# Agentic Quant Fund v1

Python-first scaffold for a deterministic futures research and paper-trading platform.

Current scope:

- `MES`-first normalized market model
- deterministic strategy and risk engine interfaces
- append-only event journal
- stub paper broker plus optional `IBKR` paper adapter
- small CLI for backtest, paper-session, and broker inspection flows

This project is intentionally conservative. The LLM-facing ops layer is observational only and is not on the order path.

## Quick start

```bash
cd /home/ms/agentic-quant-fund
~/.local/bin/uv sync --dev
~/.local/bin/uv run pytest
~/.local/bin/uv run aqf status
~/.local/bin/uv run aqf --broker-mode stub paper-session
```

## Optional IBKR paper setup

Python dependency:

```bash
~/.local/bin/uv sync --dev --extra ibkr
```

Environment template:

```bash
cp .env.ibkr.example .env.ibkr
```

Default ports:

- `7497`: TWS paper
- `7496`: TWS live
- `4002`: IB Gateway paper
- `4001`: IB Gateway live

Export the variables you need before running the CLI:

```bash
export AQF_BROKER_MODE=ibkr
export AQF_IBKR_HOST=127.0.0.1
export AQF_IBKR_PORT=7497
export AQF_IBKR_CLIENT_ID=7
export AQF_IBKR_ACCOUNT=YOUR_PAPER_ACCOUNT
```

Broker bring-up checklist:

1. Install and launch `TWS` or `IB Gateway`.
2. Log in to the paper account, not the live account.
3. In the broker app, enable the API socket connection and confirm the configured port matches `AQF_IBKR_PORT`.
4. Keep localhost access enabled or explicitly allow `127.0.0.1` in trusted IPs.
5. Run the diagnosis command before the full broker command.

Useful commands:

```bash
~/.local/bin/uv run aqf --broker-mode ibkr broker-diagnose
~/.local/bin/uv run aqf --broker-mode ibkr broker-status
~/.local/bin/uv run aqf --broker-mode ibkr broker-positions
```
