from pathlib import Path

import pandas as pd

from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.storage.paths import Paths


def test_service_exposes_store_and_status(tmp_path: Path, sample_prices):
    paths = Paths(workspace=tmp_path)
    paths.ensure()

    def fetch(t: str) -> pd.DataFrame:
        return sample_prices[t]

    svc = DataService(paths=paths, store=PriceStore(fetch=fetch), tickers=list(sample_prices))
    svc.warm_all()
    assert set(svc.store.snapshot()) == set(sample_prices)
    summary = svc.status()
    assert summary.loaded == len(sample_prices)
