"""Paper delta-hedge decision for a Nifty straddle (PLAN_V9 V9-4).

This module does not import the broker or the order manager. It only says how
many futures lots would bring net delta back inside the band. Turning that
into an order is a later phase and needs the owner's written yes. The default
call is disabled.
"""

from __future__ import annotations


def plan_hedge(
    *,
    enabled: bool,
    net_delta: float,
    lot: int,
    band: float = 0.10,
) -> dict[str, int | str]:
    """Whole futures lots to flatten delta. ``lots`` is signed (sell if delta is long).

    Re-hedge when |net delta| is greater than ``band × lot`` (V9-4). Inside the
    band, do nothing. Disabled returns lots 0 even if delta is large.
    """
    if lot <= 0:
        raise ValueError("lot size comes from the scrip master and must be positive")
    if not enabled:
        return {"action": "off", "lots": 0}
    limit = band * lot
    if abs(net_delta) <= limit:
        return {"action": "inside_band", "lots": 0}
    lots = int(net_delta / lot)
    if lots == 0:
        lots = 1 if net_delta > 0 else -1
    return {"action": "hedge", "lots": lots}
