from datetime import datetime, timezone

import pandas as pd
import pytest

from engine.data.fetch import PriceFetchError, PriceStore


class FakeFetcher:
    """Test double for yfinance.download."""

    def __init__(self, frames: dict[str, pd.DataFrame], fail_for: set[str] | None = None):
        self.frames = frames
        self.fail_for = fail_for or set()
        self.calls: list[str] = []

    def __call__(self, ticker: str) -> pd.DataFrame:
        self.calls.append(ticker)
        if ticker in self.fail_for:
            raise PriceFetchError(f"yahoo error for {ticker}")
        return self.frames[ticker]


@pytest.fixture
def small_frame() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=10)
    return pd.DataFrame(
        {
            "open": [1.0] * 10,
            "high": [1.0] * 10,
            "low": [1.0] * 10,
            "close": [1.0] * 10,
            "volume": [100] * 10,
        },
        index=idx,
    )


def test_get_lazy_loads_first_call(small_frame: pd.DataFrame) -> None:
    fetch = FakeFetcher({"X.BK": small_frame})
    store = PriceStore(fetch=fetch)
    df = store.get("X.BK")
    assert df is small_frame or df.equals(small_frame)
    assert fetch.calls == ["X.BK"]


def test_get_does_not_refetch(small_frame: pd.DataFrame) -> None:
    fetch = FakeFetcher({"X.BK": small_frame})
    store = PriceStore(fetch=fetch)
    store.get("X.BK")
    store.get("X.BK")
    assert fetch.calls == ["X.BK"]


def test_refresh_all_populates_all_tickers(small_frame: pd.DataFrame) -> None:
    frames = {"A.BK": small_frame, "B.BK": small_frame, "C.BK": small_frame}
    fetch = FakeFetcher(frames)
    store = PriceStore(fetch=fetch)
    out = store.refresh_all(["A.BK", "B.BK", "C.BK"])
    assert set(out) == {"A.BK", "B.BK", "C.BK"}
    assert set(store.snapshot()) == {"A.BK", "B.BK", "C.BK"}


def test_refresh_all_continues_on_per_ticker_failure(small_frame: pd.DataFrame) -> None:
    frames = {"A.BK": small_frame, "B.BK": small_frame}
    fetch = FakeFetcher(frames, fail_for={"B.BK"})
    store = PriceStore(fetch=fetch)
    succeeded = store.refresh_all(["A.BK", "B.BK"])
    assert "A.BK" in succeeded
    assert "B.BK" not in succeeded
    assert store.status()["A.BK"].error is None
    b_error = store.status()["B.BK"].error
    assert b_error is not None and "yahoo error" in b_error


def test_status_reports_last_fetched_timestamps(
    small_frame: pd.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixed = datetime(2026, 5, 18, 10, tzinfo=timezone.utc)  # noqa: UP017
    monkeypatch.setattr("engine.data.fetch._now", lambda: fixed)
    store = PriceStore(fetch=FakeFetcher({"X.BK": small_frame}))
    store.get("X.BK")
    assert store.status()["X.BK"].last_fetched == fixed
