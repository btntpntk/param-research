import io
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient

from engine.bootstrap import build_app_for_workspace

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def _write_universe(p: Path, tickers: list[str]) -> None:
    p.write_text(f"TICKERS = {tickers!r}\nSECTORS = None\n")


@pytest.fixture
def client(tmp_path, sample_prices):
    _write_universe(tmp_path / "set100.py", list(sample_prices.keys()))
    app = build_app_for_workspace(
        workspace=tmp_path,
        fetch_override=lambda t: sample_prices[t],
        max_workers=2,
    )
    return TestClient(app)


def test_optimize_flow_to_heatmap(client):
    sub = client.post(
        "/optimize",
        json={
            "strategy": json.loads((FIX / "ma_cross.json").read_text()),
            "mode": "per_symbol",
            "param_grid": {
                "fast": {"start": 5, "stop": 7, "step": 1},
                "slow": {"start": 20, "stop": 22, "step": 1},
            },
            "walk_forward": {"enabled": False},
            "metric_for_selection": "sharpe",
        },
    )
    assert sub.status_code == 202
    job_id = sub.json()["job_id"]

    # Drain SSE until done
    with client.stream("GET", f"/jobs/{job_id}/stream") as r:
        assert r.status_code == 200
        events: list[str] = []
        for line in r.iter_lines():
            events.append(line)
            if "event: done" in line:
                break

    meta = client.get(f"/jobs/{job_id}").json()
    assert meta["status"] == "completed"
    assert meta["totals"]["completed"] == meta["totals"]["combos"]

    hm = client.get(f"/jobs/{job_id}/heatmap")
    assert hm.status_code == 200
    table = pq.read_table(io.BytesIO(hm.content)).to_pandas()
    assert {"combo_id", "param_fast", "param_slow", "kpi_sharpe"}.issubset(table.columns)
    assert len(table) == 9  # 3 x 3
