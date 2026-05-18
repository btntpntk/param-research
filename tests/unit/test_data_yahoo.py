from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from engine.data.fetch import PriceFetchError
from engine.data.yahoo import YahooFetcher


def _yahoo_frame() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=5)
    return pd.DataFrame(
        {
            "Open": [10, 11, 12, 13, 14],
            "High": [11, 12, 13, 14, 15],
            "Low": [9, 10, 11, 12, 13],
            "Close": [10.5, 11.5, 12.5, 13.5, 14.5],
            "Volume": [100, 200, 300, 400, 500],
        },
        index=idx,
    )


def test_normalizes_columns_to_lowercase():
    with patch("engine.data.yahoo.yf") as mock_yf:
        ticker_mock = MagicMock()
        ticker_mock.history.return_value = _yahoo_frame()
        mock_yf.Ticker.return_value = ticker_mock
        f = YahooFetcher(session=MagicMock())
        df = f("PTT.BK")
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]


def test_raises_PriceFetchError_on_empty_response():
    with patch("engine.data.yahoo.yf") as mock_yf:
        ticker_mock = MagicMock()
        ticker_mock.history.return_value = pd.DataFrame()
        mock_yf.Ticker.return_value = ticker_mock
        f = YahooFetcher(session=MagicMock())
        with pytest.raises(PriceFetchError, match="empty"):
            f("BAD.BK")


def test_raises_PriceFetchError_on_yfinance_exception():
    with patch("engine.data.yahoo.yf") as mock_yf:
        ticker_mock = MagicMock()
        ticker_mock.history.side_effect = RuntimeError("network down")
        mock_yf.Ticker.return_value = ticker_mock
        f = YahooFetcher(session=MagicMock())
        with pytest.raises(PriceFetchError, match="network down"):
            f("X.BK")
