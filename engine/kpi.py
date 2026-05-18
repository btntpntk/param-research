from __future__ import annotations

import numpy as np
import pandas as pd

ANNUALIZATION = 252
RISK_FREE = 0.0


def _daily_returns(equity: pd.Series) -> np.ndarray:  # type: ignore
    return equity.pct_change().dropna().to_numpy()


def compute_return_kpis(equity: pd.Series) -> dict[str, float]:
    if len(equity) < 2:
        return {"total_return": 0.0, "cagr": 0.0, "annualized_return": 0.0}
    total_return = float(equity.iloc[-1] / equity.iloc[0] - 1)
    days = (equity.index[-1] - equity.index[0]).days
    years = max(days / 365.25, 1 / 365.25)
    if equity.iloc[0] <= 0:
        cagr = 0.0
    else:
        ratio = equity.iloc[-1] / equity.iloc[0]
        cagr = float(ratio ** (1 / years) - 1) if ratio > 0 else 0.0
    return {
        "total_return": total_return,
        "cagr": cagr,
        "annualized_return": cagr,
    }


def _max_drawdown(equity: pd.Series) -> float:
    peak = equity.cummax()
    dd = equity / peak - 1.0
    return float(dd.min())


def compute_risk_adjusted_kpis(equity: pd.Series) -> dict[str, float]:
    rets = _daily_returns(equity)
    if len(rets) == 0 or np.std(rets) == 0:
        sharpe = float("nan")
    else:
        excess = rets - RISK_FREE / ANNUALIZATION
        sharpe = float(np.mean(excess) / np.std(rets, ddof=0) * np.sqrt(ANNUALIZATION))
    downside = rets[rets < 0]
    if len(downside) == 0 or np.std(downside) == 0:
        sortino = float("nan")
    else:
        excess = rets - RISK_FREE / ANNUALIZATION
        sortino = float(np.mean(excess) / np.std(downside, ddof=0) * np.sqrt(ANNUALIZATION))
    cagr = compute_return_kpis(equity)["cagr"]
    max_dd = _max_drawdown(equity)
    if max_dd == 0:
        calmar = float("inf") if cagr > 0 else float("nan")
    else:
        calmar = float(cagr / abs(max_dd))
    return {"sharpe": sharpe, "sortino": sortino, "calmar": calmar}


def compute_drawdown_kpis(equity: pd.Series) -> dict[str, float]:
    peak = equity.cummax()
    dd = equity / peak - 1.0
    max_dd = float(dd.min())
    avg_dd = float(dd[dd < 0].mean()) if (dd < 0).any() else 0.0
    in_dd = (dd < 0).to_numpy()
    durations: list[int] = []
    streak = 0
    for v in in_dd:
        if v:
            streak += 1
        else:
            if streak > 0:
                durations.append(streak)
            streak = 0
    if streak > 0:
        durations.append(streak)
    dd_duration_days = max(durations) if durations else 0
    return {
        "max_dd": max_dd,
        "avg_dd": avg_dd,
        "dd_duration_days": float(dd_duration_days),
    }


def compute_trade_kpis(pnls: np.ndarray) -> dict[str, float]:  # type: ignore
    n = len(pnls)
    if n == 0:
        return {
            "n_trades": 0,
            "win_rate": 0.0,
            "avg_win": 0.0,
            "avg_loss": 0.0,
            "profit_factor": 0.0,
            "expectancy": 0.0,
        }
    wins = pnls[pnls > 0]
    losses = pnls[pnls < 0]
    win_rate = float(len(wins) / n)
    avg_win = float(wins.mean()) if len(wins) > 0 else 0.0
    avg_loss = float(losses.mean()) if len(losses) > 0 else 0.0
    gross_profit = float(wins.sum())
    gross_loss = float(-losses.sum())
    if gross_loss == 0 and gross_profit == 0:
        pf = 0.0
    elif gross_loss == 0:
        pf = float("inf")
    else:
        pf = gross_profit / gross_loss
    expectancy = float(pnls.mean())
    return {
        "n_trades": n,
        "win_rate": win_rate,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": pf,
        "expectancy": expectancy,
    }


KPI_NAMES = (
    "cagr",
    "total_return",
    "annualized_return",
    "sharpe",
    "sortino",
    "calmar",
    "max_dd",
    "avg_dd",
    "dd_duration_days",
    "win_rate",
    "profit_factor",
    "avg_win",
    "avg_loss",
    "expectancy",
    "n_trades",
)


def compute_all_kpis(portfolio) -> dict[str, float]:  # type: ignore
    equity = portfolio.value()
    if hasattr(equity, "iloc") and equity.ndim == 2:
        equity = equity.sum(axis=1)
    equity = pd.Series(equity)
    trades = portfolio.trades.records_readable
    pnls = trades["PnL"].to_numpy() if len(trades) > 0 else np.array([], dtype=float)
    out: dict[str, float] = {}
    out.update(compute_return_kpis(equity))
    out.update(compute_risk_adjusted_kpis(equity))
    out.update(compute_drawdown_kpis(equity))
    out.update(compute_trade_kpis(pnls))
    return {k: out[k] for k in KPI_NAMES}
