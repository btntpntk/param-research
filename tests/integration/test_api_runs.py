import json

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


@pytest.fixture
def client(tmp_path):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    # Seed a real on-disk run so the /runs read-time rebuild picks it up.
    run_dir = paths.run_dir("opt_2026-05-18_a")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "metadata.json").write_text(
        json.dumps(
            {
                "id": "opt_2026-05-18_a",
                "type": "optimization",
                "created_at": "2026-05-18T10:00:00+07:00",
                "status": "completed",
                "strategy_snapshot": {"name": "ma"},
            }
        )
    )
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    state = AppState(
        paths=paths,
        data=DataService(paths=paths, store=PriceStore(fetch=lambda t: None), tickers=[]),
        indicators=reg,
        jobs=JobManager(paths=paths, max_workers=1),
    )
    return TestClient(build_app(state_factory=lambda: state))


def test_list_runs(client):
    r = client.get("/runs")
    assert r.status_code == 200
    assert len(r.json()["runs"]) >= 1


def test_get_unknown_run_404(client):
    r = client.get("/runs/does-not-exist")
    assert r.status_code == 404


def test_rebuild_runs(client):
    r = client.post("/runs/rebuild")
    assert r.status_code == 200
