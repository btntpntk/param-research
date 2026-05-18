from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

import pandas as pd


class PriceFetchError(Exception):
    """Raised by a Fetcher when a single ticker cannot be fetched."""


Fetcher = Callable[[str], pd.DataFrame]


@dataclass(frozen=True)
class TickerStatus:
    last_fetched: datetime | None
    rows: int
    error: str | None


def _now() -> datetime:
    return datetime.now(timezone.utc)  # noqa: UP017


class PriceStore:
    """In-memory cache of {ticker: DataFrame} with lazy fetch."""

    def __init__(self, fetch: Fetcher):
        self._fetch = fetch
        self._frames: dict[str, pd.DataFrame] = {}
        self._status: dict[str, TickerStatus] = {}

    def get(self, ticker: str) -> pd.DataFrame:
        if ticker not in self._frames:
            self._frames[ticker] = self._fetch(ticker)
            self._status[ticker] = TickerStatus(
                last_fetched=_now(),
                rows=len(self._frames[ticker]),
                error=None,
            )
        return self._frames[ticker]

    def refresh_all(self, tickers: list[str]) -> dict[str, pd.DataFrame]:
        """Force-refetch each ticker. Returns successfully-fetched ones."""
        out: dict[str, pd.DataFrame] = {}
        for t in tickers:
            try:
                df = self._fetch(t)
                self._frames[t] = df
                self._status[t] = TickerStatus(_now(), len(df), None)
                out[t] = df
            except PriceFetchError as exc:
                self._status[t] = TickerStatus(_now(), 0, str(exc))
        return out

    def snapshot(self) -> dict[str, pd.DataFrame]:
        """Shallow copy of current cache — used by ProcessPool initializer."""
        return dict(self._frames)

    def status(self) -> dict[str, TickerStatus]:
        return dict(self._status)
