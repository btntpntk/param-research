from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins


def _state(tmp_path, sample_prices) -> AppState:
    from engine.data.fetch import PriceStore
    from engine.data.service import DataService
    from engine.optimizer.job import JobManager
    from engine.storage.paths import Paths

    paths = Paths(workspace=tmp_path)
    paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    return AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)


def test_health(tmp_path, sample_prices):
    app = build_app(state_factory=lambda: _state(tmp_path, sample_prices))
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_unhandled_error_returns_500_with_error_id(tmp_path, sample_prices):
    app = build_app(state_factory=lambda: _state(tmp_path, sample_prices))

    @app.get("/__boom")
    def _boom():
        raise RuntimeError("kaboom")

    client = TestClient(app, raise_server_exceptions=False)
    r = client.get("/__boom")
    assert r.status_code == 500
    body = r.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "error_id" in body["error"]["details"]
