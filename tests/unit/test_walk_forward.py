import pandas as pd

from engine.optimizer.walk_forward import WalkForwardSpec, build_windows


def test_no_walk_forward_returns_single_full_window():
    idx = pd.bdate_range("2020-01-02", periods=252 * 5)
    wins = build_windows(idx, WalkForwardSpec(enabled=False))
    assert len(wins) == 1
    assert wins[0].label == "full"
    assert wins[0].test_start == idx[0]
    assert wins[0].test_end == idx[-1]


def test_walk_forward_rolling_windows():
    idx = pd.bdate_range("2020-01-02", periods=252 * 5)
    wins = build_windows(
        idx,
        WalkForwardSpec(
            enabled=True,
            train_years=3,
            test_years=1,
            step_months=6,
        ),
    )
    assert len(wins) >= 2
    for w in wins:
        assert w.train_start < w.train_end
        assert w.test_start >= w.train_end
        assert w.test_start < w.test_end
    assert any(w.label.startswith("train_0") for w in wins) is False
    assert wins[0].label == "test_0"


def test_walk_forward_skips_when_history_too_short():
    idx = pd.bdate_range("2020-01-02", periods=252)  # 1 year only
    wins = build_windows(
        idx,
        WalkForwardSpec(
            enabled=True,
            train_years=3,
            test_years=1,
            step_months=6,
        ),
    )
    assert wins == []
