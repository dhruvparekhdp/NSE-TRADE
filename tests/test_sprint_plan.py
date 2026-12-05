"""The sprint plan names every open ticket and does not smuggle a stopgap script."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sprint_plan_covers_the_open_tickets_and_stops_before_live_orders():
    text = (ROOT / "docs" / "SPRINTS.md").read_text()
    for token in ("S1", "S12", "V7", "C6", "C7", "C8", "C10", "ALLOW_SSH_DEPLOY"):
        assert token in text
    assert "written yes" in text
    assert not (ROOT / "scripts" / "stopgap" / "set_mpin.py").exists()


def test_c8_trials_are_written_and_not_marked_run():
    text = (ROOT / "docs" / "PREREG_C8.md").read_text()
    assert "T_C8_A_COST_FLOOR" in text
    assert "T_C8_B_TREND_GATE" in text
    assert "not run" in text.lower() or "not been executed" in text
