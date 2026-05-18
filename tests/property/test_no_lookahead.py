import json
from pathlib import Path

import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry, indicator
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import compile_strategy
from engine.strategy.lookahead import LookAheadDetected, assert_no_lookahead
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def _register_future(reg: IndicatorRegistry) -> None:
    @indicator(
        name="FUTURE_CLOSE",
        category="custom",
        inputs=[("series", "price")],
        params=[("shift", "int", 5, (1, 50))],
        outputs=["value"],
        registry=reg,
    )
    def fut(series, shift=5):
        out = np.full_like(series, np.nan, dtype=float)
        if shift >= len(series):
            return out
        out[:-shift] = series[shift:]
        return out


def test_future_peeking_detected_by_assertion(sample_prices):
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    _register_future(reg)
    s = Strategy.model_validate(json.loads((FIX / "future_peeking.json").read_text()))
    df = next(iter(sample_prices.values()))
    compiled = compile_strategy(s, df=df, params={}, registry=reg)
    with pytest.raises(LookAheadDetected):
        assert_no_lookahead(
            compiled.entries,
            indicator_value=reg.get("FUTURE_CLOSE").fn(df["close"].to_numpy(), 5),
            close=df["close"].to_numpy(),
        )


def test_honest_indicator_passes(sample_prices):
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    sma = reg.get("SMA").fn
    df = next(iter(sample_prices.values()))
    val = sma(df["close"].to_numpy(), 5)
    entries = np.zeros(len(df), dtype=bool)
    entries[20] = True
    assert_no_lookahead(entries, indicator_value=val, close=df["close"].to_numpy())
