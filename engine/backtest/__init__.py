from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import pandas as pd

from engine.backtest.per_symbol import run_per_symbol
from engine.backtest.portfolio import run_portfolio
from engine.indicators.api import IndicatorRegistry
from engine.strategy.model import Strategy


class BacktestMode(StrEnum):
    PER_SYMBOL = "per_symbol"
    PORTFOLIO = "portfolio"


@dataclass(frozen=True)
class BacktestResponse:
    mode: BacktestMode
    kpis: dict[str, float]
    equity_curve: pd.Series
    per_symbol: dict[str, dict[str, float]] | None


def run_backtest(
    strategy: Strategy,
    *,
    params: dict[str, int | float],
    prices: dict[str, pd.DataFrame],
    registry: IndicatorRegistry,
    mode: BacktestMode,
) -> BacktestResponse:
    if mode == BacktestMode.PER_SYMBOL:
        r = run_per_symbol(strategy, params=params, prices=prices, registry=registry)
        return BacktestResponse(mode, r.aggregate, r.equity_curve, r.per_symbol)
    r2 = run_portfolio(strategy, params=params, prices=prices, registry=registry)
    return BacktestResponse(mode, r2.kpis, r2.equity_curve, None)
