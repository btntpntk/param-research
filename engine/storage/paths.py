from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    workspace: Path

    @property
    def strategies_dir(self) -> Path:
        return self.workspace / "strategies"

    @property
    def indicators_dir(self) -> Path:
        return self.workspace / "indicators"

    @property
    def runs_dir(self) -> Path:
        return self.workspace / "runs"

    @property
    def data_dir(self) -> Path:
        return self.workspace / "data"

    @property
    def yfinance_cache(self) -> Path:
        return self.data_dir / "_yfinance_cache" / "cache.sqlite"

    @property
    def runs_index(self) -> Path:
        return self.runs_dir / "_index.json"

    @property
    def universe_file(self) -> Path:
        return self.workspace / "set100.py"

    def run_dir(self, run_id: str) -> Path:
        return self.runs_dir / run_id

    def ensure(self) -> None:
        for d in (
            self.strategies_dir,
            self.indicators_dir,
            self.runs_dir,
            self.data_dir,
            self.yfinance_cache.parent,
        ):
            d.mkdir(parents=True, exist_ok=True)
