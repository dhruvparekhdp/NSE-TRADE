"""A14.2: the backup is a real SQLite copy and old files are deleted."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from engine.backup import backup_sqlite

IST = ZoneInfo("Asia/Kolkata")


def test_backup_copies_rows_and_drops_files_older_than_30_days(tmp_path):
    src = tmp_path / "engine.db"
    conn = sqlite3.connect(src)
    conn.execute("CREATE TABLE t (id INTEGER)")
    conn.execute("INSERT INTO t VALUES (7)")
    conn.commit()
    conn.close()
    dest_dir = tmp_path / "backups"
    dest_dir.mkdir()
    stale = dest_dir / "engine-20200101.db"
    stale.write_bytes(b"old")
    now = datetime(2026, 12, 5, 18, 30, tzinfo=IST)
    now_ms = int(now.timestamp() * 1000)
    path = backup_sqlite(src, dest_dir, now_ms=now_ms, keep_days=30)
    assert path.name == "engine-20261205.db"
    assert not stale.exists()
    copied = sqlite3.connect(path)
    assert copied.execute("SELECT id FROM t").fetchone()[0] == 7
    copied.close()
