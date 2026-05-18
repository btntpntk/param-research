from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from engine.indicators.api import IndicatorRegistry, indicator
from engine.indicators.builtin.moving_average import _ema, _sma

if TYPE_CHECKING:
    from engine.indicators.api import NDArray
else:
    NDArray = np.ndarray


def _bollinger(series: NDArray, period: int, std: float) -> NDArray:
    middle = _sma(series, period)
    out = np.full((len(series), 3), np.nan, dtype=float)
    for i in range(period - 1, len(series)):
        window = series[i - period + 1 : i + 1]
        s = float(np.std(window, ddof=0))
        out[i, 0] = middle[i] + std * s
        out[i, 1] = middle[i]
        out[i, 2] = middle[i] - std * s
    return out


def _true_range(high: NDArray, low: NDArray, close: NDArray) -> NDArray:
    prev_close = np.concatenate(([close[0]], close[:-1]))
    return np.maximum.reduce([high - low, np.abs(high - prev_close), np.abs(low - prev_close)])  # type: ignore[no-any-return]


def _atr(high: NDArray, low: NDArray, close: NDArray, period: int) -> NDArray:
    tr = _true_range(high, low, close)
    return _ema(tr, period)


def _keltner(
    high: NDArray, low: NDArray, close: NDArray, period: int, multiplier: float
) -> NDArray:
    middle = _ema(close, period)
    atr = _atr(high, low, close, period)
    out = np.column_stack([middle + multiplier * atr, middle, middle - multiplier * atr])
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(
        name="BollingerBands",
        category="volatility",
        inputs=[("series", "price")],
        params=[("period", "int", 20, (2, 200)), ("std", "float", 2.0, (0.1, 5.0))],
        outputs=["upper", "middle", "lower"],
        registry=reg,
    )
    def bb(series: NDArray, period: int = 20, std: float = 2.0) -> NDArray:
        return _bollinger(np.asarray(series, dtype=float), int(period), float(std))

    @indicator(
        name="ATR",
        category="volatility",
        inputs=[("high", "price"), ("low", "price"), ("close", "price")],
        params=[("period", "int", 14, (2, 200))],
        outputs=["atr"],
        registry=reg,
    )
    def atr(high: NDArray, low: NDArray, close: NDArray, period: int = 14) -> NDArray:
        return _atr(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            int(period),
        )

    @indicator(
        name="Keltner",
        category="volatility",
        inputs=[("high", "price"), ("low", "price"), ("close", "price")],
        params=[("period", "int", 20, (2, 200)), ("multiplier", "float", 2.0, (0.1, 5.0))],
        outputs=["upper", "middle", "lower"],
        registry=reg,
    )
    def keltner(
        high: NDArray, low: NDArray, close: NDArray, period: int = 20, multiplier: float = 2.0
    ) -> NDArray:
        return _keltner(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            int(period),
            float(multiplier),
        )
