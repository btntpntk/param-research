from __future__ import annotations

from typing import Any, cast

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
def list_jobs(request: Request) -> dict[str, Any]:
    state = request.app.state.app_state
    return {
        "jobs": [{"id": jid, **state.jobs.metadata(jid)} for jid in list(state.jobs._jobs.keys())]
    }


@router.get("/{job_id}")
def get_job(request: Request, job_id: str) -> dict[str, Any]:
    state = request.app.state.app_state
    try:
        return cast(dict[str, Any], state.jobs.metadata(job_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found") from exc


@router.get("/{job_id}/stream")
async def stream(request: Request, job_id: str) -> StreamingResponse:
    state = request.app.state.app_state
    if job_id not in state.jobs._jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return StreamingResponse(state.jobs.stream(job_id), media_type="text/event-stream")


@router.get("/{job_id}/heatmap")
def heatmap(request: Request, job_id: str) -> FileResponse:
    state = request.app.state.app_state
    p = state.paths.run_dir(job_id) / "heatmaps.parquet"
    if not p.exists():
        raise HTTPException(status_code=404, detail=f"No heatmap for {job_id}")
    return FileResponse(p, media_type="application/octet-stream", filename="heatmaps.parquet")


@router.delete("/{job_id}")
def cancel(request: Request, job_id: str) -> dict[str, Any]:
    state = request.app.state.app_state
    try:
        state.jobs.cancel(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found") from exc
    return {"ok": True, "id": job_id}
