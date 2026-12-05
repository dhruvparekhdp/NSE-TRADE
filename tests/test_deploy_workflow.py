"""deploy.yml must parse and must not SSH until the owner opts in."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ssh_step_is_opt_in_and_market_hours_stay():
    text = (ROOT / ".github" / "workflows" / "deploy.yml").read_text()
    assert "market_hours_guard" in text
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("if:"):
            assert "secrets." not in stripped
    assert "vars.ALLOW_SSH_DEPLOY == 'true'" in text
    assert "git pull --ff-only" in text
