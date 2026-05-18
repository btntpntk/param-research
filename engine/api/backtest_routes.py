from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from engine.backtest import BacktestMode, run_backtest
from engine.strategy.model import Strategy

router = APIRouter(prefix="/backtest", tags=["backtest"])


class BacktestBody(BaseModel):
    strategy: dict[str, Any]
    params: dict[str, float | int] = Field(default_factory=dict)
    mode: BacktestMode = BacktestMode.PER_SYMBOL


@router.post("")
def run(request: Request, body: BacktestBody) -> dict[str, Any]:
    state = request.app.state.app_state
    s = Strategy.model_validate(body.strategy)
    prices = state.data.store.snapshot()
    if not prices:
        state.data.warm_all()
        prices = state.data.store.snapshot()
    r = run_backtest(
        s,
        params=dict(body.params),
        prices=prices,
        registry=state.indicators,
        mode=body.mode,
    )
    return {
        "mode": r.mode.value,
        "kpis": r.kpis,
        "per_symbol": r.per_symbol,
        "equity_curve": [{"date": str(d), "value": float(v)} for d, v in r.equity_curve.items()],
    }
