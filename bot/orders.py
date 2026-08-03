"""
Order placement orchestration.

Sits between the CLI and the API client: takes a validated OrderRequest,
logs a clear summary before/after the call, and normalizes the response
into a small OrderResult the CLI can print without knowing Binance's
raw response schema.
"""

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from .client import BinanceAPIError, BinanceFuturesTestnetClient, BinanceNetworkError
from .validators import OrderRequest

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[int] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    raw_response: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


def place_order(client: BinanceFuturesTestnetClient, request: OrderRequest) -> OrderResult:
    """
    Submit an order to Binance Futures Testnet and return a normalized result.

    Any BinanceAPIError / BinanceNetworkError is caught here, logged, and
    turned into a failed OrderResult rather than propagating — the CLI
    layer only needs to check `result.success`.
    """
    logger.info(
        "Order request | symbol=%s side=%s type=%s qty=%s price=%s tif=%s",
        request.symbol,
        request.side,
        request.order_type,
        request.quantity,
        request.price if request.price is not None else "N/A",
        request.time_in_force if request.order_type == "LIMIT" else "N/A",
    )

    try:
        response = client.place_order(
            symbol=request.symbol,
            side=request.side,
            order_type=request.order_type,
            quantity=request.quantity,
            price=request.price,
            time_in_force=request.time_in_force,
        )
    except BinanceAPIError as exc:
        logger.error("Order rejected by Binance: %s", exc.message)
        return OrderResult(success=False, error_message=f"API error: {exc.message} (code {exc.code})")
    except BinanceNetworkError as exc:
        logger.error("Network failure while placing order: %s", exc)
        return OrderResult(success=False, error_message=f"Network error: {exc}")

    result = OrderResult(
        success=True,
        order_id=response.get("orderId"),
        status=response.get("status"),
        executed_qty=response.get("executedQty"),
        avg_price=response.get("avgPrice"),
        raw_response=response,
    )

    logger.info(
        "Order response | orderId=%s status=%s executedQty=%s avgPrice=%s",
        result.order_id,
        result.status,
        result.executed_qty,
        result.avg_price,
    )

    return result
