"""
Order Placement Logic
~~~~~~~~~~~~~~~~~~~~~
High-level functions for placing Market, Limit, and Stop-Limit orders.
Each function validates inputs, delegates to the client, and returns a
structured result dict with the most relevant response fields.
"""

import logging
from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient
from bot.validators import validate_all

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _extract_response(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Pull the most important fields from a raw Binance order response."""
    return {
        "orderId": raw.get("orderId"),
        "symbol": raw.get("symbol"),
        "side": raw.get("side"),
        "type": raw.get("type"),
        "status": raw.get("status"),
        "origQty": raw.get("origQty"),
        "executedQty": raw.get("executedQty"),
        "avgPrice": raw.get("avgPrice", "N/A"),
        "price": raw.get("price"),
        "stopPrice": raw.get("stopPrice", "N/A"),
        "timeInForce": raw.get("timeInForce", "N/A"),
        "updateTime": raw.get("updateTime"),
    }


# ---------------------------------------------------------------------------
# Public order functions
# ---------------------------------------------------------------------------
def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
) -> Dict[str, Any]:
    """Place a **MARKET** order.

    Parameters
    ----------
    client : BinanceFuturesClient
    symbol : str – e.g. ``BTCUSDT``
    side : str – ``BUY`` or ``SELL``
    quantity : float – order size

    Returns
    -------
    dict
        Structured order response.
    """
    params = validate_all(symbol, side, "MARKET", quantity)
    logger.info(
        "Submitting MARKET %s order for %.6f %s",
        params["side"], params["quantity"], params["symbol"],
    )

    raw = client.place_order(
        symbol=params["symbol"],
        side=params["side"],
        order_type="MARKET",
        quantity=params["quantity"],
    )

    result = _extract_response(raw)
    logger.info("MARKET order placed — orderId=%s status=%s", result["orderId"], result["status"])
    return result


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """Place a **LIMIT** order.

    Parameters
    ----------
    client : BinanceFuturesClient
    symbol, side, quantity : standard order params
    price : float – limit price
    time_in_force : str – ``GTC`` (default), ``IOC``, or ``FOK``

    Returns
    -------
    dict
        Structured order response.
    """
    params = validate_all(symbol, side, "LIMIT", quantity, price=price)
    logger.info(
        "Submitting LIMIT %s order for %.6f %s @ %.2f",
        params["side"], params["quantity"], params["symbol"], params["price"],
    )

    raw = client.place_order(
        symbol=params["symbol"],
        side=params["side"],
        order_type="LIMIT",
        quantity=params["quantity"],
        price=params["price"],
        time_in_force=time_in_force,
    )

    result = _extract_response(raw)
    logger.info("LIMIT order placed — orderId=%s status=%s", result["orderId"], result["status"])
    return result


def _extract_algo_response(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Pull the most important fields from a Binance Algo Order response."""
    return {
        "orderId": raw.get("algoId", raw.get("orderId")),
        "symbol": raw.get("symbol"),
        "side": raw.get("side"),
        "type": raw.get("orderType", raw.get("type", "STOP")),
        "status": raw.get("algoStatus", raw.get("status")),
        "origQty": raw.get("quantity", raw.get("origQty")),
        "executedQty": raw.get("executedQty", "0"),
        "avgPrice": raw.get("avgPrice", "N/A"),
        "price": raw.get("price"),
        "stopPrice": raw.get("triggerPrice", raw.get("stopPrice")),
        "timeInForce": raw.get("timeInForce", "N/A"),
        "updateTime": raw.get("updateTime"),
    }


def place_stop_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """Place a **STOP-LIMIT** order (bonus order type).

    Uses the Binance Algo Order API (``/fapi/v1/algoOrder``) with
    ``algoType=CONDITIONAL``, which is now required for STOP orders.

    Parameters
    ----------
    client : BinanceFuturesClient
    symbol, side, quantity : standard order params
    price : float – limit execution price after trigger
    stop_price : float – trigger price
    time_in_force : str – ``GTC`` (default)

    Returns
    -------
    dict
        Structured order response.
    """
    params = validate_all(
        symbol, side, "STOP_LIMIT", quantity, price=price, stop_price=stop_price
    )
    logger.info(
        "Submitting STOP-LIMIT %s order for %.6f %s @ %.2f (trigger %.2f)",
        params["side"],
        params["quantity"],
        params["symbol"],
        params["price"],
        params["stop_price"],
    )

    raw = client.place_algo_order(
        symbol=params["symbol"],
        side=params["side"],
        order_type="STOP",
        quantity=params["quantity"],
        price=params["price"],
        stop_price=params["stop_price"],
        time_in_force=time_in_force,
    )

    result = _extract_algo_response(raw)
    logger.info(
        "STOP-LIMIT order placed — orderId=%s status=%s",
        result["orderId"], result["status"],
    )
    return result
