"""Input validation for futures order parameters."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

Side = Literal["BUY", "SELL"]
OrderType = Literal["MARKET", "LIMIT"]

# USDT-M perpetuals typically look like BTCUSDT, ETHUSDT, 1000PEPEUSDT, etc.
_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{4,20}$")

VALID_SIDES: frozenset[str] = frozenset({"BUY", "SELL"})
VALID_ORDER_TYPES: frozenset[str] = frozenset({"MARKET", "LIMIT"})


class ValidationError(ValueError):
    """Raised when CLI / order parameters fail validation."""


@dataclass(frozen=True, slots=True)
class ValidatedOrderParams:
    """Normalized, validated order parameters ready for submission."""

    symbol: str
    side: Side
    order_type: OrderType
    quantity: float
    price: float | None


def validate_symbol(symbol: str) -> str:
    """Validate and normalize a trading symbol.

    Args:
        symbol: Raw symbol string (e.g. ``btcusdt``).

    Returns:
        Uppercased symbol.

    Raises:
        ValidationError: If the symbol is empty or malformed.
    """
    if not symbol or not str(symbol).strip():
        raise ValidationError("Symbol is required (e.g. BTCUSDT).")

    normalized = str(symbol).strip().upper()
    if not _SYMBOL_PATTERN.fullmatch(normalized):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. "
            "Expected an alphanumeric USDT-M futures pair such as BTCUSDT."
        )
    if not normalized.endswith("USDT"):
        raise ValidationError(
            f"Invalid symbol '{normalized}'. "
            "This bot targets USDT-M futures; symbol must end with USDT."
        )
    return normalized


def validate_side(side: str) -> Side:
    """Validate and normalize order side to BUY or SELL."""
    if not side or not str(side).strip():
        raise ValidationError("Side is required: BUY or SELL.")

    normalized = str(side).strip().upper()
    if normalized not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return normalized  # type: ignore[return-value]


def validate_order_type(order_type: str) -> OrderType:
    """Validate and normalize order type to MARKET or LIMIT."""
    if not order_type or not str(order_type).strip():
        raise ValidationError("Order type is required: MARKET or LIMIT.")

    normalized = str(order_type).strip().upper()
    if normalized not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return normalized  # type: ignore[return-value]


def validate_quantity(quantity: float | str) -> float:
    """Validate that quantity is a positive number."""
    try:
        value = float(quantity)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            f"Invalid quantity '{quantity}'. Must be a positive number."
        ) from exc

    if value <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return value


def validate_price(price: float | str | None, order_type: OrderType) -> float | None:
    """Validate price based on order type.

    LIMIT orders require a price > 0. MARKET orders must not receive a price.
    """
    if order_type == "MARKET":
        if price is not None and str(price).strip() != "":
            # Allow callers to omit price; reject accidental non-empty values.
            try:
                if float(price) != 0:
                    raise ValidationError(
                        "Price must not be provided for MARKET orders."
                    )
            except (TypeError, ValueError) as exc:
                raise ValidationError(
                    "Price must not be provided for MARKET orders."
                ) from exc
        return None

    # LIMIT
    if price is None or str(price).strip() == "":
        raise ValidationError("LIMIT orders require a price greater than 0.")

    try:
        value = float(price)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            f"Invalid price '{price}'. Must be a positive number."
        ) from exc

    if value <= 0:
        raise ValidationError("LIMIT orders require a price greater than 0.")
    return value


def validate_order_params(
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
) -> ValidatedOrderParams:
    """Validate all order parameters and return a normalized dataclass."""
    normalized_type = validate_order_type(order_type)
    return ValidatedOrderParams(
        symbol=validate_symbol(symbol),
        side=validate_side(side),
        order_type=normalized_type,
        quantity=validate_quantity(quantity),
        price=validate_price(price, normalized_type),
    )
