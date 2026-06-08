#!/usr/bin/env python3
"""
Trading bot CLI for Binance Futures Testnet.
Usage examples:
    python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.01
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT  --quantity 0.1 --price 3000
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --price 80000
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 79500 --stop-price 80000
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import validate_all, ValidationError

load_dotenv()
logger = setup_logger("trading_bot.cli")

ORDER_TYPE_CHOICES = ("MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT")
SIDE_CHOICES = ("BUY", "SELL")


def print_banner() -> None:
    print("\n" + "=" * 58)
    print("  Binance Futures Testnet Trading Bot")
    print("=" * 58)


def prompt_choice(prompt: str, choices: tuple[str, ...], default: str | None = None) -> str:
    choice_map = {str(index + 1): value for index, value in enumerate(choices)}
    default_hint = f" [{default}]" if default else ""

    while True:
        print(prompt)
        for index, value in enumerate(choices, start=1):
            print(f"  {index}. {value}")
        raw = input(f"Select an option{default_hint}: ").strip()
        if not raw and default:
            return default
        if raw in choice_map:
            return choice_map[raw]
        upper_raw = raw.upper()
        if upper_raw in choices:
            return upper_raw
        print("  Invalid choice. Please try again.\n")


def prompt_text(prompt: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"{prompt}{suffix}: ").strip()
        if value:
            return value
        if default is not None:
            return default
        print("  This field is required. Please try again.")


def prompt_order_inputs() -> dict:
    print_banner()
    print("Interactive mode")
    print("Choose the order details below.\n")
    symbol = prompt_text("Symbol", "BTCUSDT").upper()
    side = prompt_choice("Side", SIDE_CHOICES, default="BUY")
    order_type = prompt_choice("Order type", ORDER_TYPE_CHOICES, default="MARKET")
    quantity = prompt_text("Quantity", "0.01")

    price = None
    stop_price = None

    if order_type == "LIMIT":
        price = prompt_text("Limit price")
    elif order_type == "STOP_MARKET":
        price = prompt_text("Stop price")
    elif order_type == "STOP_LIMIT":
        price = prompt_text("Limit price")
        stop_price = prompt_text("Stop price")

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
    }


def get_credentials() -> tuple[str, str]:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        print("\n  ✗  Missing API credentials.")
        print("     Set BINANCE_API_KEY and BINANCE_API_SECRET in a .env file.\n")
        sys.exit(1)
    return api_key, api_secret


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--interactive", action="store_true",
        help="Run with prompts instead of passing all values manually",
    )
    parser.add_argument(
        "--symbol", default=None,
        help="Trading pair, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side", default=None,
        help="BUY or SELL",
    )
    parser.add_argument(
        "--type", dest="order_type", default=None,
        help="MARKET | LIMIT | STOP_MARKET | STOP_LIMIT",
    )
    parser.add_argument(
        "--quantity", default=None,
        help="Order quantity (e.g. 0.01)",
    )
    parser.add_argument(
        "--price", default=None,
        help="Limit price (LIMIT, STOP_LIMIT) or stop trigger price (STOP_MARKET)",
    )
    parser.add_argument(
        "--stop-price", dest="stop_price", default=None,
        help="Stop trigger price for STOP_LIMIT orders",
    )
    return parser


def _is_complete(args: argparse.Namespace) -> bool:
    return all(
        getattr(args, field) is not None
        for field in ("symbol", "side", "order_type", "quantity")
    )


def _build_params_from_args(args: argparse.Namespace) -> dict:
    if not _is_complete(args):
        missing = [
            flag for flag, field in (
                ("--symbol", "symbol"),
                ("--side", "side"),
                ("--type", "order_type"),
                ("--quantity", "quantity"),
            )
            if getattr(args, field) is None
        ]
        raise ValidationError(
            "Missing required arguments: " + ", ".join(missing) + ". Use --interactive for prompts."
        )

    return {
        "symbol": args.symbol,
        "side": args.side,
        "order_type": args.order_type,
        "quantity": args.quantity,
        "price": args.price,
        "stop_price": args.stop_price,
    }


def _print_validation_error(exc: ValidationError) -> None:
    print("\n  Validation failed")
    print(f"  {exc}\n")
    print("  Tip: use `--interactive` if you want prompts instead of flags.\n")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.interactive:
        raw_params = prompt_order_inputs()
    else:
        try:
            raw_params = _build_params_from_args(args)
        except ValidationError as exc:
            logger.error("Validation error — %s", exc)
            print(f"\n  ✗  {exc}\n")
            parser.print_help()
            sys.exit(1)

    # Validate inputs
    try:
        params = validate_all(**raw_params)
    except ValidationError as exc:
        logger.error("Validation error — %s", exc)
        _print_validation_error(exc)
        sys.exit(1)

    # Build client
    api_key, api_secret = get_credentials()
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)

    # Place order
    try:
        if not args.interactive:
            print_banner()
        place_order(
            client=client,
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
        )
    except (BinanceClientError, ValueError):
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n  Aborted.\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
