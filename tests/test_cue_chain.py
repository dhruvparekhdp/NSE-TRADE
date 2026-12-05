"""C2: the cue chain falls through 429, timeout, and empty, and never invents a price."""

from __future__ import annotations

from data.cue_chain import first_fresh


def test_second_source_is_used_when_the_first_fails():
    def denied() -> float:
        raise TimeoutError("429")

    def ok() -> float:
        return 1.25

    read = first_fresh("USDINR", [("yahoo", denied), ("nse", ok)])
    assert read.stale is False
    assert read.source == "nse"
    assert read.value == 1.25
    assert read.error is None


def test_empty_and_total_failure_are_stale_with_no_number():
    empty = first_fresh("GIFT", [("yahoo", lambda: None), ("nse", lambda: 100.0)])
    assert empty.source == "nse" and empty.stale is False

    def down() -> float:
        raise OSError("down")

    dead = first_fresh("GIFT", [("yahoo", lambda: None), ("cnbc", down)])
    assert dead.value is None
    assert dead.stale is True
    assert dead.source is None
    assert "empty" in (dead.error or "")
    assert "OSError" in (dead.error or "")
