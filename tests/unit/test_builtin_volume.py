import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import volume as v_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    v_mod.register_all(r)
    return r


def test_obv_adds_volume_on_up_days(reg):
    obv = reg.get("OBV").fn
    close = np.array([10.0, 11, 12, 11, 12])
    volume = np.array([100, 200, 300, 400, 500], dtype=float)
    out = obv(close, volume)
    # day 0: 0; day 1: +200; day 2: +300; day 3: -400; day 4: +500
    np.testing.assert_array_equal(out, [0, 200, 500, 100, 600])


def test_vwap_monotone_when_constant_price(reg):
    vwap = reg.get("VWAP").fn
    high = np.array([10.0] * 5)
    low = np.array([10.0] * 5)
    close = np.array([10.0] * 5)
    volume = np.array([100, 200, 300, 400, 500], dtype=float)
    out = vwap(high, low, close, volume)
    np.testing.assert_allclose(out, [10.0] * 5)


def test_mfi_in_0_100(reg):
    mfi = reg.get("MFI").fn
    rng = np.random.default_rng(5)
    close = 100 + np.cumsum(rng.normal(0, 1, 100))
    high = close + 0.5
    low = close - 0.5
    volume = rng.integers(1, 1000, size=100).astype(float)
    out = mfi(high, low, close, volume, period=14)
    finite = out[~np.isnan(out)]
    assert finite.min() >= 0
    assert finite.max() <= 100
