from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from engine.storage.runs import RunIndex

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("")
def list_runs(request: Request) -> dict[str, Any]:
    paths = request.app.state.app_state.paths
    # Rebuild from disk on every read. JobManager doesn't currently append to
    # the catalog when jobs start/finish, so the index drifts. For a local
    # single-user tool with at most a few hundred runs, scanning every
    # metadata.json on each read is milliseconds and removes a whole class of
    # "where did my runs go?" bugs.
    index = RunIndex(paths)
    index.rebuild()
    records = index.list()
    return {"runs": [r.__dict__ for r in records]}


@router.get("/{run_id}")
def get_run(request: Request, run_id: str) -> Any:
    paths = request.app.state.app_state.paths
    meta = paths.run_dir(run_id) / "metadata.json"
    if not meta.exists():
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    with open(meta, encoding="utf-8") as f:
        return json.load(f)


@router.post("/rebuild")
def rebuild(request: Request) -> dict[str, bool]:
    paths = request.app.state.app_state.paths
    RunIndex(paths).rebuild()
    return {"ok": True}
