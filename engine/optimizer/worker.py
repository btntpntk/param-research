from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from engine.backtest import BacktestMode, run_backtest
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.kpi import KPI_NAMES
from engine.strategy.model import Strategy


@dataclass
class WorkerState:
    strategy: Strategy
    prices: dict[str, pd.DataFrame]
    registry: IndicatorRegistry


def init_worker(*, strategy: dict[str, Any], prices: dict[str, pd.DataFrame]) -> WorkerState:
    """Called once per ProcessPool worker (or once per test) to prepare reusable state."""
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    return WorkerState(
        strategy=Strategy.model_validate(strategy),
        prices=prices,
        registry=reg,
    )


_NAN_KPIS: dict[str, float] = {n: float("nan") for n in KPI_NAMES}


def run_combo(
    *,
    state: WorkerState,
    combo_id: int,
    params: dict[str, int | float],
    mode: str,
    window: tuple[pd.Timestamp, pd.Timestamp] | None,
) -> dict[str, Any]:
    """Execute one parameter combination. Errors → all-NaN KPIs + error field."""
    prices = state.prices
    if window is not None:
        start, end = window
        prices = {t: df.loc[start:end] for t, df in state.prices.items()}
    try:
        r = run_backtest(
            state.strategy,
            params=params,
            prices=prices,
            registry=state.registry,
            mode=BacktestMode(mode),
        )
        return {"combo_id": combo_id, "params": params, "kpis": r.kpis, "error": None}
    except Exception as exc:
        return {"combo_id": combo_id, "params": params, "kpis": dict(_NAN_KPIS), "error": str(exc)}
