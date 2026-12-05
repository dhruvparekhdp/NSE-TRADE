"""Single choke point for Angel place, modify, and cancel (plan A8 / A15).

Live sends stay impossible unless both confirmation flags are on and the
existing mode=live / live_orders gate is on. Paper, shadow, and pytest never
satisfy that. Defaults stay off.
"""

from __future__ import annotations

from typing import Any

from broker.errors import Rejected
from config.settings import get_settings

ENV_ENABLED = "LIVE_ORDERS_ENABLED"
ENV_CONFIRM = "LIVE_ORDERS_CONFIRM"


def flags_allow_live(*, enabled: bool, confirmed: bool, mode: str, live_orders: bool) -> bool:
    """Pure rule: both new flags, plus the plan A15 dual gate."""
    return bool(enabled) and bool(confirmed) and mode == "live" and bool(live_orders)


def live_orders_allowed() -> bool:
    """False unless every flag is on. Pytest forces the bools off."""
    settings = get_settings()
    return flags_allow_live(
        enabled=bool(getattr(settings, "live_orders_enabled", False)),
        confirmed=bool(getattr(settings, "live_orders_confirm", False)),
        mode=str(settings.mode),
        live_orders=bool(settings.live_orders),
    )


def assert_live_orders_allowed() -> None:
    """Raise before any SmartAPI order method."""
    if not live_orders_allowed():
        raise Rejected(
            "live orders disabled (need LIVE_ORDERS_ENABLED=true and LIVE_ORDERS_CONFIRM=true,"
            " plus mode=live and live_orders=true)"
        )


def startup_banner(settings: Any | None = None) -> str:
    """One line for process start. Live stays OFF unless the guard would pass."""
    settings = settings if settings is not None else get_settings()
    live = "ON" if live_orders_allowed() else "OFF"
    return f"nse-engine mode={settings.mode} live={live}"
