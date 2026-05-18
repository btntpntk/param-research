from __future__ import annotations

from collections.abc import Callable

from fastapi import FastAPI

from engine.api.deps import AppState
from engine.api.errors import install_handlers


def build_app(state_factory: Callable[[], AppState]) -> FastAPI:
    app = FastAPI(title="Quant Research Platform")
    app.state.app_state = state_factory()
    install_handlers(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    from engine.api import (
        backtest_routes,
        data_routes,
        indicator_routes,
        job_routes,
        optimize_routes,
        run_routes,
        strategy_routes,
        universe_routes,
    )

    app.include_router(universe_routes.router)
    app.include_router(data_routes.router)
    app.include_router(indicator_routes.router)
    app.include_router(strategy_routes.router)
    app.include_router(backtest_routes.router)
    app.include_router(optimize_routes.router)
    app.include_router(job_routes.router)
    app.include_router(run_routes.router)
    return app


def get_state(app: FastAPI) -> AppState:
    return app.state.app_state  # type: ignore[no-any-return]
