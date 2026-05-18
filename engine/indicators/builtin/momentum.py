from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import NDArray

from engine.indicators.api import IndicatorRegistry, indicator
from engine.indicators.builtin.moving_average import _ema


def _rsi(series: NDArray[np.float64], period: int) -> NDArray[np.float64]:
    if period < 1 or period >= len(series):
        return np.full_like(series, np.nan, dtype=float)
    delta = np.diff(series, prepend=series[0])
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    avg_gain = np.full(series.shape, np.nan, dtype=float)
    avg_loss = np.full(series.shape, np.nan, dtype=float)
    avg_gain[period] = np.mean(gain[1 : period + 1])
    avg_loss[period] = np.mean(loss[1 : period + 1])
    for i in range(period + 1, len(series)):
        avg_gain[i] = (avg_gain[i - 1] * (period - 1) + gain[i]) / period
        avg_loss[i] = (avg_loss[i - 1] * (period - 1) + loss[i]) / period
    rs = np.divide(avg_gain, avg_loss, out=np.full_like(avg_gain, np.inf), where=avg_loss != 0)
    rsi = 100 - (100 / (1 + rs))
    rsi[np.isnan(avg_gain)] = np.nan
    return rsi


def _macd(series: NDArray[np.float64], fast: int, slow: int, signal: int) -> NDArray[np.float64]:
    fast_ema = _ema(series, fast)
    slow_ema = _ema(series, slow)
    macd_line = fast_ema - slow_ema
    signal_line = _ema(np.where(np.isnan(macd_line), 0.0, macd_line), signal)
    signal_line[: slow + signal - 2] = np.nan
    hist = macd_line - signal_line
    return np.column_stack([macd_line, signal_line, hist])


def _stochastic(
    close: NDArray[np.float64],
    high: NDArray[np.float64],
    low: NDArray[np.float64],
    period: int,
) -> NDArray[np.float64]:
    out = np.full(close.shape, np.nan, dtype=float)
    for i in range(period - 1, len(close)):
        lo = low[i - period + 1 : i + 1].min()
        hi = high[i - period + 1 : i + 1].max()
        rng = hi - lo
        out[i] = 100 * (close[i] - lo) / rng if rng > 0 else 50.0
    return out


def _roc(series: NDArray[np.float64], period: int) -> NDArray[np.float64]:
    out = np.full(series.shape, np.nan, dtype=float)
    if period >= len(series):
        return out
    out[period:] = (series[period:] - series[:-period]) / series[:-period] * 100
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(
        name="RSI",
        category="momentum",
        inputs=[("series", "price")],
        params=[("period", "int", 14, (2, 200))],
        outputs=["rsi"],
        registry=reg,
    )
    def rsi(series: Any, period: Any = 14) -> NDArray[np.float64]:
        return _rsi(np.asarray(series, dtype=float), int(period))

    @indicator(
        name="MACD",
        category="momentum",
        inputs=[("series", "price")],
        params=[
            ("fast", "int", 12, (2, 100)),
            ("slow", "int", 26, (2, 200)),
            ("signal", "int", 9, (2, 100)),
        ],
        outputs=["macd", "signal", "hist"],
        registry=reg,
    )
    def macd(series: Any, fast: Any = 12, slow: Any = 26, signal: Any = 9) -> NDArray[np.float64]:
        return _macd(np.asarray(series, dtype=float), int(fast), int(slow), int(signal))

    @indicator(
        name="Stochastic",
        category="momentum",
        inputs=[("close", "price"), ("high", "price"), ("low", "price")],
        params=[("period", "int", 14, (2, 200))],
        outputs=["k"],
        registry=reg,
    )
    def stochastic(close: Any, high: Any, low: Any, period: Any = 14) -> NDArray[np.float64]:
        return _stochastic(
            np.asarray(close, dtype=float),
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            int(period),
        )

    @indicator(
        name="ROC",
        category="momentum",
        inputs=[("series", "price")],
        params=[("period", "int", 10, (1, 200))],
        outputs=["roc"],
        registry=reg,
    )
    def roc(series: Any, period: Any = 10) -> NDArray[np.float64]:
        return _roc(np.asarray(series, dtype=float), int(period))
