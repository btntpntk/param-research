import json
from pathlib import Path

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


def _client(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return TestClient(build_app(state_factory=lambda: state))


def test_put_get_list_strategy(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    body = json.loads((FIX / "ma_cross.json").read_text())
    r = client.put("/strategies/ma-cross", json=body)
    assert r.status_code == 200
    r = client.get("/strategies/ma-cross")
    assert r.status_code == 200
    assert r.json()["name"] == body["name"]
    r = client.get("/strategies")
    assert r.status_code == 200
    assert any(s["id"] == "ma-cross" for s in r.json()["strategies"])


def test_put_invalid_strategy_400(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    bad = json.loads((FIX / "ma_cross.json").read_text())
    bad["execution"]["sizing"]["value"] = -1
    r = client.put("/strategies/bad", json=bad)
    assert r.status_code == 400


def test_get_missing_strategy_404(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    r = client.get("/strategies/nope")
    assert r.status_code == 404


def test_delete_archives(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    body = json.loads((FIX / "buy_hold.json").read_text())
    client.put("/strategies/x", json=body)
    r = client.delete("/strategies/x")
    assert r.status_code == 200
