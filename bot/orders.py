from typing import Optional

from .client import BinanceFuturesClient, BinanceClientError
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


def _print_response(response: dict) -> None:
    """Print the response fields that matter."""
    fields = [
        ("orderId",      "Order ID"),
        ("symbol",       "Symbol"),
        ("side",         "Side"),
        ("type",         "Type"),
        ("origQty",      "Requested Qty"),
        ("executedQty",  "Executed Qty"),
        ("avgPrice",     "Avg Price"),
        ("price",        "Limit Price"),
        ("stopPrice",    "Stop Price"),
        ("status",       "Status"),
        ("timeInForce",  "Time-in-Force"),
        ("updateTime",   "Updated At"),
    ]
    print("\n" + "=" * 50)
    print("  ORDER RESPONSE")
    print("=" * 50)
    for key, label in fields:
        val = response.get(key)
        if val is not None and val != "" and val != "0" and val != 0:
            print(f"  {label:<18}: {val}")
    print("=" * 50 + "\n")


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> dict:
    """Place MARKET, LIMIT, STOP_MARKET, and STOP_LIMIT orders."""
    # Request summary
    print("\n" + "-" * 50)
    print("  ORDER REQUEST SUMMARY")
    print("-" * 50)
    print(f"  Symbol    : {symbol}")
    print(f"  Side      : {side}")
    print(f"  Type      : {order_type}")
    print(f"  Quantity  : {quantity}")
    if price is not None:
        print(f"  {'Price':<10}: {price}")
    if stop_price is not None:
        print(f"  {'Stop Price':<10}: {stop_price}")
    print("-" * 50)

    logger.info(
        "Placing order — symbol=%s side=%s type=%s qty=%s price=%s",
        symbol, side, order_type, quantity, price,
    )

    try:
        if order_type == "MARKET":
            response = client.place_order(
                symbol=symbol,
                side=side,
                order_type="MARKET",
                quantity=quantity,
            )
        elif order_type == "LIMIT":
            response = client.place_order(
                symbol=symbol,
                side=side,
                order_type="LIMIT",
                quantity=quantity,
                price=price,
            )
        elif order_type == "STOP_MARKET":
            response = client.place_order(
                symbol=symbol,
                side=side,
                order_type="STOP_MARKET",
                quantity=quantity,
                stop_price=price,
            )
        elif order_type == "STOP_LIMIT":
            response = client.place_order(
                symbol=symbol,
                side=side,
                order_type="STOP",
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
        else:
            raise ValueError(f"Unsupported order type: {order_type}")

    except BinanceClientError as exc:
        logger.error("Order placement failed — %s", exc)
        print(f"\n  ✗  Order FAILED: {exc}\n")
        raise

    logger.info(
        "Order placed successfully — orderId=%s status=%s",
        response.get("orderId"),
        response.get("status"),
    )

    _print_response(response)
    print(f"  ✓  Order placed successfully! (orderId={response.get('orderId')})\n")

    return response
