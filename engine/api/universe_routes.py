from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/universe", tags=["universe"])


@router.get("")
def get_universe(request: Request) -> dict[str, object]:
    state = request.app.state.app_state
    return {"tickers": state.data.tickers}


@router.post("/reload")
def reload_universe(request: Request) -> dict[str, object]:
    state = request.app.state.app_state
    return {"ok": True, "tickers": state.data.tickers}
