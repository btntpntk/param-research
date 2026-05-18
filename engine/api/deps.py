from __future__ import annotations

from dataclasses import dataclass

from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths


@dataclass
class AppState:
    paths: Paths
    data: DataService
    indicators: IndicatorRegistry
    jobs: JobManager
