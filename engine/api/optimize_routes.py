from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from engine.optimizer.grid import AxisSpec, GridSpec, GridTooLargeError
from engine.optimizer.job import JobSpec
from engine.optimizer.walk_forward import WalkForwardSpec

router = APIRouter(prefix="/optimize", tags=["optimize"])


class OptimizeBody(BaseModel):
    strategy: dict[str, Any]
    mode: str = "per_symbol"
    param_grid: dict[str, dict[str, float]]
    walk_forward: dict[str, Any] = {}
    metric_for_selection: str = "sharpe"


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def submit(request: Request, body: OptimizeBody) -> dict[str, Any]:
    state = request.app.state.app_state
    prices = state.data.store.snapshot()
    if not prices:
        state.data.warm_all()
        prices = state.data.store.snapshot()
    axes: dict[str, AxisSpec] = {
        k: AxisSpec(start=v["start"], stop=v["stop"], step=v["step"])
        for k, v in body.param_grid.items()
    }
    grid = GridSpec(axes=axes)
    wf_kwargs = {
        k: body.walk_forward[k]
        for k in body.walk_forward
        if k in {"enabled", "train_years", "test_years", "step_months"}
    }
    wf = WalkForwardSpec(**wf_kwargs)
    try:
        job_id = state.jobs.submit(
            JobSpec(
                strategy=body.strategy,
                prices=prices,
                mode=body.mode,
                grid=grid,
                walk_forward=wf,
                metric_for_selection=body.metric_for_selection,
            )
        )
    except (ValueError, GridTooLargeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"job_id": job_id}
