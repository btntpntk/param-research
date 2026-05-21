from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


def _finite(values: list[float]) -> NDArray[np.float64]:
    arr = np.asarray(values, dtype=float)
    return arr[np.isfinite(arr)]  # type: ignore[no-any-return]


def _safe_median(values: list[float]) -> float:
    f = _finite(values)
    return float(np.median(f)) if len(f) else float("nan")


def _safe_mean(values: list[float]) -> float:
    f = _finite(values)
    return float(np.mean(f)) if len(f) else float("nan")


def _safe_min(values: list[float]) -> float:
    f = _finite(values)
    return float(np.min(f)) if len(f) else float("nan")


def _safe_max(values: list[float]) -> float:
    f = _finite(values)
    return float(np.max(f)) if len(f) else float("nan")


def aggregate_per_symbol(rows: dict[str, dict[str, float]]) -> dict[str, float]:
    """Aggregate per-symbol KPIs per the rules locked in spec §6.

    Returns:
        {cagr_mean, cagr_median, total_return_mean/median, annualized_return_*,
         sharpe (median), sortino (median), calmar (median),
         max_dd (min), avg_dd (min), dd_duration_days (max),
         win_rate (n-trade-weighted), profit_factor (mean of finite),
         avg_win/loss/expectancy (n-trade-weighted),
         n_trades (sum)}
    """
    if not rows:
        return {}
    out: dict[str, float] = {}

    for k in ("cagr", "total_return", "annualized_return"):
        vals = [r[k] for r in rows.values()]
        out[f"{k}_mean"] = _safe_mean(vals)
        out[f"{k}_median"] = _safe_median(vals)
        # Also emit the unsuffixed key (= median) so the heatmap / KPI dropdowns
        # see the same names whether the run was per-symbol or portfolio mode.
        # Portfolio mode writes plain `cagr` etc., so per-symbol needs a match.
        out[k] = out[f"{k}_median"]

    for k in ("sharpe", "sortino", "calmar"):
        out[k] = _safe_median([r[k] for r in rows.values()])

    out["max_dd"] = _safe_min([r["max_dd"] for r in rows.values()])
    out["avg_dd"] = _safe_min([r["avg_dd"] for r in rows.values()])
    out["dd_duration_days"] = _safe_max([r["dd_duration_days"] for r in rows.values()])

    weights = np.asarray([r["n_trades"] for r in rows.values()], dtype=float)
    total = float(weights.sum())

    def weighted(field: str) -> float:
        if total == 0:
            return 0.0
        vals = np.asarray([r[field] for r in rows.values()], dtype=float)
        mask = np.isfinite(vals)
        if not mask.any():
            return float("nan")
        w = weights[mask]
        return float(np.average(vals[mask], weights=w)) if w.sum() > 0 else float("nan")

    out["win_rate"] = weighted("win_rate")
    out["avg_win"] = weighted("avg_win")
    out["avg_loss"] = weighted("avg_loss")
    out["expectancy"] = weighted("expectancy")
    out["profit_factor"] = _safe_mean([r["profit_factor"] for r in rows.values()])
    out["n_trades"] = float(total)
    return out
