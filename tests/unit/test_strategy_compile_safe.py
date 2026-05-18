import json
from pathlib import Path

import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import compile_safe
from engine.strategy.errors import Err, Ok
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


@pytest.fixture
def df():
    return pd.DataFrame(
        {
            "open": [1.0] * 50,
            "high": [1.0] * 50,
            "low": [1.0] * 50,
            "close": list(range(1, 51)),
            "volume": [100.0] * 50,
        },
        index=pd.bdate_range("2020-01-02", periods=50),
    )


def test_compile_safe_returns_ok_on_valid(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    r = compile_safe(s, df=df, params={"fast": 5, "slow": 20}, registry=reg)
    assert isinstance(r, Ok)


def test_compile_safe_returns_err_on_bad_indicator(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    r = compile_safe(s, df=df, params={"fast": 5, "slow": 20}, registry=IndicatorRegistry())
    assert isinstance(r, Err)
    assert r.error[0].code == "UNKNOWN_INDICATOR"
