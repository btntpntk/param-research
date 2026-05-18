import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def client(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    svc.warm_all()
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return TestClient(build_app(state_factory=lambda: state))


def test_run_backtest_returns_kpis(client):
    body = {
        "strategy": json.loads((FIX / "ma_cross.json").read_text()),
        "params": {"fast": 5, "slow": 20},
        "mode": "per_symbol",
    }
    r = client.post("/backtest", json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert "kpis" in out
    assert "per_symbol" in out


def test_backtest_invalid_strategy_400(client):
    body = {
        "strategy": {"name": "x"},  # missing fields
        "params": {},
        "mode": "per_symbol",
    }
    r = client.post("/backtest", json=body)
    assert r.status_code == 400
