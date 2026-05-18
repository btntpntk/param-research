import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import momentum as m_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    m_mod.register_all(r)
    return r


def test_rsi_all_gains_is_100(reg):
    rsi = reg.get("RSI").fn
    arr = np.arange(1, 50, dtype=float)
    out = rsi(arr, period=14)
    np.testing.assert_allclose(out[-1], 100.0, atol=1e-6)


def test_rsi_all_losses_is_0(reg):
    rsi = reg.get("RSI").fn
    arr = np.arange(50, 1, -1, dtype=float)
    out = rsi(arr, period=14)
    np.testing.assert_allclose(out[-1], 0.0, atol=1e-6)


def test_rsi_mixed_is_between_0_and_100(reg):
    rsi = reg.get("RSI").fn
    rng = np.random.default_rng(0)
    arr = 100 + np.cumsum(rng.normal(0, 1, 200))
    out = rsi(arr, period=14)
    finite = out[~np.isnan(out)]
    assert finite.min() >= 0.0 - 1e-9
    assert finite.max() <= 100.0 + 1e-9


def test_macd_outputs_macd_signal_hist(reg):
    macd = reg.get("MACD").fn
    arr = 100 + np.cumsum(np.random.default_rng(1).normal(0, 1, 200))
    out = macd(arr, fast=12, slow=26, signal=9)
    assert out.ndim == 2 and out.shape[1] == 3
    finite_idx = np.argmax(~np.isnan(out[:, 2]))
    np.testing.assert_allclose(out[finite_idx, 2], out[finite_idx, 0] - out[finite_idx, 1])


def test_stochastic_k_in_0_100(reg):
    stoch = reg.get("Stochastic").fn
    rng = np.random.default_rng(2)
    close = 100 + np.cumsum(rng.normal(0, 1, 200))
    high = close + 0.5
    low = close - 0.5
    out = stoch(close, high, low, period=14)
    finite = out[~np.isnan(out)]
    assert finite.min() >= 0.0
    assert finite.max() <= 100.0


def test_roc_period_5(reg):
    roc = reg.get("ROC").fn
    arr = np.array([100.0, 101, 102, 103, 104, 105, 110, 115, 120, 125])
    out = roc(arr, period=5)
    np.testing.assert_allclose(out[5], (105 - 100) / 100 * 100)
    np.testing.assert_allclose(out[9], (125 - 104) / 104 * 100)
