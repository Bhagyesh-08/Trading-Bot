"""Order placement helpers for Binance USDT-M Futures Testnet."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from binance.client import Client

from bot.client import safe_call
from bot.logging_config import get_logger
from bot.validators import ValidatedOrderParams, validate_order_params

logger = get_logger("orders")


@dataclass(frozen=True, slots=True)
class OrderResult:
    """Normalized view of a futures order response for CLI display."""

    order_id: int | str
    status: str
    executed_qty: str
    avg_price: str | None
    raw: dict[str, Any]


def place_order(
    client: Client,
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
) -> OrderResult:
    """Validate inputs and submit a MARKET or LIMIT futures order.

    Supports:
        - MARKET BUY / MARKET SELL
        - LIMIT BUY / LIMIT SELL (GTC)

    Args:
        client: Configured Futures Testnet client.
        symbol: Trading pair (e.g. BTCUSDT).
        side: BUY or SELL.
        order_type: MARKET or LIMIT.
        quantity: Order quantity in base asset.
        price: Required for LIMIT orders.

    Returns:
        ``OrderResult`` with fields for CLI presentation.
    """
    params = validate_order_params(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
    )
    return submit_validated_order(client, params)


def submit_validated_order(client: Client, params: ValidatedOrderParams) -> OrderResult:
    """Submit an already-validated order to Binance Futures."""
    payload: dict[str, Any] = {
        "symbol": params.symbol,
        "side": params.side,
        "type": params.order_type,
        "quantity": params.quantity,
    }

    if params.order_type == "LIMIT":
        payload["price"] = params.price
        payload["timeInForce"] = "GTC"

    logger.info(
        "Submitting %s %s %s qty=%s price=%s",
        params.order_type,
        params.side,
        params.symbol,
        params.quantity,
        params.price,
    )

    response = safe_call("futures_create_order", client.futures_create_order, **payload)
    return _parse_order_response(response)


def _parse_order_response(response: dict[str, Any]) -> OrderResult:
    """Extract display fields from a Binance futures order response."""
    order_id = response.get("orderId", "N/A")
    status = str(response.get("status", "UNKNOWN"))
    executed_qty = str(response.get("executedQty", "0"))
    avg_price = _normalize_avg_price(response.get("avgPrice"))

    return OrderResult(
        order_id=order_id,
        status=status,
        executed_qty=executed_qty,
        avg_price=avg_price,
        raw=response,
    )


def _normalize_avg_price(avg_price_raw: Any) -> str | None:
    """Return a displayable average price, or None when missing / zero."""
    if avg_price_raw is None:
        return None
    text = str(avg_price_raw).strip()
    if text in {"", "0", "0.0", "0.00", "0.00000"}:
        return None
    try:
        if float(text) == 0:
            return None
    except ValueError:
        pass
    return text


def format_order_summary(params: ValidatedOrderParams) -> str:
    """Return a human-readable order summary block (pre-submit)."""
    lines = [
        "Order Summary",
        "-------------",
        f"Symbol   : {params.symbol}",
        f"Side     : {params.side}",
        f"Type     : {params.order_type}",
        f"Quantity : {params.quantity}",
    ]
    if params.order_type == "LIMIT":
        lines.append(f"Price    : {params.price}")
    else:
        lines.append("Price    : (market)")
    return "\n".join(lines)


def format_order_success(result: OrderResult) -> str:
    """Return a human-readable success block (post-submit)."""
    lines = [
        "Order Submitted Successfully",
        "----------------------------",
        f"Order ID           : {result.order_id}",
        f"Status             : {result.status}",
        f"Executed Quantity  : {result.executed_qty}",
    ]
    if result.avg_price is not None:
        lines.append(f"Average Price      : {result.avg_price}")
    else:
        lines.append("Average Price      : N/A")
    return "\n".join(lines)
