"""Load stopgap recorder JSONL into rows the lake can store (CURSOR_NEXT C4).

The recorder writes one object per minute: symbol, an IST timestamp, OHLC,
volume, tick count, and a source tag. ``nse_chart_price_only`` bars have no
volume from the exchange and must stay marked so a backtest can drop them.
This module does not call Angel.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
PRICE_ONLY = "nse_chart_price_only"


def parse_recorder_obj(obj: dict[str, Any]) -> dict[str, Any]:
    """One recorder line. Naive timestamps are IST, then stored as UTC epoch ms."""
    raw_ts = str(obj["ts"])
    if raw_ts.endswith("Z") or "+" in raw_ts[10:]:
        dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
    else:
        dt = datetime.fromisoformat(raw_ts).replace(tzinfo=IST)
    src = str(obj.get("src") or "")
    return {
        "symbol": str(obj["sym"]),
        "ts_ms": int(dt.timestamp() * 1000),
        "open": float(obj["o"]),
        "high": float(obj["h"]),
        "low": float(obj["l"]),
        "close": float(obj["c"]),
        "volume": int(obj.get("v") or 0),
        "ticks": int(obj.get("ticks") or 0),
        "src": src,
        "price_only": src == PRICE_ONLY,
    }


def load_jsonl(text: str) -> list[dict[str, Any]]:
    """Parse JSONL and dedupe on symbol + minute.

    When both a price-only bar and a fuller bar exist for the same minute,
    the fuller bar wins. Two fuller bars keep the later line.
    """
    chosen: dict[tuple[str, int], dict[str, Any]] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        row = parse_recorder_obj(json.loads(line))
        key = (row["symbol"], row["ts_ms"])
        prev = chosen.get(key)
        if prev is None:
            chosen[key] = row
        elif prev["price_only"] and not row["price_only"]:
            chosen[key] = row
        elif not row["price_only"]:
            chosen[key] = row
    return [chosen[key] for key in sorted(chosen)]
