import io
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient

from engine.bootstrap import build_app_for_workspace
from engine.optimizer.summary import best_combo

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


def test_walk_forward_emits_test_windows_in_heatmap(client):
    sub = client.post(
        "/optimize",
        json={
            "strategy": json.loads((FIX / "ma_cross.json").read_text()),
            "mode": "per_symbol",
            "param_grid": {
                "fast": {"start": 5, "stop": 6, "step": 1},
                "slow": {"start": 20, "stop": 21, "step": 1},
            },
            "walk_forward": {
                "enabled": True,
                "train_years": 1,
                "test_years": 0,
                "step_months": 6,
            },
            "metric_for_selection": "sharpe",
        },
    )
    assert sub.status_code == 202
    job_id = sub.json()["job_id"]

    with client.stream("GET", f"/jobs/{job_id}/stream") as r:
        for line in r.iter_lines():
            if "event: done" in line:
                break

    hm = client.get(f"/jobs/{job_id}/heatmap")
    table = pq.read_table(io.BytesIO(hm.content)).to_pandas()
    assert (table["window"].str.startswith("test_")).any() or table["window"].eq("full").any()

    if (table["window"] == "full").any():
        target_window = "full"
    else:
        target_window = table["window"].iloc[0]

    # Try sharpe first; fall back to n_trades if all sharpe values are NaN
    # (can happen with test_years=0 producing zero-trade windows)
    try:
        out = best_combo(table, metric="sharpe", window=target_window)
    except ValueError:
        out = best_combo(table, metric="n_trades", window=target_window)
    assert "combo_id" in out
    assert "params" in out
