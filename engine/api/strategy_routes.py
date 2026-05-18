from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from engine.strategy.store import StrategyStore

router = APIRouter(prefix="/strategies", tags=["strategies"])


def _store(request: Request) -> StrategyStore:
    return StrategyStore(request.app.state.app_state.paths)


@router.get("")
def list_strategies(request: Request) -> dict[str, Any]:
    items = _store(request).list()
    return {"strategies": items}


@router.get("/{id}")
def get_strategy(request: Request, id: str) -> dict[str, Any]:
    return _store(request).get(id)


@router.put("/{id}")
def put_strategy(request: Request, id: str, body: dict[str, Any]) -> dict[str, Any]:
    _store(request).put(id, body)
    return {"ok": True, "id": id}


@router.delete("/{id}")
def delete_strategy(request: Request, id: str) -> dict[str, Any]:
    _store(request).delete(id)
    return {"ok": True, "id": id}
