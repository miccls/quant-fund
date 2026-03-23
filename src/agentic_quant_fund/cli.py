from __future__ import annotations

import argparse
import socket
from pathlib import Path

from .broker import BrokerConnectionError, BrokerDependencyError
from .config import AppConfig
from .service import build_platform


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Agentic Quant Fund v1 CLI")
    parser.add_argument("--base-dir", type=Path, default=Path.cwd(), help="project base directory")
    parser.add_argument("--broker-mode", choices=["stub", "ibkr"], default=None, help="override AQF_BROKER_MODE")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="show platform status")
    subparsers.add_parser("paper-session", help="run one paper-trading cycle")
    subparsers.add_parser("reconcile", help="reconcile internal and broker positions")
    subparsers.add_parser("daily-report", help="generate the daily ops report")
    subparsers.add_parser("broker-status", help="inspect broker connectivity and balances")
    subparsers.add_parser("broker-positions", help="fetch broker positions")
    subparsers.add_parser("broker-diagnose", help="check broker host and port reachability")
    return parser


def _build_config(args: argparse.Namespace) -> AppConfig:
    config = AppConfig.from_env(base_dir=args.base_dir)
    if args.broker_mode:
        config.broker_mode = args.broker_mode
    return config


def _port_is_open(host: str, port: int, timeout: float) -> tuple[bool, str]:
    sock = socket.socket()
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
    except OSError as exc:
        return False, f"{exc.__class__.__name__}: {exc}"
    finally:
        sock.close()
    return True, "reachable"


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    config = _build_config(args)

    if args.command == "broker-diagnose":
        open_ok, detail = _port_is_open(config.ibkr.host, config.ibkr.port, config.ibkr.timeout)
        print(
            " ".join(
                [
                    f"broker={config.broker_mode}",
                    f"host={config.ibkr.host}",
                    f"port={config.ibkr.port}",
                    f"client_id={config.ibkr.client_id}",
                    f"account={config.ibkr.account or 'unset'}",
                    f"readonly={config.ibkr.readonly}",
                    f"port_open={open_ok}",
                    f"detail={detail}",
                ]
            )
        )
        return 0 if open_ok else 1

    try:
        platform = build_platform(config)
    except (BrokerDependencyError, BrokerConnectionError) as exc:
        print(f"broker_error={exc}")
        return 1

    if args.command == "status":
        print(f"platform=agentic-quant-fund-v1 symbol=MES mode=paper broker={config.broker_mode}")
        return 0
    if args.command == "paper-session":
        print(platform.paper_trade_cycle())
        return 0
    if args.command == "reconcile":
        print(platform.ops.reconcile(platform.state.positions.values(), platform.broker.get_positions()))
        return 0
    if args.command == "daily-report":
        print(platform.ops.daily_report())
        return 0
    if args.command in {"broker-status", "broker-positions"}:
        try:
            platform.broker.connect()
            if args.command == "broker-status":
                balances = platform.broker.get_balances()
                print(
                    " ".join(
                        [
                            f"broker={config.broker_mode}",
                            f"connected={platform.broker.is_connected()}",
                            f"net_liq={balances.net_liquidation}",
                            f"cash={balances.cash}",
                            f"daily_pnl={balances.daily_pnl}",
                        ]
                    )
                )
            else:
                positions = platform.broker.get_positions()
                if not positions:
                    print("positions=0")
                else:
                    for position in positions:
                        print(f"symbol={position.symbol} quantity={position.quantity} avg_price={position.average_price}")
            return 0
        except (BrokerDependencyError, BrokerConnectionError) as exc:
            print(f"broker_error={exc}")
            return 1
        finally:
            try:
                platform.broker.disconnect()
            except Exception:
                pass
    parser.error(f"unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
