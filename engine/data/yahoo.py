from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf  # type: ignore[import-untyped]

from engine.data.fetch import PriceFetchError

_COLUMN_MAP = {"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"}
_OHLC = ("open", "high", "low", "close")


class YahooFetcher:
    """Adapter around yfinance.Ticker(...).history(...).

    yfinance ≥ 0.2.40 uses curl_cffi internally to bypass Yahoo's TLS
    fingerprinting. curl_cffi is incompatible with requests-cache
    (different Session API), so we let yfinance manage its own HTTP
    layer. Disk-backed HTTP caching from the original spec is dropped;
    PriceStore's in-memory cache + yfinance's own retry logic are
    sufficient for SET100-scale workloads.
    """

    def __init__(self, period: str = "max") -> None:
        self._period = period

    def __call__(self, ticker: str) -> pd.DataFrame:
        try:
            t = yf.Ticker(ticker)
            df: pd.DataFrame = t.history(period=self._period, auto_adjust=True)
        except Exception as exc:
            raise PriceFetchError(f"{ticker}: {exc}") from exc

        if df.empty:
            raise PriceFetchError(f"{ticker}: empty response from yfinance")

        df = df.rename(columns=_COLUMN_MAP)[list(_COLUMN_MAP.values())]
        df.index = pd.DatetimeIndex(df.index).tz_localize(None)
        df.index.name = "date"

        # yfinance occasionally returns 0 for OHLC on bars where Yahoo's
        # adjustment was inconsistent (e.g. some splits / spinoffs). 0 is not
        # a real price — treat it as missing, forward-fill from prior valid
        # data so indicator series stay aligned with the date index.
        df[list(_OHLC)] = df[list(_OHLC)].replace(0, np.nan).ffill().bfill()
        return df
