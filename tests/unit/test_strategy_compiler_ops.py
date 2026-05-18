import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompilerContext, evaluate_comparison
from engine.strategy.model import Comparison


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=10)
    return pd.DataFrame(
        {
            "open": [1.0] * 10,
            "high": [1.0] * 10,
            "low": [1.0] * 10,
            "close": [1.0, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "volume": [100.0] * 10,
        },
        index=idx,
    )


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


def test_greater_than(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op=">", rhs=5), ctx)
    np.testing.assert_array_equal(out, [False] * 5 + [True] * 5)


def test_equal(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op="==", rhs=5), ctx)
    np.testing.assert_array_equal(out, [i == 5 for i in range(1, 11)])


def test_crosses_above_detects_single_crossing(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op="crosses_above", rhs=5.5), ctx)
    # close = 1..10; crosses above 5.5 between index 4 (5) and 5 (6)
    assert out[5] is np.True_ or bool(out[5]) is True
    others = np.delete(out, 5)
    assert not others.any()


def test_crosses_below_detects(df, reg):
    df2 = df.copy()
    df2["close"] = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1.0]
    ctx = CompilerContext(df=df2, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op="crosses_below", rhs=5.5), ctx)
    assert bool(out[5]) is True
    others = np.delete(out, 5)
    assert not others.any()
