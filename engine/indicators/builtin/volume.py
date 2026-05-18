from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import NDArray

from engine.indicators.api import IndicatorRegistry, indicator


def _obv(close: NDArray[np.float64], volume: NDArray[np.float64]) -> NDArray[np.float64]:
    direction = np.sign(np.diff(close, prepend=close[0]))
    return np.cumsum(direction * volume)


def _vwap(
    high: NDArray[np.float64],
    low: NDArray[np.float64],
    close: NDArray[np.float64],
    volume: NDArray[np.float64],
) -> NDArray[np.float64]:
    typical = (high + low + close) / 3.0
    cum_pv = np.cumsum(typical * volume)
    cum_v = np.cumsum(volume)
    out = np.divide(cum_pv, cum_v, out=np.full_like(cum_pv, np.nan), where=cum_v != 0)
    return out


def _mfi(
    high: NDArray[np.float64],
    low: NDArray[np.float64],
    close: NDArray[np.float64],
    volume: NDArray[np.float64],
    period: int,
) -> NDArray[np.float64]:
    typical = (high + low + close) / 3.0
    raw_mf = typical * volume
    pos = np.where(np.diff(typical, prepend=typical[0]) > 0, raw_mf, 0.0)
    neg = np.where(np.diff(typical, prepend=typical[0]) < 0, raw_mf, 0.0)
    out = np.full(close.shape, np.nan, dtype=float)
    for i in range(period, len(close)):
        p = pos[i - period + 1 : i + 1].sum()
        n = neg[i - period + 1 : i + 1].sum()
        if n == 0 and p == 0:
            out[i] = 50.0
        elif n == 0:
            out[i] = 100.0
        else:
            ratio = p / n
            out[i] = 100 - (100 / (1 + ratio))
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(
        name="OBV",
        category="volume",
        inputs=[("close", "price"), ("volume", "volume")],
        params=[],
        outputs=["obv"],
        registry=reg,
    )
    def obv(close: Any, volume: Any = None) -> NDArray[np.float64]:
        return _obv(np.asarray(close, dtype=float), np.asarray(volume, dtype=float))

    @indicator(
        name="VWAP",
        category="volume",
        inputs=[("high", "price"), ("low", "price"), ("close", "price"), ("volume", "volume")],
        params=[],
        outputs=["vwap"],
        registry=reg,
    )
    def vwap(
        high: Any, low: Any = None, close: Any = None, volume: Any = None
    ) -> NDArray[np.float64]:
        return _vwap(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            np.asarray(volume, dtype=float),
        )

    @indicator(
        name="MFI",
        category="volume",
        inputs=[("high", "price"), ("low", "price"), ("close", "price"), ("volume", "volume")],
        params=[("period", "int", 14, (2, 200))],
        outputs=["mfi"],
        registry=reg,
    )
    def mfi(
        high: Any, low: Any = None, close: Any = None, volume: Any = None, period: Any = 14
    ) -> NDArray[np.float64]:
        return _mfi(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            np.asarray(volume, dtype=float),
            int(period),
        )
