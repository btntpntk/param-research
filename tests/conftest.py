from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def tmp_workspace(tmp_path: Path) -> Path:
    """Isolated workspace mimicking the real folder layout."""
    for sub in ("strategies", "indicators", "runs", "data"):
        (tmp_path / sub).mkdir()
    return tmp_path


@pytest.fixture
def sample_prices() -> dict[str, pd.DataFrame]:
    """Deterministic OHLCV for AAA.BK, BBB.BK, CCC.BK over 500 business days."""
    rng = np.random.default_rng(seed=42)
    dates = pd.bdate_range("2020-01-02", periods=500)
    out: dict[str, pd.DataFrame] = {}
    for i, ticker in enumerate(("AAA.BK", "BBB.BK", "CCC.BK")):
        drift = 0.0002 + 0.0001 * i
        rets = rng.normal(drift, 0.015, size=len(dates))
        close = 100 * np.exp(np.cumsum(rets))
        open_ = close * (1 + rng.normal(0, 0.001, size=len(dates)))
        high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.003, size=len(dates))))
        low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.003, size=len(dates))))
        vol = rng.integers(1_000_000, 10_000_000, size=len(dates))
        out[ticker] = pd.DataFrame(
            {"open": open_, "high": high, "low": low, "close": close, "volume": vol},
            index=dates,
        )
        out[ticker].index.name = "date"
    return out
