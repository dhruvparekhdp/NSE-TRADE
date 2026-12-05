"""V9-1 / V9-2: Black-Scholes, expiry shift, and one hand-worked F&O charge."""

from __future__ import annotations

from datetime import date

import pytest

from core.costs import fo_costs
from core.options import bs_greeks, bs_price, implied_vol, lot_size, next_expiry, round_premium


def test_put_call_parity_and_delta_matches_the_slope():
    spot, strike, t_years, rate, iv = 100.0, 100.0, 1.0, 0.05, 0.20
    import math

    call = bs_price(spot, strike, t_years, iv, rate, call=True)
    put = bs_price(spot, strike, t_years, iv, rate, call=False)
    forward_gap = spot - strike * math.exp(-rate * t_years)
    assert call - put == pytest.approx(forward_gap, abs=1e-9)
    assert call == pytest.approx(10.450583572185565, rel=1e-9)
    assert put == pytest.approx(5.573526022256971, rel=1e-9)
    greeks = bs_greeks(spot, strike, t_years, iv, rate, call=True)
    eps = 1e-4
    slope = (
        bs_price(spot + eps, strike, t_years, iv, rate, call=True)
        - bs_price(spot - eps, strike, t_years, iv, rate, call=True)
    ) / (2 * eps)
    assert greeks.delta == pytest.approx(slope, abs=1e-4)
    assert greeks.vega_per_vol_point > 0
    assert greeks.theta_per_day < 0


def test_iv_round_trip_and_nifty_example():
    spot, strike, t_years, rate, iv = 25_000.0, 25_000.0, 7 / 365, 0.06, 0.14
    premium = bs_price(spot, strike, t_years, iv, rate, call=True)
    assert premium == pytest.approx(207.97, abs=0.05)
    assert implied_vol(premium, spot, strike, t_years, rate, call=True) == pytest.approx(iv, abs=1e-6)
    assert bs_greeks(spot, strike, t_years, iv, rate, call=True).delta == pytest.approx(0.5275, abs=1e-3)


def test_premium_tick_and_lot_from_the_master():
    assert round_premium(10.024) == pytest.approx(10.00)
    assert round_premium(10.025) == pytest.approx(10.05)
    assert lot_size({"lotsize": "75"}) == 75
    with pytest.raises(KeyError):
        lot_size({})


def test_weekly_expiry_moves_off_the_mahavir_jayanti_tuesday():
    def is_trading(day: date) -> bool:
        if day.weekday() >= 5:
            return False
        return day != date(2026, 3, 31)

    assert next_expiry("NIFTY", date(2026, 3, 25), is_trading) == date(2026, 3, 30)
    assert next_expiry("NIFTY", date(2026, 3, 30), is_trading) == date(2026, 3, 30)
    assert next_expiry("BANKNIFTY", date(2026, 3, 31), is_trading) == date(2026, 4, 28)


def test_option_sell_charge_matches_the_hand_worked_note():
    # Premium ₹10,000 sell: brok 20, STT 15, exch 3.55, sebi 0.01, stamp 0, GST 4.24.
    sell = fo_costs(-1, 10_000, "nfo_opt")
    assert sell.brokerage == 20.0
    assert sell.stt == 15.0
    assert sell.exchange == 3.55
    assert sell.sebi == 0.01
    assert sell.stamp == 0.0
    assert sell.gst == 4.24
    assert sell.total == 42.80
    buy = fo_costs(1, 10_000, "nfo_opt")
    assert buy.stt == 0.0
    assert buy.stamp == 0.30
    assert buy.total == 28.10


def test_futures_sell_stt_is_on_notional():
    sell = fo_costs(-1, 100_000, "nfo_fut")
    assert sell.stt == 50.0
    assert sell.exchange == 1.83
    assert sell.total == 75.88
