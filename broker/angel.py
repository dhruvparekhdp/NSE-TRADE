"""Angel One SmartAPI wrapper (plan A8). Blocking SDK calls go through injectable runner.

REAL ORDERS require settings.mode=='live' AND settings.live_orders==True.
Place/modify/cancel raise if those flags are off.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from broker.errors import AuthError, RateLimited, Rejected, Unavailable
from config.broker_secrets import load_broker_secrets
from config.settings import get_settings


class AngelBroker:
    def __init__(
        self,
        *,
        api: Any = None,
        totp_now: Callable[[], str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.api = api
        self.totp_now = totp_now
        self.sleep = sleep
        self.jwt: str | None = None
        self.refresh: str | None = None
        self.feed_token: str | None = None
        self._last_order_ts = 0.0
        self._orders_by_tag: dict[str, dict[str, Any]] = {}
        self.settings = get_settings()

    def _throttle(self) -> None:
        gap = 1.0 / max(1, int(self.settings.orders_per_second))
        now = time.monotonic()
        wait = gap - (now - self._last_order_ts)
        if wait > 0:
            self.sleep(wait)
        self._last_order_ts = time.monotonic()

    def _map_error(self, resp: dict[str, Any]) -> None:
        if resp.get("status") is True or resp.get("success") is True:
            return
        msg = str(resp.get("message") or resp.get("errorcode") or "unknown")
        code = str(resp.get("errorcode") or "")
        low = msg.lower()
        if "AB1021" in code or "too many" in low:
            raise RateLimited(msg)
        if "token" in low or "session" in low or "invalid" in low and "login" in low:
            raise AuthError(msg)
        if resp.get("status") is False:
            raise Rejected(msg)
        raise Unavailable(msg)

    def login(self) -> dict[str, Any]:
        assert self.api is not None
        # Fail before generateSession. The error names the missing fields and does not call Angel.
        secrets = load_broker_secrets()
        totp = self.totp_now() if self.totp_now else ""
        try:
            resp = self.api.generateSession(secrets.client_code, secrets.pin, totp)
        except Exception as exc:  # network
            raise Unavailable(str(exc)) from exc
        if not resp.get("status"):
            # one retry after 30s left to caller; map error
            self._map_error(resp)
        data = resp.get("data") or {}
        self.jwt = data.get("jwtToken")
        self.refresh = data.get("refreshToken")
        self.feed_token = data.get("feedToken")
        return resp

    def profile(self) -> dict[str, Any]:
        assert self.api is not None and self.refresh
        resp = self.api.getProfile(self.refresh)
        self._map_error(resp)
        return resp

    def funds(self) -> dict[str, Any]:
        assert self.api is not None
        resp = self.api.rmsLimit()
        self._map_error(resp)
        return resp

    def ltp(self, exchange: str, trading_symbol: str, token: str) -> dict[str, Any]:
        assert self.api is not None
        resp = self.api.ltpData(exchange, trading_symbol, token)
        self._map_error(resp)
        return resp

    def candles(self, payload: dict[str, Any]) -> list[list[Any]]:
        assert self.api is not None
        for attempt in range(5):
            try:
                resp = self.api.getCandleData(payload)
            except Exception as exc:
                raise Unavailable(str(exc)) from exc
            try:
                self._map_error(resp)
                return list(resp.get("data") or [])
            except RateLimited:
                self.sleep(2.0 * (attempt + 1))
        raise RateLimited("AB1021 retries exhausted")

    def _live_guard(self) -> None:
        """Four flags, not two (NSE-006). Pytest forces every one of them off."""
        from broker.live_guard import assert_live_orders_allowed

        assert_live_orders_allowed()

    def get_order_by_tag(self, client_tag: str) -> dict[str, Any] | None:
        return self._orders_by_tag.get(client_tag)

    def place_order(
        self,
        *,
        client_tag: str,
        symbol: str,
        side: str,
        qty: int,
        order_type: str,
        product: str,
        purpose: str,
        price: float | None,
        trigger: float | None,
    ) -> dict[str, Any]:
        """Sync OrderManager surface (B11). Real send only when dual live gate is on."""
        existing = self._orders_by_tag.get(client_tag)
        if existing is not None:
            return existing
        self._live_guard()
        self._throttle()
        assert self.api is not None
        params = {
            "variety": "NORMAL",
            "ordertag": client_tag,
            "tradingsymbol": symbol,
            "symboltoken": "",
            "transactiontype": side,
            "exchange": "NSE",
            "ordertype": order_type,
            "producttype": product,
            "duration": "DAY",
            "price": str(price or 0),
            "triggerprice": str(trigger or 0),
            "quantity": str(qty),
            "purpose": purpose,
        }
        resp = self.api.placeOrder(params)
        self._map_error(resp)
        self._orders_by_tag[client_tag] = resp
        return resp

    def place_order_raw(self, params: dict[str, Any]) -> dict[str, Any]:
        self._live_guard()
        self._throttle()
        assert self.api is not None
        resp = self.api.placeOrder(params)
        self._map_error(resp)
        return resp

    def modify_order(self, params: dict[str, Any]) -> dict[str, Any]:
        self._live_guard()
        self._throttle()
        assert self.api is not None
        resp = self.api.modifyOrder(params)
        self._map_error(resp)
        return resp

    def cancel_order(self, client_tag: str, variety: str = "NORMAL") -> dict[str, Any]:
        self._live_guard()
        self._throttle()
        assert self.api is not None
        stored = self._orders_by_tag.get(client_tag) or {}
        order_id = stored.get("data", {}).get("orderid") if isinstance(stored.get("data"), dict) else client_tag
        resp = self.api.cancelOrder(order_id, variety)
        self._map_error(resp)
        return resp
