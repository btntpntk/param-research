from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.cache import build_cached_session
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.data.yahoo import YahooFetcher
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.indicators.loader import load_user_indicator
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths
from engine.universe import UniverseLoader


def build_app_for_workspace(
    workspace: Path,
    *,
    fetch_override: Callable[[str], pd.DataFrame] | None = None,
    max_workers: int | None = None,
) -> FastAPI:
    paths = Paths(workspace=Path(workspace))
    paths.ensure()
    universe = UniverseLoader(paths.universe_file).load()

    if fetch_override is not None:
        fetcher: Callable[[str], pd.DataFrame] = fetch_override
    else:
        session = build_cached_session(paths.yfinance_cache)
        fetcher = YahooFetcher(session=session)

    store = PriceStore(fetch=fetcher)
    svc = DataService(paths=paths, store=store, tickers=universe.tickers)

    reg = IndicatorRegistry()
    register_all_builtins(reg)
    for f in sorted(paths.indicators_dir.glob("*.py")):
        try:
            load_user_indicator(f, registry=reg, smoke_input=np.arange(500, dtype=float))
        except Exception:
            continue

    mgr = JobManager(paths=paths, max_workers=max_workers)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return build_app(state_factory=lambda: state)
