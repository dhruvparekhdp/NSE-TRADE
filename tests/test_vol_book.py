"""V9-4: the paper hedge decision cannot import an order path."""

from __future__ import annotations

import ast
from pathlib import Path

from engine.vol_book import plan_hedge

ROOT = Path(__file__).resolve().parents[1]


def test_disabled_book_never_hedges():
    assert plan_hedge(enabled=False, net_delta=500, lot=75) == {"action": "off", "lots": 0}


def test_band_and_whole_lots():
    assert plan_hedge(enabled=True, net_delta=5, lot=75)["lots"] == 0
    assert plan_hedge(enabled=True, net_delta=80, lot=75) == {"action": "hedge", "lots": 1}
    assert plan_hedge(enabled=True, net_delta=-200, lot=75) == {"action": "hedge", "lots": -2}


def test_module_does_not_import_the_broker_or_the_order_manager():
    tree = ast.parse((ROOT / "engine" / "vol_book.py").read_text())
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
    banned = [name for name in imported if name.startswith(("broker", "core.orders", "engine.runner"))]
    assert banned == []
