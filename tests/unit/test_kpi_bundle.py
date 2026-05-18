import numpy as np
import pandas as pd
import vectorbt as vbt

from engine.kpi import KPI_NAMES, compute_all_kpis


def _make_portfolio() -> vbt.Portfolio:
    idx = pd.bdate_range("2020-01-02", periods=200)
    rng = np.random.default_rng(11)
    close = pd.Series(100 + np.cumsum(rng.normal(0, 1, 200)), index=idx)
    entries = pd.Series([False] * 200, index=idx)
    exits = pd.Series([False] * 200, index=idx)
    entries.iloc[5] = True
    exits.iloc[100] = True
    return vbt.Portfolio.from_signals(close, entries, exits, freq="1D", init_cash=100_000)


def test_compute_all_returns_full_set():
    pf = _make_portfolio()
    out = compute_all_kpis(pf)
    assert set(out.keys()) == set(KPI_NAMES)


def test_no_trades_portfolio_has_zero_trade_kpis():
    idx = pd.bdate_range("2020-01-02", periods=50)
    close = pd.Series(100.0, index=idx)
    e = pd.Series([False] * 50, index=idx)
    x = pd.Series([False] * 50, index=idx)
    pf = vbt.Portfolio.from_signals(close, e, x, freq="1D", init_cash=100_000)
    out = compute_all_kpis(pf)
    assert out["n_trades"] == 0
    assert out["win_rate"] == 0
