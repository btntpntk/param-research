import numpy as np

from engine.kpi import compute_trade_kpis


def test_all_winning_trades():
    pnls = np.array([10, 20, 30, 40], dtype=float)
    k = compute_trade_kpis(pnls)
    assert k["n_trades"] == 4
    assert k["win_rate"] == 1.0
    assert k["avg_win"] == 25.0
    assert np.isnan(k["avg_loss"]) or k["avg_loss"] == 0.0
    assert k["profit_factor"] == float("inf")
    assert k["expectancy"] == 25.0


def test_all_losing_trades():
    pnls = np.array([-10, -20, -30], dtype=float)
    k = compute_trade_kpis(pnls)
    assert k["n_trades"] == 3
    assert k["win_rate"] == 0.0
    assert k["profit_factor"] == 0.0


def test_mixed_trades_profit_factor():
    pnls = np.array([10, -5, 20, -10], dtype=float)
    k = compute_trade_kpis(pnls)
    assert k["n_trades"] == 4
    np.testing.assert_allclose(k["win_rate"], 0.5)
    np.testing.assert_allclose(k["avg_win"], 15.0)
    np.testing.assert_allclose(k["avg_loss"], -7.5)
    np.testing.assert_allclose(k["profit_factor"], 30 / 15)
    np.testing.assert_allclose(k["expectancy"], 3.75)


def test_no_trades_returns_zeros():
    k = compute_trade_kpis(np.array([], dtype=float))
    assert k["n_trades"] == 0
    assert k["win_rate"] == 0
    assert k["profit_factor"] == 0
    assert k["expectancy"] == 0
