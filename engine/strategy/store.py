from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from engine.storage.atomic import atomic_write_json
from engine.storage.paths import Paths
from engine.strategy.model import Strategy


class StrategyNotFound(Exception):
    pass


class StrategyStore:
    def __init__(self, paths: Paths):
        self._paths = paths

    def _path(self, id_: str) -> Path:
        return self._paths.strategies_dir / f"{id_}.json"

    def put(self, id_: str, body: dict[str, Any]) -> str:
        try:
            Strategy.model_validate(body)
        except Exception as exc:
            raise ValueError(f"Invalid strategy: {exc}") from exc
        atomic_write_json(self._path(id_), {"id": id_, **body})
        return id_

    def get(self, id_: str) -> dict[str, Any]:
        p = self._path(id_)
        if not p.exists():
            raise StrategyNotFound(id_)
        data = json.loads(p.read_text("utf-8"))
        assert isinstance(data, dict)
        return data

    def list(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in sorted(self._paths.strategies_dir.glob("*.json")):
            try:
                out.append(json.loads(p.read_text("utf-8")))
            except json.JSONDecodeError:
                continue
        return out

    def delete(self, id_: str) -> None:
        p = self._path(id_)
        if not p.exists():
            raise StrategyNotFound(id_)
        archive = self._paths.strategies_dir / "_archive"
        archive.mkdir(exist_ok=True)
        target = archive / f"{id_}.{int(time.time())}.json"
        p.rename(target)
