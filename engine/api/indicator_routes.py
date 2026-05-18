from __future__ import annotations

import numpy as np
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from engine.indicators.loader import UserIndicatorError, load_user_indicator
from engine.storage.atomic import atomic_write_bytes

router = APIRouter(prefix="/indicators", tags=["indicators"])


class PutIndicatorBody(BaseModel):
    source: str


@router.get("")
def list_indicators(request: Request) -> dict[str, list[dict[str, object]]]:
    reg = request.app.state.app_state.indicators
    out = []
    for s in reg.list():
        out.append(
            {
                "name": s.name,
                "category": s.category,
                "inputs": [{"name": i.name, "kind": i.kind} for i in s.inputs],
                "params": [
                    {"name": p.name, "type": p.type, "default": p.default, "range": list(p.range)}
                    for p in s.params
                ],
                "outputs": s.outputs,
            }
        )
    return {"indicators": out}


@router.get("/{name}")
def get_indicator(request: Request, name: str) -> dict[str, str | None]:
    reg = request.app.state.app_state.indicators
    if not reg.has(name):
        raise HTTPException(status_code=404, detail=f"Indicator {name} not found")
    paths = request.app.state.app_state.paths
    src_path = paths.indicators_dir / f"{name}.py"
    return {
        "name": name,
        "source": src_path.read_text("utf-8") if src_path.exists() else None,
    }


@router.put("/{name}")
def put_indicator(request: Request, name: str, body: PutIndicatorBody) -> dict[str, str | float]:
    state = request.app.state.app_state
    if state.indicators.has(name):
        state.indicators.unregister(name)
    target = state.paths.indicators_dir / f"{name}.py"
    atomic_write_bytes(target, body.source.encode("utf-8"))
    try:
        loaded, took = load_user_indicator(
            target,
            registry=state.indicators,
            smoke_input=np.arange(500, dtype=float),
        )
    except UserIndicatorError as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"name": loaded, "smoke_seconds": took}


@router.delete("/{name}")
def delete_indicator(request: Request, name: str) -> dict[str, bool]:
    state = request.app.state.app_state
    target = state.paths.indicators_dir / f"{name}.py"
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"User indicator {name} not found")
    state.indicators.unregister(name)
    target.unlink()
    return {"ok": True}
