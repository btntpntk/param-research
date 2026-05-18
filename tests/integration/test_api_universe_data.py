from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths


def _make_app(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return build_app(state_factory=lambda: state)


def test_get_universe(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.get("/universe")
    assert r.status_code == 200
    assert set(r.json()["tickers"]) == set(sample_prices.keys())


def test_post_universe_reload(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.post("/universe/reload")
    assert r.status_code == 200


def test_data_status(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.get("/data/status")
    assert r.status_code == 200
    body = r.json()
    assert "configured" in body
    assert "loaded" in body


def test_data_refresh_loads_all(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.post("/data/refresh")
    assert r.status_code == 200
    status = client.get("/data/status").json()
    assert status["loaded"] == len(sample_prices)
