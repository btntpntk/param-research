from __future__ import annotations

from engine.data.fetch import PriceStore
from engine.data.status import StatusSummary, summarize
from engine.storage.paths import Paths


class DataService:
    def __init__(self, paths: Paths, store: PriceStore, tickers: list[str]):
        self._paths = paths
        self.store = store
        self._tickers = list(tickers)

    @property
    def tickers(self) -> list[str]:
        return list(self._tickers)

    def warm_all(self) -> None:
        self.store.refresh_all(self._tickers)

    def refresh(self) -> None:
        self.store.refresh_all(self._tickers)

    def status(self) -> StatusSummary:
        return summarize(self.store.status(), self._tickers)
