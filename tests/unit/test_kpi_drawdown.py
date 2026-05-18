import numpy as np
import pandas as pd

from engine.kpi import compute_drawdown_kpis


def test_max_dd_on_v_shape():
    idx = pd.bdate_range("2020-01-02", periods=5)
    eq = pd.Series([100, 80, 60, 80, 100], index=idx, dtype=float)
    d = compute_drawdown_kpis(eq)
    np.testing.assert_allclose(d["max_dd"], -0.40, atol=1e-9)
    assert d["avg_dd"] < 0
    assert d["dd_duration_days"] >= 0


def test_no_drawdown_when_monotonic_up():
    idx = pd.bdate_range("2020-01-02", periods=10)
    eq = pd.Series(np.linspace(100, 200, 10), index=idx)
    d = compute_drawdown_kpis(eq)
    assert d["max_dd"] == 0
    assert d["avg_dd"] == 0
    assert d["dd_duration_days"] == 0
