from __future__ import annotations

import pandas as pd
import requests_cache
import yfinance as yf  # type: ignore[import-untyped]

from engine.data.fetch import PriceFetchError

_COLUMN_MAP = {"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"}


class YahooFetcher:
    """Adapter that calls yfinance.Ticker(...).history(...) with our cached session."""

    def __init__(self, session: requests_cache.CachedSession, period: str = "max"):
        self._session = session
        self._period = period

    def __call__(self, ticker: str) -> pd.DataFrame:
        try:
            t = yf.Ticker(ticker, session=self._session)
            df: pd.DataFrame = t.history(period=self._period, auto_adjust=True)
        except Exception as exc:
            raise PriceFetchError(f"{ticker}: {exc}") from exc

        if df.empty:
            raise PriceFetchError(f"{ticker}: empty response from yfinance")

        df = df.rename(columns=_COLUMN_MAP)[list(_COLUMN_MAP.values())]
        df.index = pd.DatetimeIndex(df.index).tz_localize(None)
        df.index.name = "date"
        return df
