from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa  # type: ignore[import-untyped]
import pyarrow.parquet as pq  # type: ignore[import-untyped]

from engine.storage.atomic import atomic_write_parquet


class HeatmapWriter:
    """Long-format Parquet writer for optimization heatmaps.

    Batches are buffered in memory and flushed atomically. Each flush rewrites
    the full file (acceptable for ~10k rows — keeps atomicity simple).
    """

    def __init__(self, path: Path, *, param_names: list[str]):
        self._path = Path(path)
        self._param_names = param_names
        self._buffer: list[dict[str, Any]] = []

    def append_batch(self, cells: list[dict[str, Any]]) -> None:
        for cell in cells:
            row: dict[str, Any] = {
                "combo_id": cell["combo_id"],
                "window": cell["window"],
            }
            for n in self._param_names:
                row[f"param_{n}"] = cell["params"][n]
            for k, v in cell["kpis"].items():
                row[f"kpi_{k}"] = v
            self._buffer.append(row)

    def flush(self) -> None:
        if not self._buffer:
            return
        new_df = pd.DataFrame(self._buffer)
        self._buffer = []
        if self._path.exists():
            existing = pq.read_table(self._path).to_pandas()
            combined = pd.concat([existing, new_df], ignore_index=True)
        else:
            combined = new_df
        atomic_write_parquet(self._path, pa.Table.from_pandas(combined, preserve_index=False))
