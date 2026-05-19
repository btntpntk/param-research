from __future__ import annotations

import asyncio
import datetime as dt
import multiprocessing as mp
import queue as stdlib_queue
import threading
import uuid
from collections.abc import AsyncIterator
from concurrent.futures import Future, ProcessPoolExecutor
from dataclasses import dataclass
from typing import Any

import pandas as pd

from engine.optimizer.grid import GridSpec, expand_grid, grid_size
from engine.optimizer.heatmap import HeatmapWriter
from engine.optimizer.sse import SSEEvent, format_sse
from engine.optimizer.walk_forward import WalkForwardSpec, build_windows
from engine.optimizer.worker import init_worker, run_combo
from engine.storage.atomic import atomic_write_json
from engine.storage.paths import Paths
from engine.storage.snapshot import freeze_strategy, hash_prices

# ---------------------------------------------------------------------------
# Module-level worker state (one dict per process in the ProcessPool)
# ---------------------------------------------------------------------------

_WORKER_STATE: dict[str, Any] = {}


def _worker_init(strategy: dict[str, Any], prices: dict[str, pd.DataFrame]) -> None:
    """Called once per ProcessPool worker process to initialise reusable state."""
    _WORKER_STATE["s"] = init_worker(strategy=strategy, prices=prices)


def _worker_run(
    combo_id: int,
    params: dict[str, int | float],
    mode: str,
    window: tuple[pd.Timestamp, pd.Timestamp] | None,
) -> dict[str, Any]:
    """Execute one parameter combination in a worker process."""
    return run_combo(
        state=_WORKER_STATE["s"],
        combo_id=combo_id,
        params=params,
        mode=mode,
        window=window,
    )


# ---------------------------------------------------------------------------
# Public API types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class JobSpec:
    strategy: dict[str, Any]
    prices: dict[str, pd.DataFrame]
    mode: str
    grid: GridSpec
    walk_forward: WalkForwardSpec
    metric_for_selection: str
    max_positions: int = 10


# ---------------------------------------------------------------------------
# Internal job state
# ---------------------------------------------------------------------------

_SENTINEL = b"__END__"


@dataclass
class _Job:
    id: str
    pool: ProcessPoolExecutor
    futures: list[Future[dict[str, Any]]]
    # Thread-safe queue — bridges the drain thread → async consumers
    queue: stdlib_queue.Queue[bytes]
    total: int
    completed: int = 0
    cancelled: bool = False


# ---------------------------------------------------------------------------
# JobManager
# ---------------------------------------------------------------------------


