import json
from pathlib import Path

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


def test_full_flow_save_strategy_then_backtest(client):
    body = json.loads((FIX / "ma_cross.json").read_text())
    assert client.put("/strategies/e2e", json=body).status_code == 200
    saved = client.get("/strategies/e2e").json()
    assert saved["name"] == body["name"]

    # Remove the id field before sending to backtest (only backtest-compatible fields)
    strategy_for_backtest = {k: v for k, v in saved.items() if k != "id"}
    bt = client.post(
        "/backtest",
        json={
            "strategy": strategy_for_backtest,
            "params": {"fast": 5, "slow": 20},
            "mode": "per_symbol",
        },
    )
    assert bt.status_code == 200, bt.text
    out = bt.json()
    assert "kpis" in out
    assert "per_symbol" in out
