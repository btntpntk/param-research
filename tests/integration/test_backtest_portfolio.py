import json
from pathlib import Path

import pytest

from engine.backtest.portfolio import run_portfolio
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


def test_portfolio_returns_aggregate_kpis(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    out = run_portfolio(
        s,
        params={"fast": 5, "slow": 20},
        prices=sample_prices,
        registry=reg,
        max_positions=2,
    )
    assert "sharpe" in out.kpis
    assert out.equity_curve.index[0] == sample_prices["AAA.BK"].index[0]


def test_portfolio_no_signal_returns_flat_equity(sample_prices, reg):
    never = {
        "name": "never",
        "universe": "SET100",
        "parameters": [],
        "entry_rules": {"op": "AND", "conditions": [{"lhs": "close", "op": "<", "rhs": -1}]},
        "exit_rules": {"op": "AND", "conditions": [{"lhs": "close", "op": "<", "rhs": -1}]},
        "execution": {
            "commission_pct": 0,
            "slippage_bps": 0,
            "fill": "next_open",
            "sizing": {"type": "pct_equity", "value": 10},
        },
    }
    s = Strategy.model_validate(never)
    out = run_portfolio(s, params={}, prices=sample_prices, registry=reg, max_positions=10)
    assert out.kpis["n_trades"] == 0
