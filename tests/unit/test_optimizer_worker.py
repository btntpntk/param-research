import json
from pathlib import Path

from engine.optimizer.worker import WorkerState, init_worker, run_combo

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def test_run_combo_returns_full_kpi_block(sample_prices):
    s = json.loads((FIX / "ma_cross.json").read_text())
    state = init_worker(strategy=s, prices=sample_prices)
    assert isinstance(state, WorkerState)
    out = run_combo(
        state=state,
        combo_id=0,
        params={"fast": 5, "slow": 20},
        mode="per_symbol",
        window=None,
    )
    assert out["combo_id"] == 0
    assert "kpis" in out
    assert "sharpe" in out["kpis"]


def test_run_combo_isolates_per_combo_errors(sample_prices):
    s = json.loads((FIX / "ma_cross.json").read_text())
    state = init_worker(strategy=s, prices=sample_prices)
    out = run_combo(
        state=state,
        combo_id=1,
        params={"fast": 50, "slow": 5},  # nonsensical (fast >= slow but legal)
        mode="per_symbol",
        window=None,
    )
    # never raises — KPIs returned (could be NaNs)
    assert out["combo_id"] == 1