class JobManager:
    def __init__(self, paths: Paths, max_workers: int | None = None):
        self._paths = paths
        self._max_workers = max_workers or max(1, mp.cpu_count() - 1)
        self._jobs: dict[str, _Job] = {}
        self._meta: dict[str, dict[str, Any]] = {}

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def submit(self, spec: JobSpec) -> str:
        # Validate the strategy synchronously in the parent process. Doing this
        # in a ProcessPoolExecutor initializer would crash a worker on bad input
        # and break the whole pool — caller would see a confusing 500 instead
        # of a clean 400. Catch errors here and bubble as ValueError.
        from engine.strategy.model import Strategy

        try:
            Strategy.model_validate(spec.strategy)
        except Exception as exc:
            raise ValueError(f"Invalid strategy: {exc}") from exc

        job_id = self._new_id()
        run_dir = self._paths.run_dir(job_id)
        run_dir.mkdir(parents=True, exist_ok=True)

        # Validate grid size
        try:
            total = grid_size(spec.grid)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc

        from engine.config import Settings

        cap = Settings().max_grid_combos
        if total > cap:
            from engine.optimizer.grid import GridTooLargeError

            raise GridTooLargeError(f"grid has {total} combos > limit {cap}")
        if total == 0:
            total = 1

        param_names = list(spec.grid.axes.keys()) or ["__default__"]

        meta: dict[str, Any] = {
            "id": job_id,
            "type": "optimization",
            "created_at": dt.datetime.now(dt.UTC).isoformat(),
            "status": "queued",
            "duration_seconds": 0.0,
            "strategy_snapshot": freeze_strategy(spec.strategy),
            "param_grid": {n: dict(spec.grid.axes[n]) for n in param_names if n != "__default__"},
            "walk_forward": spec.walk_forward.__dict__,
            "universe_snapshot": sorted(spec.prices.keys()),
            "data_snapshot_hash": hash_prices(spec.prices),
            "engine_version": "0.1.0",
            "totals": {"combos": total, "completed": 0, "failed": 0},
            "summary": None,
        }
        atomic_write_json(run_dir / "metadata.json", meta)
        self._meta[job_id] = meta

        # Build windows for walk-forward (or a single None for full-period)
        windows = (
            build_windows(
                pd.DatetimeIndex(next(iter(spec.prices.values())).index),
                spec.walk_forward,
            )
            if spec.walk_forward.enabled
            else [None]
        )

        # Create ProcessPoolExecutor with per-process initializer
        pool = ProcessPoolExecutor(
            max_workers=self._max_workers,
            initializer=_worker_init,
            initargs=(spec.strategy, spec.prices),
        )

        # Submit all futures to the pool
        futures: list[Future[dict[str, Any]]] = []
        for _combo_id, params in expand_grid(spec.grid, max_combos=total):
            for w in windows:
                window: tuple[pd.Timestamp, pd.Timestamp] | None = (
                    (w.test_start, w.test_end) if w is not None else None
                )
                fut = pool.submit(_worker_run, _combo_id, params, spec.mode, window)
                futures.append(fut)

        # Use a thread-safe stdlib queue for drain → async bridging
        q: stdlib_queue.Queue[bytes] = stdlib_queue.Queue()
        job = _Job(
            id=job_id,
            pool=pool,
            futures=futures,
            queue=q,
            total=len(futures),
        )
        self._jobs[job_id] = job

        meta["status"] = "running"
        atomic_write_json(run_dir / "metadata.json", meta)

        # Start background drain thread
        threading.Thread(
            target=self._drain,
            args=(job, spec),
            daemon=True,
        ).start()

        return job_id

    async def stream(self, job_id: str) -> AsyncIterator[str]:
        """Yield SSE-formatted strings from the job's result queue."""
        job = self._jobs[job_id]
        loop = asyncio.get_event_loop()
        while True:
            # Bridge blocking queue.get() into async without blocking the event loop
            chunk: bytes = await loop.run_in_executor(None, job.queue.get)
            if chunk == _SENTINEL:
                return
            yield chunk.decode("utf-8")

    def metadata(self, job_id: str) -> dict[str, Any]:
        return dict(self._meta[job_id])

    def cancel(self, job_id: str) -> None:
        job = self._jobs[job_id]
        job.cancelled = True
        for fut in job.futures:
            fut.cancel()
        self._meta[job_id]["status"] = "cancelled"

    # ------------------------------------------------------------------
    # Internal drain logic (runs in a background daemon thread)
    # ------------------------------------------------------------------

    def _drain(self, job: _Job, spec: JobSpec) -> None:
        start = dt.datetime.now()
        run_dir = self._paths.run_dir(job.id)

        param_names = list(spec.grid.axes.keys()) or ["__default__"]

        writer = HeatmapWriter(
            run_dir / "heatmaps.parquet",
            param_names=param_names,
        )

        # Determine window labels that correspond to each future (in order)
        if spec.walk_forward.enabled:
            windows_list = build_windows(
                pd.DatetimeIndex(next(iter(spec.prices.values())).index),
                spec.walk_forward,
            )
            window_labels = [w.label for w in windows_list]
        else:
            window_labels = ["full"]

        # Emit the "started" event immediately
        job.queue.put(
            format_sse(
                SSEEvent("started", {"total_combos": job.total, "n_workers": self._max_workers})
            ).encode("utf-8")
        )

        batch: list[dict[str, Any]] = []
        failed = 0
        n_windows = len(window_labels)

        for i, fut in enumerate(job.futures):
            if job.cancelled:
                break
            try:
                cell = fut.result()
            except Exception as exc:
                cell = {
                    "combo_id": -1,
                    "params": {},
                    "kpis": {},
                    "error": str(exc),
                }

            # Assign window label by cycling through known windows
            cell["window"] = window_labels[i % n_windows]

            if cell.get("error"):
                failed += 1

            # Ensure params dict is never empty (fill defaults for heatmap schema)
            if not cell["params"]:
                cell["params"] = {n: 0 for n in param_names}

            batch.append(cell)
            job.completed += 1

            payload = {
                "combo_id": cell["combo_id"],
                "params": cell["params"],
                "kpis": cell["kpis"],
            }
            job.queue.put(format_sse(SSEEvent("cell", payload)).encode("utf-8"))

            # Flush heatmap in batches of 50 or on final cell
            if len(batch) >= 50 or job.completed == job.total:
                writer.append_batch(batch)
                writer.flush()
                batch.clear()

        # Flush any remaining cells after early exit (cancelled)
        if batch:
            writer.append_batch(batch)
            writer.flush()

        # Update final metadata
        meta = self._meta[job.id]
        meta["totals"]["completed"] = job.completed
        meta["totals"]["failed"] = failed
        meta["status"] = "cancelled" if job.cancelled else "completed"
        meta["duration_seconds"] = (dt.datetime.now() - start).total_seconds()
        atomic_write_json(run_dir / "metadata.json", meta)

        # Emit "done" event then sentinel
        job.queue.put(format_sse(SSEEvent("done", {"run_dir": str(run_dir)})).encode("utf-8"))
        job.queue.put(_SENTINEL)

        job.pool.shutdown(wait=False)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _new_id(self) -> str:
        today = dt.datetime.now().strftime("%Y-%m-%d")
        suffix = uuid.uuid4().hex[:6]
        return f"opt_{today}_{suffix}"
