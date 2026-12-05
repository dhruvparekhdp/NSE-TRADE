"""Index option maths shared by the lab and a future paper vol book (PLAN_V9 V9-1).

Premiums are a model (Black-Scholes), not a quote. Nothing here places an order.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


@dataclass(frozen=True)
class Greeks:
    delta: float
    gamma: float
    theta_per_day: float
    vega_per_vol_point: float


def _intrinsic(spot: float, strike: float, *, call: bool) -> float:
    return max(0.0, spot - strike) if call else max(0.0, strike - spot)


def bs_price(spot: float, strike: float, t_years: float, iv: float, rate: float, *, call: bool) -> float:
    """Black-Scholes premium. `iv` and `rate` are decimals (0.14 = 14%). `t_years` is ACT/365."""
    if t_years <= 0 or iv <= 0:
        return _intrinsic(spot, strike, call=call)
    sqrt_t = math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (rate + 0.5 * iv * iv) * t_years) / (iv * sqrt_t)
    d2 = d1 - iv * sqrt_t
    discount = math.exp(-rate * t_years)
    if call:
        return spot * _norm_cdf(d1) - strike * discount * _norm_cdf(d2)
    return strike * discount * _norm_cdf(-d2) - spot * _norm_cdf(-d1)


def bs_greeks(spot: float, strike: float, t_years: float, iv: float, rate: float, *, call: bool) -> Greeks:
    """Delta, gamma, theta per calendar day, vega per 1 volatility point (0.01)."""
    if t_years <= 0 or iv <= 0 or spot <= 0:
        intrinsic_delta = 1.0 if call and spot > strike else (-1.0 if (not call and spot < strike) else 0.0)
        return Greeks(intrinsic_delta, 0.0, 0.0, 0.0)
    sqrt_t = math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (rate + 0.5 * iv * iv) * t_years) / (iv * sqrt_t)
    d2 = d1 - iv * sqrt_t
    pdf = _norm_pdf(d1)
    discount = math.exp(-rate * t_years)
    delta = _norm_cdf(d1) if call else _norm_cdf(d1) - 1.0
    gamma = pdf / (spot * iv * sqrt_t)
    vega_per_point = spot * pdf * sqrt_t / 100.0
    if call:
        theta_year = -(spot * pdf * iv) / (2.0 * sqrt_t) - rate * strike * discount * _norm_cdf(d2)
    else:
        theta_year = -(spot * pdf * iv) / (2.0 * sqrt_t) + rate * strike * discount * _norm_cdf(-d2)
    return Greeks(delta, gamma, theta_year / 365.0, vega_per_point)


def implied_vol(
    price: float,
    spot: float,
    strike: float,
    t_years: float,
    rate: float,
    *,
    call: bool,
    tol: float = 1e-6,
) -> float:
    """Invert Black-Scholes by bisection. Raises ValueError if the price is below intrinsic."""
    low, high = 1e-6, 5.0
    if price < _intrinsic(spot, strike, call=call) - 1e-8:
        raise ValueError("price below intrinsic")
    for _ in range(80):
        mid = 0.5 * (low + high)
        value = bs_price(spot, strike, t_years, mid, rate, call=call)
        if abs(value - price) < tol:
            return mid
        if value > price:
            high = mid
        else:
            low = mid
    return 0.5 * (low + high)


def round_premium(px: float, tick: float = 0.05) -> float:
    """NFO premium tick. Half away from zero, not banker's rounding."""
    quantum = Decimal(str(tick))
    steps = (Decimal(str(px)) / quantum).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return float(steps * quantum)


def lot_size(master_row: dict) -> int:
    """Lot size comes from the scrip master. Never a constant in strategy code."""
    raw = master_row.get("lotsize", master_row.get("lot_size"))
    if raw is None:
        raise KeyError("lotsize")
    return int(float(raw))


def _trading(day: date, is_trading_day) -> bool:
    return bool(is_trading_day(day))


def _shift_expiry_back(tuesday: date, is_trading_day) -> date:
    cur = tuesday
    while not _trading(cur, is_trading_day):
        cur -= timedelta(days=1)
    return cur


def next_weekly_expiry(day: date, is_trading_day) -> date:
    """Next Nifty weekly expiry on or after `day`. Tuesday, or the previous session if that Tuesday is shut."""
    tuesday = day + timedelta(days=(1 - day.weekday()) % 7)
    if tuesday < day:
        tuesday += timedelta(days=7)
    for _ in range(10):
        expiry = _shift_expiry_back(tuesday, is_trading_day)
        if expiry >= day:
            return expiry
        tuesday += timedelta(days=7)
    raise RuntimeError("no weekly expiry")


def next_monthly_expiry(day: date, is_trading_day) -> date:
    """Bank Nifty monthly: last Tuesday, shifted back off a holiday."""
    year, month = day.year, day.month
    for _ in range(18):
        if month == 12:
            probe = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            probe = date(year, month + 1, 1) - timedelta(days=1)
        while probe.weekday() != 1:
            probe -= timedelta(days=1)
        expiry = _shift_expiry_back(probe, is_trading_day)
        if expiry >= day:
            return expiry
        month += 1
        if month == 13:
            year, month = year + 1, 1
    raise RuntimeError("no monthly expiry")


def next_expiry(index: str, day: date, is_trading_day) -> date:
    """Fallback expiry when the NFO scrip master is not loaded (V9-1)."""
    key = index.upper().replace(" ", "")
    if key in {"BANKNIFTY", "NIFTYBANK"}:
        return next_monthly_expiry(day, is_trading_day)
    return next_weekly_expiry(day, is_trading_day)
