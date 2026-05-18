import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import volatility as v_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    v_mod.register_all(r)
    return r


def test_bollinger_bands_envelope(reg):
    bb = reg.get("BollingerBands").fn
    arr = 100 + np.cumsum(np.random.default_rng(3).normal(0, 1, 200))
    out = bb(arr, period=20, std=2.0)
    upper, middle, lower = out[:, 0], out[:, 1], out[:, 2]
    valid = ~np.isnan(middle)
    assert np.all(upper[valid] >= middle[valid])
    assert np.all(middle[valid] >= lower[valid])


def test_atr_positive_when_data_moves(reg):
    atr = reg.get("ATR").fn
    high = np.linspace(100, 200, 100)
    low = np.linspace(95, 195, 100)
    close = np.linspace(98, 198, 100)
    out = atr(high, low, close, period=14)
    finite = out[~np.isnan(out)]
    assert (finite > 0).all()


def test_keltner_envelope(reg):
    k = reg.get("Keltner").fn
    rng = np.random.default_rng(4)
    close = 100 + np.cumsum(rng.normal(0, 1, 200))
    high = close + 1.0
    low = close - 1.0
    out = k(high, low, close, period=20, multiplier=2.0)
    upper, middle, lower = out[:, 0], out[:, 1], out[:, 2]
    valid = ~np.isnan(middle)
    assert np.all(upper[valid] > middle[valid])
    assert np.all(middle[valid] > lower[valid])
