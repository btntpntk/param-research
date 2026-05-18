from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/data", tags=["data"])


@router.post("/refresh")
def refresh(request: Request) -> dict[str, object]:
    state = request.app.state.app_state
    state.data.refresh()
    return {"ok": True}


@router.get("/status")
def status(request: Request) -> dict[str, object]:
    state = request.app.state.app_state
    s = state.data.status()
    return {
        "configured": s.configured,
        "loaded": s.loaded,
        "errored": s.errored,
        "unloaded": s.unloaded,
        "tickers": {
            t: {
                "last_fetched": ts.last_fetched.isoformat() if ts.last_fetched else None,
                "rows": ts.rows,
                "error": ts.error,
            }
            for t, ts in s.tickers.items()
        },
    }
