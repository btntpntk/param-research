from __future__ import annotations

import numpy as np
import pandas as pd


def next_bar_fill_price[T: (pd.Series, pd.DataFrame)](open_: T, close: T) -> T:
    """Build a vectorbt-safe `price` column for next-bar-open fills.

    The naive expression `open.shift(-1).bfill()` has two failure modes that
    cause vectorbt to throw "order.price must be finite and greater than 0":

    1. The very last bar's next-bar-open is NaN by definition (shift created
       it, bfill can't fill trailing NaN). If a signal happens to fire on the
       last bar, the order has no price.
    2. Yahoo Finance occasionally returns a non-positive or NaN open in the
       middle of a series (dividend / split adjustment artifacts). After the
       shift those propagate into the previous row.

    The fix: replace any non-positive or NaN value with the *same bar's*
    close as a fallback. It's not perfect — a bar that the user wanted to
    fill at next-open will instead fill at today's close — but it's
    deterministic, conservative, and only kicks in when the input data is
    bad. Saner than letting the optimizer crash on one bad combo.
    """
    next_open = open_.shift(-1)
    bad = ~(next_open > 0) | next_open.isna()
    # Use today's close as the fallback. For pd.DataFrame, .where with a
    # DataFrame mask + a DataFrame replacement broadcasts correctly.
    safe = next_open.where(~bad, close)
    # Belt + suspenders: if close itself is invalid for some bar, fall back
    # to a ffilled open value.
    safe = safe.where(safe > 0).fillna(open_.ffill())
    # Final guard against any residual NaN (e.g. all-NaN series): forward-fill
    # then back-fill from the other end.
    return safe.replace([np.inf, -np.inf], np.nan).ffill().bfill()
