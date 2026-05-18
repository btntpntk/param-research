import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompilerContext, evaluate_expression
from engine.strategy.errors import CompileError
from engine.strategy.model import IndicatorCall


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=60)
    return pd.DataFrame(
        {
            "open": np.arange(60, dtype=float),
            "high": np.arange(60, dtype=float) + 1,
            "low": np.arange(60, dtype=float) - 1,
            "close": np.arange(60, dtype=float) + 0.5,
            "volume": np.full(60, 1000.0),
        },
        index=idx,
    )


def test_constant_returns_broadcast_array(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_expression(70, ctx)
    assert isinstance(out, np.ndarray)
    assert out.shape == (60,)
    assert (out == 70).all()


def test_field_returns_column(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_expression("close", ctx)
    np.testing.assert_array_equal(out, df["close"].to_numpy())


def test_indicator_call_with_literal_period(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    call = IndicatorCall(fn="SMA", args=["close", 5])
    out = evaluate_expression(call, ctx)
    assert out.shape == (60,)
    expected = df["close"].rolling(5).mean().to_numpy()
    np.testing.assert_allclose(out[4:], expected[4:])


def test_indicator_call_with_param_substitution(df, reg):
    ctx = CompilerContext(df=df, params={"p": 5}, registry=reg)
    call = IndicatorCall(fn="SMA", args=["close", "$p"])
    out = evaluate_expression(call, ctx)
    assert out.shape == (60,)


def test_unknown_field_raises_compile_error(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    with pytest.raises(CompileError, match="UNKNOWN_FIELD"):
        evaluate_expression("nope", ctx)


def test_unknown_indicator_raises_compile_error(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    call = IndicatorCall(fn="NOPE", args=["close"])
    with pytest.raises(CompileError, match="UNKNOWN_INDICATOR"):
        evaluate_expression(call, ctx)


def test_undeclared_param_raises_compile_error(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    call = IndicatorCall(fn="SMA", args=["close", "$missing"])
    with pytest.raises(CompileError, match="UNKNOWN_PARAMETER"):
        evaluate_expression(call, ctx)
