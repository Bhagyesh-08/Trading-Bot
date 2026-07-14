#!/usr/bin/env python3
"""Command-line interface for placing Binance Futures Testnet orders.

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500
"""

from __future__ import annotations

import argparse
import sys

from bot.client import (
    BinanceClientError,
    CredentialsError,
    NetworkError,
    create_futures_client,
)
from bot.logging_config import get_logger, setup_logging
from bot.orders import (
    format_order_success,
    format_order_summary,
    submit_validated_order,
)
from bot.validators import ValidationError, validate_order_params


def build_parser() -> argparse.ArgumentParser:
    """Create the argparse parser for order placement."""
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Place MARKET or LIMIT orders on Binance USDT-M Futures Testnet."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--symbol",
        required=True,
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side",
        required=True,
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        help="Order type: MARKET or LIMIT",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        help="Order quantity (base asset), must be > 0",
    )
    parser.add_argument(
        "--price",
        default=None,
        help="Limit price (required for LIMIT orders)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, validate, submit order, and print results.

    Returns:
        Process exit code (0 on success, non-zero on failure).
    """
    # File-only logging; user-facing messages go through print().
    setup_logging(console=False)
    logger = get_logger("cli")
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        params = validate_order_params(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(format_order_summary(params))
    print()
    print("Submitting order to Binance Futures Testnet...")

    try:
        client = create_futures_client(ping=True)
        result = submit_validated_order(client, params)
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except CredentialsError as exc:
        logger.error("Credentials error: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 3
    except NetworkError as exc:
        logger.error("Network error: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 4
    except BinanceClientError as exc:
        logger.error("Binance client error: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 5
    except Exception as exc:  # noqa: BLE001 — last-resort readable failure
        logger.exception("Unexpected failure")
        print(f"Error: Unexpected failure: {exc}", file=sys.stderr)
        return 1

    print()
    print(format_order_success(result))
    logger.info(
        "Order complete: id=%s status=%s executedQty=%s avgPrice=%s",
        result.order_id,
        result.status,
        result.executed_qty,
        result.avg_price,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
