from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import vectorbt as vbt  # type: ignore[import-untyped]

from engine.backtest.aggregator import aggregate_per_symbol
from engine.backtest.execution import resolve_execution
from engine.backtest.fills import next_bar_fill_price
from engine.config import Settings
from engine.indicators.api import IndicatorRegistry
from engine.kpi import compute_all_kpis
from engine.strategy.compiler import compile_strategy
from engine.strategy.model import Strategy


@dataclass(frozen=True)
class PerSymbolResult:
    per_symbol: dict[str, dict[str, float]]
    aggregate: dict[str, float]
    equity_curve: pd.Series


def run_per_symbol(
    strategy: Strategy,
    *,
    params: dict[str, int | float],
    prices: dict[str, pd.DataFrame],
    registry: IndicatorRegistry,
    settings: Settings | None = None,
) -> PerSymbolResult:
    settings = settings or Settings()
    exe = resolve_execution(strategy.execution, equity=settings.initial_capital)
    per_symbol: dict[str, dict[str, float]] = {}
    equities: list[pd.Series] = []
    for ticker, df in prices.items():
        compiled = compile_strategy(strategy, df=df, params=params, registry=registry)
        entries = pd.Series(compiled.entries, index=df.index)
        exits = pd.Series(compiled.exits, index=df.index)
        pf = vbt.Portfolio.from_signals(
            close=df["close"],
            open=df["open"],
            entries=entries,
            exits=exits,
            price=next_bar_fill_price(df["open"], df["close"]),
            size=exe.size_value,
            size_type="value",
            fees=exe.fees,
            slippage=exe.slippage,
            init_cash=settings.initial_capital,
            freq="1D",
            sl_stop=abs(compiled.stop_loss_pct) / 100 if compiled.stop_loss_pct else None,
        )
        per_symbol[ticker] = compute_all_kpis(pf)
        equity = pf.value()
        if hasattr(equity, "iloc") and getattr(equity, "ndim", 1) == 2:
            equity = equity.sum(axis=1)
        equities.append(pd.Series(equity, index=df.index))
    aggregate = aggregate_per_symbol(per_symbol)
    portfolio_equity = pd.concat(equities, axis=1).sum(axis=1) / len(equities)
    return PerSymbolResult(
        per_symbol=per_symbol,
        aggregate=aggregate,
        equity_curve=portfolio_equity,
    )
