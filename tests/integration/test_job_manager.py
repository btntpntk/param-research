import asyncio
import json
import time
from pathlib import Path

import pytest

from engine.optimizer.grid import GridSpec
from engine.optimizer.job import JobManager, JobSpec
from engine.optimizer.sse import parse_sse_payload
from engine.optimizer.walk_forward import WalkForwardSpec
from engine.storage.paths import Paths

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def mgr(tmp_path: Path) -> JobManager:
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    return JobManager(paths=paths, max_workers=2)


def test_submit_creates_metadata_and_runs_4_cells(tmp_path: Path, mgr, sample_prices):
    strategy = json.loads((FIX / "ma_cross.json").read_text())
    job_id = mgr.submit(
        JobSpec(
            strategy=strategy,
            prices=sample_prices,
            mode="per_symbol",
            grid=GridSpec(
                axes={
                    "fast": {"start": 5, "stop": 6, "step": 1},
                    "slow": {"start": 20, "stop": 21, "step": 1},
                }
            ),
            walk_forward=WalkForwardSpec(enabled=False),
            metric_for_selection="sharpe",
        )
    )
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        meta = mgr.metadata(job_id)
        if meta["status"] in {"completed", "error"}:
            break
        time.sleep(0.2)
    meta = mgr.metadata(job_id)
    assert meta["status"] == "completed"
    assert meta["totals"]["combos"] == 4
    assert meta["totals"]["completed"] == 4


def test_stream_emits_started_cells_done(tmp_path: Path, mgr, sample_prices):
    strategy = json.loads((FIX / "buy_hold.json").read_text())
    job_id = mgr.submit(
        JobSpec(
            strategy=strategy,
            prices=sample_prices,
            mode="per_symbol",
            grid=GridSpec(axes={"dummy_unused": {"start": 0, "stop": 0, "step": 1}}),
            walk_forward=WalkForwardSpec(enabled=False),
            metric_for_selection="sharpe",
        )
    )

    async def collect():
        seen = []
        async for chunk in mgr.stream(job_id):
            name, _ = parse_sse_payload(chunk)
            seen.append(name)
            if name == "done":
                break
        return seen

    seen = asyncio.run(collect())
    assert seen[0] == "started"
    assert "done" in seen


def test_cancel_stops_job(tmp_path: Path, mgr, sample_prices):
    strategy = json.loads((FIX / "ma_cross.json").read_text())
    job_id = mgr.submit(
        JobSpec(
            strategy=strategy,
            prices=sample_prices,
            mode="per_symbol",
            grid=GridSpec(
                axes={
                    "fast": {"start": 5, "stop": 30, "step": 1},
                    "slow": {"start": 20, "stop": 50, "step": 1},
                }
            ),
            walk_forward=WalkForwardSpec(enabled=False),
            metric_for_selection="sharpe",
        )
    )
    time.sleep(0.5)
    mgr.cancel(job_id)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        meta = mgr.metadata(job_id)
        if meta["status"] in {"cancelled", "completed"}:
            break
        time.sleep(0.2)
    assert mgr.metadata(job_id)["status"] in {"cancelled", "completed"}
