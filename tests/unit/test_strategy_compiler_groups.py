import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompilerContext, evaluate_group
from engine.strategy.model import Comparison, Group


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=5)
    return pd.DataFrame(
        {
            "open": [1] * 5,
            "high": [1] * 5,
            "low": [1] * 5,
            "close": [1.0, 2, 3, 4, 5],
            "volume": [100.0] * 5,
        },
        index=idx,
    )


@pytest.fixture
def reg():
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


def test_and_group(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(
        op="AND",
        conditions=[
            Comparison(lhs="close", op=">", rhs=2),
            Comparison(lhs="close", op="<", rhs=5),
        ],
    )
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [False, False, True, True, False])


def test_or_group(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(
        op="OR",
        conditions=[
            Comparison(lhs="close", op="==", rhs=1),
            Comparison(lhs="close", op="==", rhs=5),
        ],
    )
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [True, False, False, False, True])


def test_nested_groups(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(
        op="AND",
        conditions=[
            Comparison(lhs="close", op=">", rhs=0),
            Group(
                op="OR",
                conditions=[
                    Comparison(lhs="close", op="==", rhs=2),
                    Comparison(lhs="close", op="==", rhs=4),
                ],
            ),
        ],
    )
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [False, True, False, True, False])


def test_empty_and_is_all_true(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(op="AND", conditions=[])
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [True] * 5)


def test_empty_or_is_all_false(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(op="OR", conditions=[])
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [False] * 5)
