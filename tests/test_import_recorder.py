"""C4: recorder JSONL parses offline and keeps the price-only flag."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from scripts.import_recorder_jsonl import load_jsonl

SAMPLE = """
{"sym":"SBIN","ts":"2026-10-27T09:15:00","o":800,"h":801,"l":799,"c":800.5,"v":10,"ticks":3,"src":"angel_ws"}
{"sym":"SBIN","ts":"2026-10-27T09:15:00","o":1,"h":1,"l":1,"c":1,"v":0,"ticks":0,"src":"nse_chart_price_only"}
{"sym":"SBIN","ts":"2026-10-27T09:16:00","o":2,"h":2,"l":2,"c":2,"v":0,"ticks":0,"src":"nse_chart_price_only"}
{"sym":"TCS","ts":"2026-10-27T09:15:00+05:30","o":3000,"h":3001,"l":2999,"c":3000,"v":4,"ticks":1,"src":"angel_hist"}
"""


def test_dedupe_prefers_a_full_bar_and_marks_price_only():
    rows = load_jsonl(SAMPLE)
    assert len(rows) == 3
    sbin_open = next(row for row in rows if row["symbol"] == "SBIN" and row["close"] == 800.5)
    assert sbin_open["price_only"] is False
    assert sbin_open["volume"] == 10
    expected = int(datetime(2026, 10, 27, 9, 15, tzinfo=ZoneInfo("Asia/Kolkata")).timestamp() * 1000)
    assert sbin_open["ts_ms"] == expected
    price_only = next(row for row in rows if row["src"] == "nse_chart_price_only")
    assert price_only["price_only"] is True
    assert price_only["symbol"] == "SBIN"
    tcs = next(row for row in rows if row["symbol"] == "TCS")
    assert tcs["ts_ms"] == sbin_open["ts_ms"]
