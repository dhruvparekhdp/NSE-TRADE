"""Four flags must all be on before any SmartAPI order method runs."""

from __future__ import annotations

import pytest

from broker.angel import AngelBroker
from broker.errors import Rejected
from broker.live_guard import flags_allow_live, live_orders_allowed, startup_banner
from config.settings import get_settings, reset_settings_cache


class BoomAPI:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def placeOrder(self, *_a, **_k):  # noqa: N802
        self.calls.append("placeOrder")
        raise AssertionError("SmartAPI placeOrder was called")

    def modifyOrder(self, *_a, **_k):  # noqa: N802
        self.calls.append("modifyOrder")
        raise AssertionError("SmartAPI modifyOrder was called")

    def cancelOrder(self, *_a, **_k):  # noqa: N802
        self.calls.append("cancelOrder")
        raise AssertionError("SmartAPI cancelOrder was called")


def test_flags_allow_live_needs_every_switch():
    assert flags_allow_live(enabled=True, confirmed=True, mode="live", live_orders=True) is True
    assert flags_allow_live(enabled=False, confirmed=True, mode="live", live_orders=True) is False
    assert flags_allow_live(enabled=True, confirmed=False, mode="live", live_orders=True) is False
    assert flags_allow_live(enabled=True, confirmed=True, mode="paper", live_orders=True) is False
    assert flags_allow_live(enabled=True, confirmed=True, mode="live", live_orders=False) is False


def test_defaults_keep_live_off():
    assert live_orders_allowed() is False
    banner = startup_banner()
    assert "mode=paper" in banner
    assert "live=OFF" in banner


def test_order_methods_do_not_reach_the_sdk():
    api = BoomAPI()
    broker = AngelBroker(api=api, sleep=lambda _s: None)
    with pytest.raises(Rejected):
        broker.place_order_raw({"tradingsymbol": "SBIN-EQ"})
    with pytest.raises(Rejected):
        broker.modify_order({"orderid": "1"})
    with pytest.raises(Rejected):
        broker.cancel_order("1", "NORMAL")
    assert api.calls == []


def test_env_flags_cannot_arm_live_orders_under_pytest(monkeypatch):
    monkeypatch.setenv("LIVE_ORDERS_ENABLED", "true")
    monkeypatch.setenv("LIVE_ORDERS_CONFIRM", "true")
    monkeypatch.setenv("MODE", "live")
    monkeypatch.setenv("LIVE_ORDERS", "true")
    reset_settings_cache()
    settings = get_settings()
    assert settings.mode == "live"
    assert settings.live_orders is False
    assert settings.live_orders_enabled is False
    assert settings.live_orders_confirm is False
    assert live_orders_allowed() is False
