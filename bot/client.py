import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

logger = setup_logger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Binance API-level error."""
    pass


class BinanceFuturesClient:
    """Small wrapper around the Binance Futures Testnet REST API."""

    def __init__(self, api_key: str, api_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = TESTNET_BASE_URL
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised — base_url=%s", self.base_url)

    # Internal helpers

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        signed_params = self._sign(params)

        logger.debug("REQUEST  %s %s  params=%s", method.upper(), url, signed_params)

        try:
            if method.upper() == "POST":
                resp = self.session.post(url, data=signed_params, timeout=10)
            else:
                resp = self.session.get(url, params=signed_params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error — %s", exc)
            raise BinanceClientError(f"Network error: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out — %s %s", method, url)
            raise BinanceClientError("Request timed out.") from None

        logger.debug("RESPONSE status=%s  body=%s", resp.status_code, resp.text)

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response: %s", resp.text)
            raise BinanceClientError(f"Non-JSON response: {resp.text}")

        if resp.status_code != 200:
            code = data.get("code", resp.status_code)
            msg = data.get("msg", resp.text)
            logger.error("API error code=%s msg=%s", code, msg)
            raise BinanceClientError(f"API error [{code}]: {msg}")

        return data

    # Public methods

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price

        if order_type == "STOP":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = time_in_force

        return self._request("POST", "/fapi/v1/order", params)

    def get_account_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/account", {})
