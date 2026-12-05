"""Why a signal fired and how price moved after it (CURSOR_NEXT C5).

This is a diagnostic, not a research trial. Results that count still go through
``lab/evaluate.py`` and the ledger (plan rule 6). The managed path uses the
same ``step_exits`` as the backtest so the R is not a second exit rule.
"""

from __future__ import annotations

from typing import Any

from core.exits import ExitRules, Position, step_exits
from core.types import Bar, Signal


def _r(side: int, entry: float, stop: float, price: float) -> float:
    risk = abs(entry - stop)
    if risk <= 0:
        return 0.0
    return side * (price - entry) / risk


def _mirror(signal: Signal) -> Signal:
    """Opposite side, same stop distance, same target distance (C5)."""
    dist_stop = signal.entry_ref - signal.stop
    target = None
    if signal.target is not None:
        dist_tgt = signal.target - signal.entry_ref
        target = signal.entry_ref - dist_tgt
    return Signal(
        ts_ms=signal.ts_ms,
        symbol=signal.symbol,
        side=-signal.side,  # type: ignore[arg-type]
        entry_ref=signal.entry_ref,
        stop=signal.entry_ref + dist_stop,
        target=target,
        time_exit_ms=signal.time_exit_ms,
        features=dict(signal.features),
        strategy=signal.strategy,
        book=signal.book,
        role="mirror",
    )


def diagnose_path(
    signal: Signal,
    bars: list[Bar],
    rules: ExitRules | None = None,
    *,
    cost_r: float = 0.0,
) -> dict[str, Any]:
    """MFE/MAE and horizon R from the first bar's open. Labelled diagnostic.

    Horizons assume one bar per minute (Book A). A shorter path omits the
    horizon rather than inventing a price.
    """
    rules = rules or ExitRules(product="MIS", max_sessions=10_000)
    if not bars:
        return {"status": "no_bars", "label": "diagnostic"}
    entry = bars[0].open
    stop = signal.stop
    side = signal.side
    mfe = max(_r(side, entry, stop, bar.high if side > 0 else bar.low) for bar in bars)
    mae = min(_r(side, entry, stop, bar.low if side > 0 else bar.high) for bar in bars)
    horizons: dict[str, float | None] = {}
    for minutes in (15, 30, 60):
        if len(bars) > minutes:
            horizons[f"r_{minutes}m"] = _r(side, entry, stop, bars[minutes].close)
        else:
            horizons[f"r_{minutes}m"] = None
    pos = Position(
        symbol=signal.symbol,
        strategy=signal.strategy,
        book=signal.book,
        side=side,
        qty=1,
        entry_ms=bars[0].ts_ms,
        entry_price=entry,
        stop_init=stop,
        stop=stop,
        risk_inr=abs(entry - stop),
        target=signal.target,
    )
    managed_r = None
    reason = "open"
    exit_price = None
    for bar in bars[1:]:
        pos, event = step_exits(pos, bar, rules)
        if event is not None:
            managed_r = _r(side, entry, stop, event.price)
            reason = event.reason
            exit_price = event.price
            break
    net = None if managed_r is None else managed_r - cost_r
    return {
        "status": "diagnostic",
        "label": "diagnostic",
        "entry": entry,
        "mfe_r": mfe,
        "mae_r": mae,
        "managed_r": managed_r,
        "managed_net_r": net,
        "exit_reason": reason,
        "exit_price": exit_price,
        "features": dict(signal.features),
        **horizons,
    }


def diagnose_with_mirror(
    signal: Signal,
    bars: list[Bar],
    rules: ExitRules | None = None,
    *,
    cost_r: float = 0.0,
) -> dict[str, Any]:
    """Pick path plus the opposite-side mirror on the same bars."""
    return {
        "pick": diagnose_path(signal, bars, rules, cost_r=cost_r),
        "mirror": diagnose_path(_mirror(signal), bars, rules, cost_r=cost_r),
    }
