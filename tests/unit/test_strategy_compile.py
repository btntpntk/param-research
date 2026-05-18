import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompiledStrategy, compile_strategy
from engine.strategy.errors import CompileError
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=100)
    rng = np.random.default_rng(7)
    close = 100 + np.cumsum(rng.normal(0, 1, 100))
    return pd.DataFrame(
        {
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": np.full(100, 1000.0),
        },
        index=idx,
    )


def test_compile_ma_cross_returns_arrays(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    out = compile_strategy(s, df=df, params={"fast": 5, "slow": 20}, registry=reg)
    assert isinstance(out, CompiledStrategy)
    assert out.entries.shape == (100,)
    assert out.exits.shape == (100,)
    assert out.entries.dtype == bool
    assert out.exits.dtype == bool
    assert out.stop_loss_pct == -5
    assert out.take_profit_pct is None


def test_compile_buy_hold(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    out = compile_strategy(s, df=df, params={}, registry=reg)
    assert out.entries.all()
    assert not out.exits.any()
    assert out.stop_loss_pct is None


def test_compile_collects_multiple_errors(df, reg):
    bad = json.loads((FIX / "ma_cross.json").read_text())
    bad["entry_rules"]["conditions"][0]["lhs"]["fn"] = "WRONG"
    bad["entry_rules"]["conditions"][1]["lhs"]["fn"] = "ALSO_WRONG"
    s = Strategy.model_validate(bad)
    with pytest.raises(CompileError, match="UNKNOWN_INDICATOR"):
        compile_strategy(s, df=df, params={"fast": 5, "slow": 20}, registry=reg)
