from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from engine.storage.atomic import atomic_write_json
from engine.storage.paths import Paths

RunType = Literal["backtest", "optimization"]
RunStatus = Literal["queued", "running", "completed", "cancelled", "interrupted", "error"]


@dataclass(frozen=True)
class RunRecord:
    id: str
    type: RunType
    created_at: str
    strategy_id: str
    status: RunStatus


class RunIndex:
    def __init__(self, paths: Paths):
        self._paths = paths

    def _load(self) -> list[RunRecord]:
        if not self._paths.runs_index.exists():
            return []
        raw = json.loads(self._paths.runs_index.read_text("utf-8"))
        return [RunRecord(**r) for r in raw]

    def _save(self, records: list[RunRecord]) -> None:
        atomic_write_json(self._paths.runs_index, [asdict(r) for r in records])

    def append(self, record: RunRecord) -> None:
        records = self._load()
        records = [r for r in records if r.id != record.id]
        records.append(record)
        self._save(records)

    def list(self) -> list[RunRecord]:
        return sorted(self._load(), key=lambda r: r.created_at, reverse=True)

    def rebuild(self) -> None:
        records: list[RunRecord] = []
        if not self._paths.runs_dir.exists():
            self._save(records)
            return
        for entry in self._paths.runs_dir.iterdir():
            meta = entry / "metadata.json"
            if not meta.is_file():
                continue
            try:
                m = json.loads(meta.read_text("utf-8"))
                snap = m.get("strategy_snapshot") or {}
                records.append(
                    RunRecord(
                        id=m["id"],
                        type=m.get("type", "backtest"),
                        created_at=m["created_at"],
                        strategy_id=snap.get("name", "unknown"),
                        status=m.get("status", "completed"),
                    )
                )
            except (KeyError, json.JSONDecodeError):
                continue
        self._save(records)
