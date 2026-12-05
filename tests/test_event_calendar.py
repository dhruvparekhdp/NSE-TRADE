"""C3 / V9-6: events.json session mapping. 2019-2024 RBI rows stay VERIFY, untested as fact."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from data.calendar import next_trading_day
from data.events import events_on, is_mpc_day, next_event

IST = ZoneInfo("Asia/Kolkata")


def test_2026_rbi_dates_are_not_the_2025_list():
    """policy_dates.json used to label the 2025 MPC meetings as 2026 (C3)."""
    assert is_mpc_day(date(2026, 2, 6)) is True
    assert is_mpc_day(date(2026, 2, 7)) is False
    assert is_mpc_day(date(2026, 10, 7)) is True
    assert is_mpc_day(date(2026, 10, 1)) is False


def test_overnight_fomc_maps_to_the_next_indian_session():
    event_day = date(2026, 1, 28)
    session = next_trading_day(event_day)
    assert session > event_day
    rows = events_on(session)
    fomc = [row for row in rows if row.kind == "fomc" and row.event_date == event_day]
    assert len(fomc) == 1
    assert fomc[0].time_label == "overnight"
    assert fomc[0].session_date == session


def test_rbi_session_is_the_meeting_morning():
    rows = events_on(date(2026, 2, 6))
    rbi = [row for row in rows if row.kind == "rbi"]
    assert len(rbi) == 1
    assert rbi[0].decision == "hold"
    expected = int(datetime(2026, 2, 6, 10, 0, tzinfo=IST).timestamp() * 1000)
    assert rbi[0].ts_ms == expected


def test_next_event_is_the_first_at_or_after_the_timestamp():
    meeting = int(datetime(2026, 2, 6, 10, 0, tzinfo=IST).timestamp() * 1000)
    found = next_event(meeting - 1)
    assert found is not None
    assert found.kind == "rbi"
    assert found.event_date == date(2026, 2, 6)
    later = next_event(meeting + 1)
    assert later is not None
    assert later.ts_ms > meeting
