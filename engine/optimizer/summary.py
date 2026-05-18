from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

_LOWER_IS_BETTER = {"max_dd", "avg_dd", "dd_duration_days"}


def best_combo(df: pd.DataFrame, *, metric: str, window: str) -> dict[str, Any]:
    sliced = df[df["window"] == window].copy()
    if sliced.empty:
        raise ValueError(f"No rows for window={window!r}")
    col = f"kpi_{metric}"
    if col not in sliced.columns:
        raise ValueError(f"Missing column {col}")
    sliced = sliced.replace([np.inf, -np.inf], np.nan).dropna(subset=[col])
    if sliced.empty:
        raise ValueError(f"All {col} values are NaN")
    row = sliced.loc[sliced[col].idxmax()]
    param_cols = [c for c in df.columns if c.startswith("param_") and c != "param___default__"]
    params = {}
    for c in param_cols:
        val = row[c].item() if hasattr(row[c], "item") else row[c]
        params[c[len("param_") :]] = val
    return {
        "combo_id": int(row["combo_id"]),
        "params": params,
        "metric": metric,
        "value": float(row[col]),
    }
