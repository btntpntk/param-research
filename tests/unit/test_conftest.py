from pathlib import Path

import pandas as pd


def test_tmp_workspace_fixture_creates_subdirs(tmp_workspace: Path):
    assert (tmp_workspace / "strategies").is_dir()
    assert (tmp_workspace / "indicators").is_dir()
    assert (tmp_workspace / "runs").is_dir()


def test_sample_prices_fixture_has_three_tickers(sample_prices: dict[str, pd.DataFrame]):
    assert set(sample_prices.keys()) == {"AAA.BK", "BBB.BK", "CCC.BK"}
    for df in sample_prices.values():
        assert {"open", "high", "low", "close", "volume"}.issubset(df.columns)
        assert len(df) >= 250
        assert df.index.is_monotonic_increasing
