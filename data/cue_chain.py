"""Pick the first fresh global-cue source (CURSOR_NEXT C2).

Yahoo and Stooq have both returned 429 from the server. Callers pass an
ordered list of fetchers. A 429, a timeout, an empty body, or any exception
falls through. When every source fails the result is stale and carries no
number, so the portal cannot show an old print as if it were current.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class CueRead:
    symbol: str
    value: float | None
    source: str | None
    stale: bool
    error: str | None


def first_fresh(symbol: str, fetchers: list[tuple[str, Callable[[], float | None]]]) -> CueRead:
    """Try each source once. The first numeric value wins."""
    errors: list[str] = []
    for name, fetch in fetchers:
        try:
            value = fetch()
        except Exception as exc:  # noqa: BLE001 — a dead source must not stop the chain
            errors.append(f"{name}:{type(exc).__name__}")
            continue
        if value is None:
            errors.append(f"{name}:empty")
            continue
        return CueRead(symbol=symbol, value=float(value), source=name, stale=False, error=None)
    return CueRead(
        symbol=symbol,
        value=None,
        source=None,
        stale=True,
        error=";".join(errors) if errors else "no-source",
    )
