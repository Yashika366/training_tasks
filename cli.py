#!/usr/bin/env python3
"""
CLI entry point for the simplified Binance Futures Testnet trading bot.

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

Credentials are read from environment variables (see README.md):
    BINANCE_TESTNET_API_KEY
    BINANCE_TESTNET_API_SECRET
"""

import argparse
import os
import sys

from bot.client import BinanceFuturesTestnetClient, DEFAULT_BASE_URL
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import ValidationError, validate_order_request


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"])
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "market", "limit"],
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", required=False, help="Limit price (required for LIMIT orders)")
    parser.add_argument(
        "--time-in-force", default="GTC", choices=["GTC", "IOC", "FOK"],
        help="Time in force for LIMIT orders (default: GTC)",
    )
    parser.add_argument(
        "--base-url", default=DEFAULT_BASE_URL,
        help=f"API base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (the log file always captures DEBUG detail).",
    )
    return parser


def print_summary(request) -> None:
    print("\n=== Order Request Summary ===")
    print(f"  Symbol:        {request.symbol}")
    print(f"  Side:          {request.side}")
    print(f"  Type:          {request.order_type}")
    print(f"  Quantity:      {request.quantity}")
    if request.order_type == "LIMIT":
        print(f"  Price:         {request.price}")
        print(f"  Time in force: {request.time_in_force}")
    print("==============================\n")


def print_result(result) -> None:
    if result.success:
        print("Order placed successfully.")
        print("=== Order Response ===")
        print(f"  Order ID:      {result.order_id}")
        print(f"  Status:        {result.status}")
        print(f"  Executed Qty:  {result.executed_qty}")
        print(f"  Avg Price:     {result.avg_price if result.avg_price not in (None, '0', '0.00000') else 'N/A (pending fill)'}")
        print("=======================\n")
    else:
        print("Order FAILED.")
        print(f"  Reason: {result.error_message}\n")


def main(argv=None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(args.log_level)

    # --- Validate input ---
    try:
        request = validate_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            time_in_force=args.time_in_force,
        )
    except ValidationError as exc:
        print(f"Invalid input: {exc}")
        logger.error("Validation failed: %s", exc)
        return 1

    print_summary(request)

    # --- Load credentials ---
    api_key = os.environ.get("BINANCE_TESTNET_API_KEY")
    api_secret = os.environ.get("BINANCE_TESTNET_API_SECRET")
    if not api_key or not api_secret:
        print(
            "Missing credentials. Set BINANCE_TESTNET_API_KEY and "
            "BINANCE_TESTNET_API_SECRET as environment variables (see README.md)."
        )
        logger.error("Missing API credentials in environment.")
        return 1

    # --- Place order ---
    try:
        client = BinanceFuturesTestnetClient(
            api_key=api_key, api_secret=api_secret, base_url=args.base_url
        )
        result = place_order(client, request)
    except Exception as exc:  # noqa: BLE001 - top-level safety net for unexpected errors
        logger.exception("Unexpected error while placing order.")
        print(f"Unexpected error: {exc}")
        return 1

    print_result(result)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
