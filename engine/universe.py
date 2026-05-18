from __future__ import annotations

import importlib.util
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path


class UniverseLoadError(Exception):
    """Raised when set100.py cannot be loaded or violates its contract."""


@dataclass(frozen=True)
class Universe:
    tickers: list[str]
    sectors: dict[str, str] | None


class UniverseLoader:
    def __init__(self, path: Path):
        self._path = Path(path)
        self._cached: Universe | None = None

    def load(self) -> Universe:
        if self._cached is None:
            self._cached = self._import_and_validate()
        return self._cached

    def reload(self) -> Universe:
        self._cached = None
        return self.load()

    def _import_and_validate(self) -> Universe:
        if not self._path.exists():
            raise UniverseLoadError(f"Universe file not found: {self._path}")
        mod_name = f"_universe_test_{uuid.uuid4().hex}"
        spec = importlib.util.spec_from_file_location(mod_name, self._path)
        if spec is None or spec.loader is None:
            raise UniverseLoadError(f"Cannot import {self._path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            raise UniverseLoadError(f"Error executing {self._path}: {exc}") from exc

        tickers = getattr(module, "TICKERS", None)
        if tickers is None:
            raise UniverseLoadError("set100.py must define TICKERS")
        if not isinstance(tickers, list) or not all(isinstance(t, str) for t in tickers):
            raise UniverseLoadError("TICKERS must be a list of strings")

        sectors = getattr(module, "SECTORS", None)
        if sectors is not None and not (
            isinstance(sectors, dict)
            and all(isinstance(k, str) and isinstance(v, str) for k, v in sectors.items())
        ):
            raise UniverseLoadError("SECTORS, if present, must be a dict[str, str]")
        return Universe(tickers=list(tickers), sectors=sectors)
