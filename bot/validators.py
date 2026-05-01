"""
Input Validators
~~~~~~~~~~~~~~~~
Pure validation functions for CLI / API inputs.
Each function raises ``ValueError`` with a human-readable message on failure
and returns the sanitised value on success.
"""

from typing import Optional


# ---------------------------------------------------------------------------
# Supported enumerations
# ---------------------------------------------------------------------------
VALID_SIDES = ("BUY", "SELL")
VALID_ORDER_TYPES = ("MARKET", "LIMIT", "STOP_LIMIT")


def validate_symbol(symbol: str) -> str:
    """Validate and normalise a trading symbol (e.g. ``BTCUSDT``).

    Rules:
      - Must be non-empty
      - Must be alphanumeric (no spaces / special characters)
      - Returned in uppercase
    """
    if not symbol or not symbol.strip():
        raise ValueError("Symbol must not be empty.")
    cleaned = symbol.strip().upper()
    if not cleaned.isalnum():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Must contain only letters and digits "
            f"(e.g. BTCUSDT)."
        )
    return cleaned


def validate_side(side: str) -> str:
    """Validate order side – must be BUY or SELL."""
    cleaned = side.strip().upper()
    if cleaned not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}."
        )
    return cleaned


def validate_order_type(order_type: str) -> str:
    """Validate order type – MARKET, LIMIT, or STOP_LIMIT."""
    cleaned = order_type.strip().upper().replace("-", "_").replace(" ", "_")
    if cleaned not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return cleaned


def validate_quantity(quantity: float) -> float:
    """Quantity must be a positive number."""
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    return qty


def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
    """Price is required and must be positive for LIMIT and STOP_LIMIT orders.

    For MARKET orders, price is ignored (may be ``None``).
    """
    if order_type == "MARKET":
        return None  # price not used for market orders

    if price is None:
        raise ValueError(
            f"Price is required for {order_type} orders."
        )
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be positive, got {p}.")
    return p


def validate_stop_price(
    stop_price: Optional[float], order_type: str
) -> Optional[float]:
    """Stop price is required and must be positive for STOP_LIMIT orders only."""
    if order_type != "STOP_LIMIT":
        return None

    if stop_price is None:
        raise ValueError("Stop price is required for STOP_LIMIT orders.")
    try:
        sp = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be positive, got {sp}.")
    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> dict:
    """Run all validators and return a sanitised parameter dict.

    Raises ``ValueError`` on the first validation failure.
    """
    ot = validate_order_type(order_type)
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": ot,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, ot),
        "stop_price": validate_stop_price(stop_price, ot),
    }
