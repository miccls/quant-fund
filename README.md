# Agentic Quant Fund v1

Python-first scaffold for a deterministic futures research and paper-trading platform.

Current scope:

- `MES`-first normalized market model
- deterministic strategy and risk engine interfaces
- append-only event journal
- stub paper broker plus optional `IBKR` paper adapter
- small CLI for backtest, paper-session, and broker inspection flows

This project is intentionally conservative. The LLM-facing ops layer is observational only and is not on the order path.

## What `MES` is

`MES` is the `Micro E-mini S&P 500` futures contract traded on `CME`.

For this project, `MES` is the starting instrument because it is a smaller and simpler contract to build around than the full-size `ES` contract:

- it tracks the `S&P 500` index future
- it has a `5 USD` multiplier per index point
- it has a `0.25` point tick size
- each tick is worth `1.25 USD`

The codebase is currently `MES`-first, not generic across many futures products yet. A few places use `MES` explicitly in order to keep the first version deterministic and easier to reason about.

## How to read this project

If you want to understand the system quickly, read it in this order:

1. `README.md`
2. `src/agentic_quant_fund/cli.py`
3. `src/agentic_quant_fund/service.py`
4. `src/agentic_quant_fund/strategy.py`
5. `src/agentic_quant_fund/risk.py`
6. `src/agentic_quant_fund/broker.py`
7. `src/agentic_quant_fund/data.py`
8. `src/agentic_quant_fund/models.py`
9. `src/agentic_quant_fund/journal.py`
10. `tests/`

That order mirrors the runtime path: command entrypoint, platform assembly, signal generation, risk approval, broker submission, data model, and tests.

### Reading map

Start with `cli.py`.
It tells you what the platform can do from the outside: status checks, a paper session, broker diagnostics, reconciliation, and reporting.

Then read `service.py`.
This is the best high-level file in the repo. It wires together the data provider, broker, strategy, risk engine, ops agent, journal, and in-memory platform state. The `paper_trade_cycle()` method is the core flow.

Then read `strategy.py`.
This is the current alpha placeholder: a simple deterministic momentum rule over recent daily bars. Treat it as a baseline scaffold, not as a claim of production-grade edge.

Then read `risk.py`.
This explains the operational constraints the system is trying to respect: allowed symbols, max position, gross exposure, stale-data rejection, trading window, daily loss limit, and kill switch behavior.

Then read `broker.py`.
This shows the two execution modes: an in-memory simulated paper broker and an optional `IBKR` paper adapter. This file is mainly about order plumbing, connectivity, and account/position reads.

Then read `data.py`.
Right now this is a placeholder normalized market data provider for local development and tests. It also shows the built-in contract metadata assumptions for `MES`.

Then read `models.py`.
This defines the shared vocabulary of the project: bars, positions, account snapshots, orders, fills, risk decisions, and journal events.

Then read `journal.py` and `ops.py`.
These are the observability pieces. The journal is append-only, and the ops layer is intentionally observational rather than part of order execution.

Finally, read the tests.
The tests are small, but they are useful because they show intended behavior in the most compressed form.

### Mental model

The current project is aligned toward a conservative research and paper-trading platform for futures, not toward aggressive autonomous trading.

In plain terms, the design goal is:

- generate a deterministic signal
- convert it into a proposed target position
- pass it through hard risk checks
- submit only approved orders
- journal each step so behavior is inspectable and reproducible

That means the real focus of v1 is operational correctness and research discipline. The system is trying to make it easier to test whether a strategy has edge, rather than assuming edge already exists.

### Study plan

If you want to build intuition instead of just skimming files, use these questions while reading:

`README.md`
Ask: what problem is the repo trying to solve, and what is explicitly out of scope for v1?

`src/agentic_quant_fund/cli.py`
Ask: what are the public workflows, and what would an operator actually run day to day?

`src/agentic_quant_fund/service.py`
Ask: where does state live, what gets instantiated, and what exact sequence happens during one paper-trading cycle?

`src/agentic_quant_fund/strategy.py`
Ask: what is the signal input, what is the signal output, and what assumptions would have to be true for this rule to have real edge after costs?

`src/agentic_quant_fund/risk.py`
Ask: what failures is the system defending against, and which limits are about market risk versus operational safety?

`src/agentic_quant_fund/broker.py`
Ask: which parts are pure interface plumbing, which parts are broker-specific, and what changes when moving from stub paper mode to IBKR paper mode?

`src/agentic_quant_fund/data.py`
Ask: which data is realistic, which data is placeholder, and what would have to change before trusting backtests or paper sessions driven by this provider?

`src/agentic_quant_fund/models.py`
Ask: what are the core domain objects, and how do they constrain the rest of the architecture?

`src/agentic_quant_fund/journal.py` and `src/agentic_quant_fund/ops.py`
Ask: what gets recorded, what can be audited later, and why is the ops layer intentionally kept off the order path?

`tests/`
Ask: what behavior is considered important enough to lock down, and what major gaps still are not tested?

A useful second pass is to trace one trade end to end on paper:

1. A command enters through the CLI.
2. The platform is assembled.
3. Bars are loaded for `MES`.
4. The strategy emits a target position.
5. The system converts that into an order delta.
6. Risk either blocks or approves it.
7. The broker adapter submits it.
8. The journal records what happened.

If you can explain that flow without looking at the code, you understand the current project well enough to start improving it.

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
