from pathlib import Path

import pyarrow.parquet as pq

from engine.kpi import KPI_NAMES
from engine.optimizer.heatmap import HeatmapWriter


def test_append_writes_long_format(tmp_path: Path):
    p = tmp_path / "heatmaps.parquet"
    w = HeatmapWriter(p, param_names=["fast", "slow"])
    w.append_batch(
        [
            {
                "combo_id": 0,
                "params": {"fast": 5, "slow": 20},
                "window": "full",
                "kpis": {n: 0.0 for n in KPI_NAMES} | {"sharpe": 1.0},
            },
            {
                "combo_id": 1,
                "params": {"fast": 6, "slow": 20},
                "window": "full",
                "kpis": {n: 0.0 for n in KPI_NAMES} | {"sharpe": 1.5},
            },
        ]
    )
    w.flush()
    t = pq.read_table(p).to_pandas()
    assert {"combo_id", "param_fast", "param_slow", "window", "kpi_sharpe"}.issubset(t.columns)
    assert len(t) == 2


def test_multiple_batches_append(tmp_path: Path):
    p = tmp_path / "h.parquet"
    w = HeatmapWriter(p, param_names=["x"])
    w.append_batch(
        [{"combo_id": 0, "params": {"x": 1}, "window": "full", "kpis": {n: 0.0 for n in KPI_NAMES}}]
    )
    w.flush()
    w.append_batch(
        [{"combo_id": 1, "params": {"x": 2}, "window": "full", "kpis": {n: 0.0 for n in KPI_NAMES}}]
    )
    w.flush()
    t = pq.read_table(p).to_pandas()
    assert len(t) == 2
