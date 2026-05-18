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


def _strategy_body():
    return {
        "strategy": json.loads((FIX / "ma_cross.json").read_text()),
        "mode": "per_symbol",
        "param_grid": {
            "fast": {"start": 5, "stop": 6, "step": 1},
            "slow": {"start": 20, "stop": 21, "step": 1},
        },
        "walk_forward": {"enabled": False, "train_years": 3, "test_years": 1, "step_months": 6},
        "metric_for_selection": "sharpe",
    }


def test_post_optimize_returns_job_id(client):
    r = client.post("/optimize", json=_strategy_body())
    assert r.status_code == 202, r.text
    assert r.json()["job_id"].startswith("opt_")


def test_get_jobs_list(client):
    client.post("/optimize", json=_strategy_body())
    r = client.get("/jobs")
    assert r.status_code == 200
    assert len(r.json()["jobs"]) >= 1


def test_get_job_metadata(client):
    job_id = client.post("/optimize", json=_strategy_body()).json()["job_id"]
    r = client.get(f"/jobs/{job_id}")
    assert r.status_code == 200
    assert r.json()["id"] == job_id


def test_sse_stream_emits_done(client):
    job_id = client.post("/optimize", json=_strategy_body()).json()["job_id"]
    with client.stream("GET", f"/jobs/{job_id}/stream") as r:
        assert r.status_code == 200
        chunks = []
        for line in r.iter_lines():
            chunks.append(line)
            if "done" in line:
                break
        joined = "\n".join(chunks)
        assert "event: started" in joined
        assert "event: done" in joined
