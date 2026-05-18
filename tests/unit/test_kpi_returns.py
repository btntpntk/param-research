import numpy as np
import pandas as pd
import pytest

from engine.kpi import compute_return_kpis, compute_risk_adjusted_kpis


@pytest.fixture
def flat_equity() -> pd.Series:
    idx = pd.bdate_range("2020-01-02", periods=252)
    return pd.Series(1_000_000.0, index=idx)


@pytest.fixture
def linear_equity() -> pd.Series:
    idx = pd.bdate_range("2020-01-02", periods=252)
    return pd.Series(np.linspace(1_000_000, 1_100_000, 252), index=idx)


def test_total_return_on_linear(linear_equity):
    kpi = compute_return_kpis(linear_equity)
    np.testing.assert_allclose(kpi["total_return"], 0.10, atol=1e-9)


def test_cagr_on_linear_close_to_10pct(linear_equity):
    kpi = compute_return_kpis(linear_equity)
    assert 0.100 < kpi["cagr"] < 0.105


def test_annualized_return_matches_cagr(linear_equity):
    kpi = compute_return_kpis(linear_equity)
    np.testing.assert_allclose(kpi["annualized_return"], kpi["cagr"], atol=1e-9)


def test_flat_equity_zero_returns(flat_equity):
    kpi = compute_return_kpis(flat_equity)
    assert kpi["total_return"] == 0.0
    assert kpi["cagr"] == 0.0


def test_sharpe_constant_returns_undefined_yields_nan(flat_equity):
    kpi = compute_risk_adjusted_kpis(flat_equity)
    assert np.isnan(kpi["sharpe"])
    assert np.isnan(kpi["sortino"])


def test_sharpe_positive_when_returns_positive(linear_equity):
    kpi = compute_risk_adjusted_kpis(linear_equity)
    assert kpi["sharpe"] > 0


def test_calmar_uses_max_drawdown(linear_equity):
    # Linear ascending equity → no drawdown → Calmar is +inf or NaN per design
    kpi = compute_risk_adjusted_kpis(linear_equity)
    assert np.isinf(kpi["calmar"]) or np.isnan(kpi["calmar"])
