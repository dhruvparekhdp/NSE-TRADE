"""Calendar features: F&O expiry, MPC, budget, results proximity (PLAN_V2 V1-8).

Scheduled macro events (RBI, FOMC, Budget, elections) live in config/events.json
(PLAN_V9 V9-6 / C3). Overnight events map to the next Indian session. 2019-2024
RBI decisions in that file are marked VERIFY and are not treated as audited.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from data.calendar import Calendar, CalendarMissing, load_default_calendar, next_trading_day

IST = ZoneInfo("Asia/Kolkata")


def last_tuesday(year: int, month: int) -> date:
    if month == 12:
        d = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        d = date(year, month + 1, 1) - timedelta(days=1)
    while d.weekday() != 1:  # Tuesday
        d -= timedelta(days=1)
    return d


def fo_expiry_day(year: int, month: int, calendar: Calendar | None = None) -> date:
    """Last Tuesday of the month, moved back if a holiday/weekend."""
    cal = calendar or load_default_calendar()
    d = last_tuesday(year, month)
    while not cal.is_trading_day(d):
        d -= timedelta(days=1)
    return d


@lru_cache(maxsize=1)
def _mpc_budget(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_policy_dates(path: Path | None = None) -> dict:
    p = path or Path(__file__).resolve().parent.parent / "config" / "policy_dates.json"
    if not p.exists():
        return {"mpc": [], "budget": []}
    return _mpc_budget(str(p))


def is_mpc_day(d: date) -> bool:
    """True on an RBI decision date. events.json wins; policy_dates is the fallback."""
    try:
        rbi = set(load_event_file().get("rbi", {}).get("dates") or {})
    except (OSError, json.JSONDecodeError, KeyError):
        rbi = set()
    if rbi:
        return d.isoformat() in rbi
    return d.isoformat() in set(load_policy_dates().get("mpc") or [])


def is_budget_day(d: date) -> bool:
    try:
        dates = load_event_file().get("budget", {}).get("dates") or []
    except (OSError, json.JSONDecodeError, KeyError):
        dates = []
    if dates:
        return d.isoformat() in set(dates)
    return d.isoformat() in set(load_policy_dates().get("budget") or [])


def is_expiry_day(d: date, calendar: Calendar | None = None) -> bool:
    return d == fo_expiry_day(d.year, d.month, calendar)


def results_in_days(d: date, results_dates: set[date] | None = None) -> int | None:
    """Days until next results date, or None if unknown."""
    if not results_dates:
        return None
    future = sorted(x for x in results_dates if x >= d)
    if not future:
        return None
    return (future[0] - d).days


def signal_features(
    d: date,
    *,
    results_dates: set[date] | None = None,
    calendar: Calendar | None = None,
) -> dict:
    return {
        "results_in_days": results_in_days(d, results_dates),
        "expiry_day": is_expiry_day(d, calendar),
        "mpc_day": is_mpc_day(d),
        "budget_day": is_budget_day(d),
    }


@dataclass(frozen=True)
class ScheduledEvent:
    """One macro print, already mapped onto the Indian session that can trade it."""

    kind: str
    event_date: date
    session_date: date
    time_label: str
    decision: str | None
    ts_ms: int


def _events_path(path: Path | None = None) -> Path:
    return path or Path(__file__).resolve().parent.parent / "config" / "events.json"


@lru_cache(maxsize=4)
def load_event_file(path_str: str | None = None) -> dict:
    path = Path(path_str) if path_str else _events_path()
    return json.loads(path.read_text(encoding="utf-8"))


def _ist_ms(d: date, hhmm: str) -> int:
    hour, minute = (int(x) for x in hhmm.split(":"))
    dt = datetime(d.year, d.month, d.day, hour, minute, tzinfo=IST)
    return int(dt.timestamp() * 1000)


def _session_for(event_date: date, time_label: str, calendar: Calendar) -> tuple[date, str]:
    """Overnight prints affect the next Indian session. Day prints use that date."""
    if time_label == "overnight":
        session = next_trading_day(event_date, calendar)
        return session, "09:15"
    if calendar.is_trading_day(event_date):
        return event_date, time_label
    return next_trading_day(event_date, calendar), time_label


def _pairs(dates: object) -> list[tuple[str, str | None]]:
    if isinstance(dates, dict):
        return [(str(day), str(decision)) for day, decision in dates.items()]
    if isinstance(dates, list):
        return [(str(day), None) for day in dates]
    return []


def scheduled_events(path: Path | None = None, calendar: Calendar | None = None) -> list[ScheduledEvent]:
    """Expand events.json. A year with no holiday file is skipped (CalendarMissing)."""
    raw = load_event_file(str(path) if path else None)
    cal = calendar or load_default_calendar()
    out: list[ScheduledEvent] = []
    for kind, block in raw.items():
        if kind.startswith("_") or not isinstance(block, dict) or "dates" not in block:
            continue
        time_label = str(block.get("time") or "09:15")
        for day_s, decision in _pairs(block.get("dates")):
            event_date = date.fromisoformat(day_s)
            if event_date.year not in cal.years_loaded:
                continue
            try:
                session, clock = _session_for(event_date, time_label, cal)
            except CalendarMissing:
                continue
            clock_hhmm = clock if ":" in clock else time_label
            out.append(
                ScheduledEvent(
                    kind=kind,
                    event_date=event_date,
                    session_date=session,
                    time_label=time_label,
                    decision=decision,
                    ts_ms=_ist_ms(session, clock_hhmm),
                )
            )
    out.sort(key=lambda event: (event.ts_ms, event.kind))
    return out


def events_on(day: date, path: Path | None = None, calendar: Calendar | None = None) -> list[ScheduledEvent]:
    """Events whose Indian session is `day` (no lookahead past that session)."""
    return [e for e in scheduled_events(path, calendar) if e.session_date == day]


def next_event(after_ms: int, path: Path | None = None, calendar: Calendar | None = None) -> ScheduledEvent | None:
    """Next scheduled event at or after `after_ms` (UTC epoch ms)."""
    for event in scheduled_events(path, calendar):
        if event.ts_ms >= after_ms:
            return event
    return None
