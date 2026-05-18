from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from engine.indicators.api import IndicatorRegistry, indicator

if TYPE_CHECKING:
    from engine.indicators.api import NDArray
else:
    NDArray = np.ndarray


def _sma(series: NDArray, period: int) -> NDArray:
    if period < 1 or period > len(series):
        return np.full_like(series, np.nan, dtype=float)
    out = np.full(series.shape, np.nan, dtype=float)
    csum = np.cumsum(series, dtype=float)
    out[period - 1] = csum[period - 1] / period
    out[period:] = (csum[period:] - csum[:-period]) / period
    return out


def _ema(series: NDArray, period: int) -> NDArray:
    if period < 1 or period > len(series):
        return np.full_like(series, np.nan, dtype=float)
    out = np.full(series.shape, np.nan, dtype=float)
    alpha = 2.0 / (period + 1)
    seed = np.mean(series[:period])
    out[period - 1] = seed
    for i in range(period, len(series)):
        out[i] = alpha * series[i] + (1 - alpha) * out[i - 1]
    return out


def _wma(series: NDArray, period: int) -> NDArray:
    if period < 1 or period > len(series):
        return np.full_like(series, np.nan, dtype=float)
    weights = np.arange(1, period + 1, dtype=float)
    weight_sum = weights.sum()
    out = np.full(series.shape, np.nan, dtype=float)
    for i in range(period - 1, len(series)):
        window = series[i - period + 1 : i + 1]
        out[i] = np.dot(window, weights) / weight_sum
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(
        name="SMA",
        category="moving_average",
        inputs=[("series", "price")],
        params=[("period", "int", 20, (2, 500))],
        outputs=["sma"],
        registry=reg,
    )
    def sma(series: NDArray, period: int = 20) -> NDArray:
        return _sma(np.asarray(series, dtype=float), int(period))

    @indicator(
        name="EMA",
        category="moving_average",
        inputs=[("series", "price")],
        params=[("period", "int", 20, (2, 500))],
        outputs=["ema"],
        registry=reg,
    )
    def ema(series: NDArray, period: int = 20) -> NDArray:
        return _ema(np.asarray(series, dtype=float), int(period))

    @indicator(
        name="WMA",
        category="moving_average",
        inputs=[("series", "price")],
        params=[("period", "int", 20, (2, 500))],
        outputs=["wma"],
        registry=reg,
    )
    def wma(series: NDArray, period: int = 20) -> NDArray:
        return _wma(np.asarray(series, dtype=float), int(period))
