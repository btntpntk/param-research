from __future__ import annotations

import hashlib
import json
from typing import Any, cast

import pandas as pd  # type: ignore[import-untyped]


def hash_prices(prices: dict[str, pd.DataFrame]) -> str:
    """SHA-256 of all OHLCV bytes, order-insensitive in ticker key."""
    h = hashlib.sha256()
    for ticker in sorted(prices):
        df = prices[ticker]
        h.update(ticker.encode("utf-8"))
        h.update(b"\x00")
        h.update(df.index.values.tobytes())
        for col in sorted(df.columns):
            h.update(col.encode("utf-8"))
            h.update(b"\x00")
            h.update(df[col].to_numpy().tobytes())
    return "sha256:" + h.hexdigest()


def freeze_strategy(strategy: dict[str, Any]) -> dict[str, Any]:
    """Deep-copy a strategy dict with stable key ordering for reproducibility."""
    return cast(dict[str, Any], json.loads(json.dumps(strategy, sort_keys=True)))
