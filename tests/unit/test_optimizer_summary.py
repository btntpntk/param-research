import pandas as pd

from engine.optimizer.summary import best_combo


def test_best_combo_picks_highest_sharpe():
    df = pd.DataFrame(
        [
            {"combo_id": 0, "param_fast": 5, "param_slow": 20, "window": "full", "kpi_sharpe": 0.5},
            {"combo_id": 1, "param_fast": 6, "param_slow": 20, "window": "full", "kpi_sharpe": 1.5},
            {"combo_id": 2, "param_fast": 7, "param_slow": 20, "window": "full", "kpi_sharpe": 1.0},
        ]
    )
    out = best_combo(df, metric="sharpe", window="full")
    assert out["combo_id"] == 1
    assert out["params"] == {"fast": 6, "slow": 20}


def test_best_combo_picks_lowest_max_dd():
    df = pd.DataFrame(
        [
            {"combo_id": 0, "param_x": 1, "window": "full", "kpi_max_dd": -0.30},
            {"combo_id": 1, "param_x": 2, "window": "full", "kpi_max_dd": -0.10},
            {"combo_id": 2, "param_x": 3, "window": "full", "kpi_max_dd": -0.50},
        ]
    )
    out = best_combo(df, metric="max_dd", window="full")
    assert out["combo_id"] == 1
