"""Nightly SQLite backup (plan A14.2).

The file lands under the engine data directory, not the process home, so a
test and a container do not write outside DATA_DIR. Names use the IST date.
Copies older than ``keep_days`` are removed. The lake tar in A14.2 is still
the owner's disk job; this function is the database half, which the stub
runner never wrote.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def backup_sqlite(src: Path, dest_dir: Path, *, now_ms: int, keep_days: int = 30) -> Path:
    """Copy ``src`` with the SQLite backup API and drop expired copies."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    day = datetime.fromtimestamp(now_ms / 1000, IST).date()
    dest = dest_dir / f"engine-{day.strftime('%Y%m%d')}.db"
    source = sqlite3.connect(src)
    try:
        target = sqlite3.connect(dest)
        try:
            source.backup(target)
        finally:
            target.close()
    finally:
        source.close()
    cutoff = day - timedelta(days=keep_days)
    for old in dest_dir.glob("engine-*.db"):
        stamp = old.stem.removeprefix("engine-")
        try:
            old_day = datetime.strptime(stamp, "%Y%m%d").date()
        except ValueError:
            continue
        if old_day < cutoff:
            old.unlink()
    return dest
