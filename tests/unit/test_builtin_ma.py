import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import moving_average as ma_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    ma_mod.register_all(r)
    return r


def test_sma_window_3():
    r = IndicatorRegistry()
    ma_mod.register_all(r)
    sma = r.get("SMA").fn
    arr = np.array([1.0, 2, 3, 4, 5])
    out = sma(arr, period=3)
    assert np.isnan(out[0]) and np.isnan(out[1])
    np.testing.assert_allclose(out[2:], [2.0, 3.0, 4.0])


def test_ema_first_value_seeds_with_sma(reg):
    ema = reg.get("EMA").fn
    arr = np.array([1.0, 2, 3, 4, 5])
    out = ema(arr, period=3)
    np.testing.assert_allclose(out[2], 2.0)
    assert out[3] > 2.0
    assert np.isfinite(out[-1])


def test_wma_weights_recent_more(reg):
    wma = reg.get("WMA").fn
    arr = np.array([1.0, 2, 3, 4, 5])
    out = wma(arr, period=3)
    # WMA(3) over [3,4,5] = (3*1 + 4*2 + 5*3) / 6 = 26/6
    np.testing.assert_allclose(out[-1], 26.0 / 6.0)


def test_period_out_of_range_handled(reg):
    sma = reg.get("SMA").fn
    arr = np.array([1.0, 2, 3])
    out = sma(arr, period=10)
    assert np.all(np.isnan(out))
