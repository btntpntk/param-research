from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import vectorbt as vbt  # type: ignore[import-untyped]

from engine.backtest.execution import resolve_execution
from engine.backtest.fills import next_bar_fill_price
from engine.config import Settings
from engine.indicators.api import IndicatorRegistry
from engine.kpi import compute_all_kpis
from engine.strategy.compiler import compile_strategy
from engine.strategy.model import Strategy


@dataclass(frozen=True)
class PortfolioResult:
    kpis: dict[str, float]
    equity_curve: pd.Series


def _align(prices: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    close = pd.concat({t: df["close"] for t, df in prices.items()}, axis=1).ffill().bfill()
    open_ = pd.concat({t: df["open"] for t, df in prices.items()}, axis=1).ffill().bfill()
    return close, open_


def _cap_max_positions(entries: pd.DataFrame, max_positions: int) -> pd.DataFrame:
    """Drop entries on bars where more than max_positions stocks fire (rank by recency)."""
    out = entries.copy()
    counts = entries.sum(axis=1)
    over = counts[counts > max_positions].index
    for ts in over:
        firing = entries.columns[entries.loc[ts].to_numpy()]
        keep = list(firing)[:max_positions]
        out.loc[ts, :] = False
        out.loc[ts, keep] = True
    return out


def run_portfolio(
    strategy: Strategy,
    *,
    params: dict[str, int | float],
    prices: dict[str, pd.DataFrame],
    registry: IndicatorRegistry,
    max_positions: int = 10,
    settings: Settings | None = None,
) -> PortfolioResult:
    settings = settings or Settings()
    exe = resolve_execution(strategy.execution, equity=settings.initial_capital)

    entries_d: dict[str, pd.Series] = {}
    exits_d: dict[str, pd.Series] = {}
    sl: float | None = None
    for ticker, df in prices.items():
        compiled = compile_strategy(strategy, df=df, params=params, registry=registry)
        entries_d[ticker] = pd.Series(compiled.entries, index=df.index)
        exits_d[ticker] = pd.Series(compiled.exits, index=df.index)
        if compiled.stop_loss_pct is not None:
            sl = compiled.stop_loss_pct

    entries = pd.concat(entries_d, axis=1).fillna(False).astype(bool)
    exits = pd.concat(exits_d, axis=1).fillna(False).astype(bool)
    entries = _cap_max_positions(entries, max_positions)

    close, open_ = _align(prices)
    pf = vbt.Portfolio.from_signals(
        close=close,
        open=open_,
        entries=entries.reindex(index=close.index, columns=close.columns).fillna(False),
        exits=exits.reindex(index=close.index, columns=close.columns).fillna(False),
        price=next_bar_fill_price(open_, close),
        size=exe.size_value,
        size_type="value",
        fees=exe.fees,
        slippage=exe.slippage,
        init_cash=settings.initial_capital,
        cash_sharing=True,
        freq="1D",
        sl_stop=abs(sl) / 100 if sl is not None else None,
    )
    equity = pf.value()
    if hasattr(equity, "iloc") and getattr(equity, "ndim", 1) == 2:
        equity = equity.sum(axis=1)
    return PortfolioResult(
        kpis=compute_all_kpis(pf),
        equity_curve=pd.Series(equity, index=close.index),
    )
