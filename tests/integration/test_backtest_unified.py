import json
from pathlib import Path

import pytest

from engine.backtest import BacktestMode, BacktestResponse, run_backtest
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


def test_dispatch_per_symbol(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    r = run_backtest(
        s, params={}, prices=sample_prices, registry=reg, mode=BacktestMode.PER_SYMBOL
    )
    assert isinstance(r, BacktestResponse)
    assert r.mode == BacktestMode.PER_SYMBOL
    assert r.per_symbol is not None


def test_dispatch_portfolio(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    r = run_backtest(
        s, params={}, prices=sample_prices, registry=reg, mode=BacktestMode.PORTFOLIO
    )
    assert r.mode == BacktestMode.PORTFOLIO
    assert r.per_symbol is None
