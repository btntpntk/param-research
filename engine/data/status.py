from __future__ import annotations

from dataclasses import dataclass

from engine.data.fetch import TickerStatus


@dataclass(frozen=True)
class StatusSummary:
    configured: int
    loaded: int
    errored: int
    unloaded: int
    tickers: dict[str, TickerStatus]


def summarize(statuses: dict[str, TickerStatus], configured: list[str]) -> StatusSummary:
    loaded = sum(1 for s in statuses.values() if s.rows > 0 and s.error is None)
    errored = sum(1 for s in statuses.values() if s.error is not None)
    unloaded = max(len(configured) - loaded - errored, 0)
    return StatusSummary(
        configured=len(configured),
        loaded=loaded,
        errored=errored,
        unloaded=unloaded,
        tickers=dict(statuses),
    )
