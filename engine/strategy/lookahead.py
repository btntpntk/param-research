from __future__ import annotations

from typing import Any

import numpy as np
import numpy.typing as npt


class LookAheadDetected(Exception):
    pass


def assert_no_lookahead(
    entries: npt.NDArray[np.bool_],
    *,
    indicator_value: npt.NDArray[np.floating[Any]],
    close: npt.NDArray[np.floating[Any]],
    threshold: float = 0.80,
) -> None:
    """Detect indicators whose value at bar t correlates with FUTURE close.

    Heuristic: compute Pearson correlation between non-NaN indicator_value[t]
    and close[t+1] ONLY for bars where entries=True. If above `threshold`, raise.
    """
    n = len(indicator_value)
    if n < 30:
        return

    # Only look at bars where entries=True
    entry_indices = np.where(entries[:-1])[0]
    if len(entry_indices) < 30:
        return

    ind = indicator_value[entry_indices]
    future = close[entry_indices + 1]

    mask = np.isfinite(ind) & np.isfinite(future)
    if mask.sum() < 30:
        return
    a = ind[mask] - np.mean(ind[mask])
    b = future[mask] - np.mean(future[mask])
    denom = np.sqrt(np.sum(a**2) * np.sum(b**2))
    if denom == 0:
        return
    corr = abs(np.sum(a * b) / denom)
    if corr > threshold:
        raise LookAheadDetected(
            f"indicator strongly correlated with future close (|r|={corr:.3f} > {threshold})"
        )
