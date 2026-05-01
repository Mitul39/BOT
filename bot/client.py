"""
Binance Futures Testnet Client
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A lightweight wrapper around the Binance Futures USDT-M REST API.

Handles:
  - HMAC-SHA256 request signing
  - Automatic timestamping
  - Retries with exponential back-off for transient network errors
  - Structured logging of every request / response cycle

All endpoints target the **testnet** base URL.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests.exceptions import ConnectionError, Timeout

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BASE_URL = "https://testnet.binancefuture.com"
MAX_RETRIES = 3
RETRY_BACKOFF = 1.0  # seconds; doubles each retry
REQUEST_TIMEOUT = 10  # seconds


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------
class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-success response."""

    def __init__(self, status_code: int, code: int, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(
            f"Binance API Error {code} (HTTP {status_code}): {message}"
        )


# ---------------------------------------------------------------------------
# Client class
# ---------------------------------------------------------------------------
class BinanceFuturesClient:
    """Thin wrapper for the Binance Futures USDT-M Testnet API.

    Parameters
    ----------
    api_key : str
        Binance Futures Testnet API key.
    api_secret : str
        Binance Futures Testnet API secret.
    """

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError(
                "API key and secret are required. "
                "Set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET "
                "in your .env file."
            )
        self._api_key = api_key
        self._api_secret = api_secret
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add ``timestamp`` and ``signature`` to *params* (in-place)."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        """Execute an HTTP request with optional signing and retries.

        Raises
        ------
        BinanceAPIError
            If the API returns a non-2xx status.
        ConnectionError / Timeout
            Re-raised after *MAX_RETRIES* failed attempts.
        """
        url = f"{BASE_URL}{path}"
        params = dict(params or {})

        if signed:
            self._sign(params)

        last_exception: Optional[Exception] = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                logger.debug(
                    "API Request  [%s %s] attempt=%d params=%s",
                    method, path, attempt, params,
                )
                resp = self._session.request(
                    method, url, params=params, timeout=REQUEST_TIMEOUT
                )
                body = resp.json()
                logger.debug(
                    "API Response [%s %s] status=%d body=%s",
                    method, path, resp.status_code, body,
                )

                if resp.status_code >= 400:
                    raise BinanceAPIError(
                        status_code=resp.status_code,
                        code=body.get("code", -1),
                        message=body.get("msg", resp.text),
                    )
                return body

            except (ConnectionError, Timeout) as exc:
                last_exception = exc
                wait = RETRY_BACKOFF * (2 ** (attempt - 1))
                logger.warning(
                    "Network error on attempt %d/%d: %s — retrying in %.1fs",
                    attempt, MAX_RETRIES, exc, wait,
                )
                time.sleep(wait)

        # All retries exhausted
        logger.error("All %d retries failed for %s %s", MAX_RETRIES, method, path)
        raise last_exception  # type: ignore[misc]

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------
    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange info (available symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_ticker_price(self, symbol: str) -> float:
        """Return the latest price for *symbol*."""
        data = self._request("GET", "/fapi/v1/ticker/price", {"symbol": symbol})
        return float(data["price"])

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Place a new order on Binance Futures Testnet.

        Parameters
        ----------
        symbol : str
            Trading pair (e.g. ``BTCUSDT``).
        side : str
            ``BUY`` or ``SELL``.
        order_type : str
            ``MARKET``, ``LIMIT``, or ``STOP``.
        quantity : float
            Order quantity.
        price : float, optional
            Required for LIMIT and STOP orders.
        stop_price : float, optional
            Required for STOP orders.
        time_in_force : str, optional
            E.g. ``GTC``, ``IOC``. Defaults to ``GTC`` for LIMIT/STOP.

        Returns
        -------
        dict
            The full order response from Binance.
        """
        # Binance uses "STOP" (not "STOP_LIMIT") for futures stop-limit
        api_order_type = order_type
        if order_type == "STOP_LIMIT":
            api_order_type = "STOP"

        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": api_order_type,
            "quantity": quantity,
        }

        if order_type in ("LIMIT", "STOP_LIMIT"):
            params["price"] = price
            params["timeInForce"] = time_in_force or "GTC"

        if order_type == "STOP_LIMIT":
            params["stopPrice"] = stop_price

        logger.info(
            "Placing %s %s order: symbol=%s qty=%s price=%s stop=%s",
            side, order_type, symbol, quantity, price, stop_price,
        )
        return self._request("POST", "/fapi/v1/order", params, signed=True)

    def place_algo_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float,
        stop_price: float,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """Place a conditional (stop) order via the Algo Order API.

        Binance Futures now requires STOP / TAKE_PROFIT orders to be placed
        through ``/fapi/v1/algoOrder`` with ``algoType=CONDITIONAL``.

        Parameters
        ----------
        symbol : str
            Trading pair (e.g. ``BTCUSDT``).
        side : str
            ``BUY`` or ``SELL``.
        order_type : str
            ``STOP`` or ``TAKE_PROFIT``.
        quantity : float
            Order quantity.
        price : float
            Limit execution price after trigger.
        stop_price : float
            Trigger / activation price.
        time_in_force : str
            E.g. ``GTC``, ``IOC``. Defaults to ``GTC``.

        Returns
        -------
        dict
            The full algo-order response from Binance.
        """
        params: Dict[str, Any] = {
            "algoType": "CONDITIONAL",
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "price": price,
            "triggerPrice": stop_price,
            "timeInForce": time_in_force,
        }

        logger.info(
            "Placing ALGO %s %s order: symbol=%s qty=%s price=%s stop=%s",
            side, order_type, symbol, quantity, price, stop_price,
        )
        return self._request("POST", "/fapi/v1/algoOrder", params, signed=True)
