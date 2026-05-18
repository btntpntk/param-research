from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from engine.strategy.errors import CompileError
from engine.strategy.store import StrategyNotFound

log = logging.getLogger(__name__)


def _err(code: str, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details or {}}}


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(StrategyNotFound)
    async def _not_found(_req: Request, exc: StrategyNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content=_err("NOT_FOUND", str(exc), {"id": str(exc)}))

    @app.exception_handler(CompileError)
    async def _compile(_req: Request, exc: CompileError) -> JSONResponse:
        return JSONResponse(status_code=400, content=_err(exc.code, exc.message, exc.details))

    @app.exception_handler(ValidationError)
    async def _validation(_req: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=_err("VALIDATION_ERROR", "Invalid input", {"errors": exc.errors()}),
        )

    @app.exception_handler(ValueError)
    async def _value(_req: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=400, content=_err("VALIDATION_ERROR", str(exc)))

    @app.exception_handler(HTTPException)
    async def _http(_req: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_err("HTTP_ERROR", str(exc.detail)),
        )

    @app.exception_handler(Exception)
    async def _fallback(req: Request, exc: Exception) -> JSONResponse:
        error_id = uuid.uuid4().hex[:12]
        log.exception("Unhandled error [%s] on %s", error_id, req.url.path)
        return JSONResponse(
            status_code=500,
            content=_err("INTERNAL_ERROR", "Server error", {"error_id": error_id}),
        )
