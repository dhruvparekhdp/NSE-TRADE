"""C5: diagnostic path R. Not a ledger trial."""

from __future__ import annotations

from core.exits import ExitRules
from core.types import Bar, Signal
from lab.diagnostics import diagnose_with_mirror


def _bar(minute: int, open_: float, high: float, low: float, close: float) -> Bar:
    return Bar(ts_ms=minute * 60_000, open=open_, high=high, low=low, close=close, volume=1, source="fixture")


def test_mfe_mae_horizon_and_mirror_stop():
    bars = [_bar(i, 100, 100, 100, 100) for i in range(16)]
    bars[0] = _bar(0, 100, 101, 99, 100)
    bars[15] = _bar(15, 100, 104, 100, 104)
    signal = Signal(
        ts_ms=0,
        symbol="SBIN",
        side=1,
        entry_ref=100,
        stop=98,
        target=110,
        time_exit_ms=None,
        features={"why": "orb_break"},
        strategy="S1_orb",
        book="A",
    )
    # No stop/target hit inside this path; square-off is not set, so the path stays open.
    out = diagnose_with_mirror(signal, bars, ExitRules(product="MIS", max_sessions=10_000, trail_atr_mult=0))
    pick = out["pick"]
    assert pick["label"] == "diagnostic"
    assert pick["features"]["why"] == "orb_break"
    # Risk is 2 points. High 104 is +2R. Low 99 is -0.5R.
    assert pick["mfe_r"] == 2.0
    assert pick["mae_r"] == -0.5
    assert pick["r_15m"] == 2.0
    assert pick["r_30m"] is None
    assert pick["r_60m"] is None
    # Mirror stop is 102 (same 2-point distance). Bar 0 high 101 does not stop it.
    # Bar 15 high 104 does stop a short whose stop is 102.
    mirror = out["mirror"]
    assert mirror["exit_reason"] == "stop"
    assert mirror["managed_r"] < 0


def test_managed_stop_and_cost():
    bars = [
        _bar(0, 100, 100, 100, 100),
        _bar(1, 100, 100, 97, 97),
    ]
    signal = Signal(
        ts_ms=0,
        symbol="SBIN",
        side=1,
        entry_ref=100,
        stop=98,
        target=None,
        time_exit_ms=None,
        strategy="S1_orb",
        book="A",
    )
    out = diagnose_with_mirror(signal, bars, ExitRules(product="MIS", slippage_pct=0, stop_extra_slip_pct=0))
    assert out["pick"]["exit_reason"] == "stop"
    assert out["pick"]["managed_r"] == -1.0
    net = diagnose_with_mirror(
        signal, bars, ExitRules(product="MIS", slippage_pct=0, stop_extra_slip_pct=0), cost_r=0.2
    )
    assert net["pick"]["managed_net_r"] == -1.2
