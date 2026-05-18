from __future__ import annotations

import numpy as np
import pandas as pd

ANNUALIZATION = 252
RISK_FREE = 0.0


def _daily_returns(equity: pd.Series) -> np.ndarray:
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
