"""
Thin wrapper around the Binance Futures (USDT-M) Testnet REST API.

Implemented with direct HTTP calls (requests) rather than python-binance
so the request signing, error handling, and logging are fully explicit
and easy to review. All network I/O for the app is isolated here so the
order/CLI layers never talk to `requests` directly.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised when Binance returns an error response (4xx/5xx with a Binance error body)."""

    def __init__(self, status_code: int, code: Optional[int], message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code} (HTTP {status_code}): {message}")


class BinanceNetworkError(Exception):
    """Raised for connection failures, timeouts, or other transport-level errors."""


class BinanceFuturesTestnetClient:
    """
    Minimal signed REST client for Binance Futures (USDT-M) Testnet.

    Only the endpoints this app needs are implemented:
      - POST /fapi/v1/order   (place order)
      - GET  /fapi/v1/order   (query order status)
      - GET  /fapi/v2/account (sanity/auth check)
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret are required.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # -- internals ---------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params.setdefault("recvWindow", 5000)
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256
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
        url = f"{self.base_url}{path}"
        params = params or {}

        if signed:
            params = self._sign(params)

        # Redact secrets before logging the outgoing request
        safe_params = {k: v for k, v in params.items() if k != "signature"}
        logger.debug("REQUEST %s %s params=%s", method, url, safe_params)

        try:
            response = self.session.request(method, url, params=params, timeout=self.timeout)
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s %s", method, url)
            raise BinanceNetworkError(f"Request to {path} timed out.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s %s -> %s", method, url, exc)
            raise BinanceNetworkError(f"Could not connect to {self.base_url}.") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected network error: %s %s -> %s", method, url, exc)
            raise BinanceNetworkError(str(exc)) from exc

        logger.debug("RESPONSE %s %s status=%s body=%s", method, url, response.status_code, response.text)

        try:
            body = response.json()
        except ValueError:
            body = {}

        if response.status_code >= 400:
            code = body.get("code")
            message = body.get("msg", response.text or "Unknown error")
            logger.error("API error on %s %s: code=%s msg=%s", method, path, code, message)
            raise BinanceAPIError(response.status_code, code, message)

        return body

    # -- public endpoints ---------------------------------------------

    def check_connectivity(self) -> Dict[str, Any]:
        """GET account info as an auth/connectivity sanity check."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """
        Place a MARKET or LIMIT order on Binance Futures Testnet.

        Returns the parsed JSON order response from Binance.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force

        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query a single order's current status."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)
