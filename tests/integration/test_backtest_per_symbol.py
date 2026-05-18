import json
from pathlib import Path

import numpy as np
import pytest

from engine.backtest.per_symbol import run_per_symbol
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


def test_buy_hold_matches_close_ratio(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    out = run_per_symbol(s, params={}, prices=sample_prices, registry=reg)
    # buy-and-hold per symbol should approximately equal (close[-1]/close[0] - 1) minus fees
    for ticker, df in sample_prices.items():
        expected = df["close"].iloc[-1] / df["close"].iloc[0] - 1
        actual = out.per_symbol[ticker]["total_return"]
        assert abs(actual - expected) < 0.05  # fees + slippage tolerance


def test_run_returns_aggregate_and_per_symbol(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    out = run_per_symbol(s, params={}, prices=sample_prices, registry=reg)
    assert set(out.per_symbol.keys()) == set(sample_prices.keys())
    # NOTE: out.aggregate will be empty in T34; T35 fills it. Just check key presence:
    assert isinstance(out.aggregate, dict)
    assert isinstance(out.equity_curve.index[0], type(sample_prices["AAA.BK"].index[0]))


def test_ma_cross_runs_without_error(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    out = run_per_symbol(s, params={"fast": 5, "slow": 20}, prices=sample_prices, registry=reg)
    assert set(out.per_symbol.keys()) == set(sample_prices.keys())
    for kpis in out.per_symbol.values():
        assert isinstance(kpis["sharpe"], float) or np.isnan(kpis["sharpe"])
