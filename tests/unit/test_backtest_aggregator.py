import numpy as np

from engine.backtest.aggregator import aggregate_per_symbol


def test_returns_mean_and_median_for_cagr():
    rows = {
        "A": {
            "cagr": 0.10,
            "total_return": 0.5,
            "annualized_return": 0.10,
            "sharpe": 1.0,
            "sortino": 1.5,
            "calmar": 0.5,
            "max_dd": -0.10,
            "avg_dd": -0.05,
            "dd_duration_days": 30,
            "win_rate": 0.55,
            "profit_factor": 1.5,
            "avg_win": 1.0,
            "avg_loss": -0.5,
            "expectancy": 0.5,
            "n_trades": 10,
        },
        "B": {
            "cagr": 0.20,
            "total_return": 1.0,
            "annualized_return": 0.20,
            "sharpe": 2.0,
            "sortino": 2.5,
            "calmar": 1.0,
            "max_dd": -0.05,
            "avg_dd": -0.02,
            "dd_duration_days": 10,
            "win_rate": 0.65,
            "profit_factor": 2.0,
            "avg_win": 2.0,
            "avg_loss": -1.0,
            "expectancy": 1.0,
            "n_trades": 20,
        },
    }
    agg = aggregate_per_symbol(rows)
    np.testing.assert_allclose(agg["cagr_mean"], 0.15)
    np.testing.assert_allclose(agg["cagr_median"], 0.15)


def test_risk_adjusted_uses_median():
    rows = {
        "A": {**_other_zero(), "sharpe": 0.5},
        "B": {**_other_zero(), "sharpe": 1.5},
        "C": {**_other_zero(), "sharpe": 5.0},  # outlier
    }
    agg = aggregate_per_symbol(rows)
    np.testing.assert_allclose(agg["sharpe"], 1.5)


def test_drawdown_uses_worst():
    rows = {
        "A": {**_other_zero(), "max_dd": -0.10, "dd_duration_days": 30},
        "B": {**_other_zero(), "max_dd": -0.25, "dd_duration_days": 60},
    }
    agg = aggregate_per_symbol(rows)
    assert agg["max_dd"] == -0.25
    assert agg["dd_duration_days"] == 60


def test_trade_stats_weighted_by_n_trades():
    rows = {
        "A": {**_other_zero(), "win_rate": 0.5, "n_trades": 10},
        "B": {**_other_zero(), "win_rate": 0.9, "n_trades": 90},
    }
    agg = aggregate_per_symbol(rows)
    np.testing.assert_allclose(agg["win_rate"], (0.5 * 10 + 0.9 * 90) / 100)


def test_n_trades_summed():
    rows = {
        "A": {**_other_zero(), "n_trades": 10},
        "B": {**_other_zero(), "n_trades": 25},
    }
    agg = aggregate_per_symbol(rows)
    assert agg["n_trades"] == 35


def _other_zero() -> dict[str, float]:
    return {
        "cagr": 0.0,
        "total_return": 0.0,
        "annualized_return": 0.0,
        "sharpe": 0.0,
        "sortino": 0.0,
        "calmar": 0.0,
        "max_dd": 0.0,
        "avg_dd": 0.0,
        "dd_duration_days": 0.0,
        "win_rate": 0.0,
        "profit_factor": 0.0,
        "avg_win": 0.0,
        "avg_loss": 0.0,
        "expectancy": 0.0,
        "n_trades": 0,
    }
