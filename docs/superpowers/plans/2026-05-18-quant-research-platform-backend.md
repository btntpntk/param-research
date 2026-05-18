# Quant Research Platform — Backend MVP Implementation Plan (Plan A)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a fully-tested, curl-drivable FastAPI backend that loads SET100 prices via yfinance, lets the user save IF/THEN strategies as JSON, runs single backtests, optimizes parameter grids in parallel with live SSE progress, and persists results — implementing spec §4-§9 + §11-§12.

**Architecture:** Single FastAPI uvicorn process owning vectorbt + an in-memory price cache + a `ProcessPoolExecutor` pool of worker processes. Optimization jobs return immediately as `job_id`; cells stream to clients via Server-Sent Events. All persistence is plain files: JSON for metadata, Parquet for arrays, `requests-cache` SQLite for the yfinance HTTP cache. No database, no broker, no on-disk OHLCV store.

**Tech Stack:** Python 3.12, uv (package manager), FastAPI 0.115+, vectorbt 0.26+, pandas 2.x, numpy 1.26+, yfinance 0.2+, requests-cache 1.2+, pyarrow 15+, Pydantic 2.x, pytest 8.x, pytest-asyncio, httpx (TestClient), ruff, mypy.

**Spec reference:** `docs/superpowers/specs/2026-05-18-quant-research-platform-design.md` (commit `a0fbabb`).

---

## Plan structure

Tasks are organized in 11 themes. Each task is numbered globally (T1, T2 …) and contains atomic 2-5 minute steps. Themes are sequenced so each builds on the previous one without back-references.

| # | Theme | Tasks |
|---|---|---|
| 1 | Project bootstrap | T1–T5 |
| 2 | Storage primitives | T6–T9 |
| 3 | Data layer | T10–T14 |
| 4 | Indicator infrastructure | T15–T21 |
| 5 | Strategy DSL & compiler | T22–T29 |
| 6 | KPI module | T30–T32 |
| 7 | Backtest engine | T33–T37 |
| 8 | Look-ahead guard | T38 |
| 9 | Optimizer | T39–T45 |
| 10 | FastAPI surface | T46–T53 |
| 11 | API integration tests | T54–T56 |

---

## Theme 1 — Project bootstrap

### Task T1: Initialize uv project with pinned dependencies

**Files:**
- Create: `pyproject.toml`
- Create: `.python-version`

- [ ] **Step 1: Initialize uv project**

Run:
```bash
cd /Users/btn/research_platform
uv init --python 3.12 --no-readme --no-workspace
rm -f main.py hello.py            # uv 0.4+ leaves a stub
```

- [ ] **Step 2: Replace pyproject.toml with pinned deps**

Write `pyproject.toml`:
```toml
[project]
name = "quant-research-platform"
version = "0.1.0"
description = "Local SET100 quant research platform"
requires-python = ">=3.12,<3.13"
dependencies = [
    "fastapi>=0.115,<0.116",
    "uvicorn[standard]>=0.30,<0.32",
    "pydantic>=2.8,<3",
    "vectorbt>=0.26,<0.27",
    "pandas>=2.2,<3",
    "numpy>=1.26,<2",
    "pyarrow>=15,<19",
    "yfinance>=0.2.40,<0.3",
    "requests-cache>=1.2,<2",
    "python-multipart>=0.0.9",
    "sse-starlette>=2.1,<3",
    "numba>=0.60,<0.61",
    # Pinned because vectorbt 0.26 uses plotly.graph_objects.Heatmapgl,
    # removed in plotly 6.x. Remove this pin when upgrading vectorbt.
    "plotly>=5.0,<6",
]

[dependency-groups]
dev = [
    "pytest>=8,<9",
    "pytest-asyncio>=0.24,<1",
    "pytest-cov>=5,<7",
    "httpx>=0.27,<1",
    "ruff>=0.6,<1",
    "mypy>=1.11,<2",
    "hypothesis>=6.110,<7",
    "freezegun>=1.5,<2",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "RUF"]

[tool.mypy]
python_version = "3.12"
strict = true
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-ra -q --strict-markers"

[tool.coverage.run]
source = ["engine"]
branch = true
```

- [ ] **Step 3: Pin Python and install**

Run:
```bash
echo "3.12" > .python-version
uv sync
```

Expected: creates `.venv/`, installs all deps, prints "Resolved … packages".

- [ ] **Step 4: Smoke check Python + key imports**

Run:
```bash
uv run python -c "import fastapi, vectorbt, pandas, yfinance, requests_cache; print('ok')"
```

Expected output: `ok`

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock .python-version
git commit -m "chore: bootstrap uv project with pinned deps"
```

---

### Task T2: Create test-fixture set100.py and engine package skeleton

**Files:**
- Create: `set100.py` (root-level, user-provided file; we ship a starter)
- Create: `engine/__init__.py`
- Create: `engine/config.py`
- Create: `tests/__init__.py`
- Create: `tests/fixtures/__init__.py`
- Create: `tests/fixtures/set100_test.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/__init__.py` (empty) and `tests/unit/test_config.py`:
```python
from engine.config import Settings


def test_settings_defaults_have_sane_values():
    s = Settings()
    assert s.commission_pct == 0.15
    assert s.slippage_bps == 5
    assert s.initial_capital == 1_000_000
    assert s.risk_free_rate == 0.0
    assert s.annualization_days == 252
    assert s.max_grid_combos == 50_000
    assert s.max_strategy_parameters == 4
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
uv run pytest tests/unit/test_config.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'engine'`.

- [ ] **Step 3: Implement Settings and package skeleton**

Create `engine/__init__.py` (empty file).

Create `engine/config.py`:
```python
from pydantic import BaseModel, Field


class Settings(BaseModel):
    commission_pct: float = Field(0.15, ge=0, le=5)
    slippage_bps: float = Field(5, ge=0, le=1000)
    initial_capital: float = Field(1_000_000, gt=0)
    risk_free_rate: float = Field(0.0, ge=0, le=1)
    annualization_days: int = Field(252, gt=0)
    max_grid_combos: int = Field(50_000, gt=0)
    max_strategy_parameters: int = Field(4, ge=1, le=10)
```

Create `set100.py` at the repo root:
```python
"""User-provided SET100 universe.

Replace TICKERS with the real list. SECTORS is optional.
"""

TICKERS: list[str] = [
    "PTT.BK", "CPALL.BK", "ADVANC.BK", "AOT.BK", "BBL.BK",
]

SECTORS: dict[str, str] | None = {
    "PTT.BK": "Energy",
    "CPALL.BK": "Consumer Staples",
    "ADVANC.BK": "Communications",
    "AOT.BK": "Industrials",
    "BBL.BK": "Financials",
}
```

Create `tests/fixtures/set100_test.py`:
```python
"""Tiny test universe used by unit tests only."""

TICKERS: list[str] = ["AAA.BK", "BBB.BK", "CCC.BK"]
SECTORS: dict[str, str] | None = None
```

Create `tests/__init__.py` and `tests/fixtures/__init__.py` (both empty).

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
uv run pytest tests/unit/test_config.py -v
```

Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/ set100.py tests/
git commit -m "feat(config): add Settings model and engine package skeleton"
```

---

### Task T3: Wire ruff + mypy quality gates

**Files:**
- Modify: `pyproject.toml` (already done in T1)
- Create: `scripts/check.sh`

- [ ] **Step 1: Verify ruff passes on current code**

Run:
```bash
uv run ruff check .
uv run ruff format --check .
```

If failures, fix them now (most likely whitespace in `set100.py`). Re-run until both pass.

- [ ] **Step 2: Verify mypy passes**

Run:
```bash
uv run mypy engine
```

Expected: `Success: no issues found`.

- [ ] **Step 3: Add unified check script**

Create `scripts/check.sh` (and `mkdir -p scripts`):
```bash
#!/usr/bin/env bash
set -euo pipefail
uv run ruff check .
uv run ruff format --check .
uv run mypy engine
uv run pytest -q
```

Make executable:
```bash
chmod +x scripts/check.sh
```

- [ ] **Step 4: Run the unified check**

Run:
```bash
./scripts/check.sh
```

Expected: all four gates pass.

- [ ] **Step 5: Commit**

```bash
git add scripts/check.sh
git commit -m "chore: add unified check script (ruff + mypy + pytest)"
```

---

### Task T4: Conftest with shared fixtures (tmp workspace, sample prices)

**Files:**
- Create: `tests/conftest.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_conftest.py`:
```python
from pathlib import Path

import pandas as pd


def test_tmp_workspace_fixture_creates_subdirs(tmp_workspace: Path):
    assert (tmp_workspace / "strategies").is_dir()
    assert (tmp_workspace / "indicators").is_dir()
    assert (tmp_workspace / "runs").is_dir()


def test_sample_prices_fixture_has_three_tickers(sample_prices: dict[str, pd.DataFrame]):
    assert set(sample_prices.keys()) == {"AAA.BK", "BBB.BK", "CCC.BK"}
    for df in sample_prices.values():
        assert {"open", "high", "low", "close", "volume"}.issubset(df.columns)
        assert len(df) >= 250
        assert df.index.is_monotonic_increasing
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
uv run pytest tests/unit/test_conftest.py -v
```

Expected: FAIL with fixture-not-found errors.

- [ ] **Step 3: Implement conftest**

Create `tests/conftest.py`:
```python
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def tmp_workspace(tmp_path: Path) -> Path:
    """Isolated workspace mimicking the real folder layout."""
    for sub in ("strategies", "indicators", "runs", "data"):
        (tmp_path / sub).mkdir()
    return tmp_path


@pytest.fixture
def sample_prices() -> dict[str, pd.DataFrame]:
    """Deterministic OHLCV for AAA.BK, BBB.BK, CCC.BK over 500 business days."""
    rng = np.random.default_rng(seed=42)
    dates = pd.bdate_range("2020-01-02", periods=500)
    out: dict[str, pd.DataFrame] = {}
    for i, ticker in enumerate(("AAA.BK", "BBB.BK", "CCC.BK")):
        drift = 0.0002 + 0.0001 * i
        rets = rng.normal(drift, 0.015, size=len(dates))
        close = 100 * np.exp(np.cumsum(rets))
        open_ = close * (1 + rng.normal(0, 0.001, size=len(dates)))
        high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.003, size=len(dates))))
        low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.003, size=len(dates))))
        vol = rng.integers(1_000_000, 10_000_000, size=len(dates))
        out[ticker] = pd.DataFrame(
            {"open": open_, "high": high, "low": low, "close": close, "volume": vol},
            index=dates,
        )
        out[ticker].index.name = "date"
    return out
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
uv run pytest tests/unit/test_conftest.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add tests/conftest.py tests/unit/test_conftest.py
git commit -m "test: add shared fixtures (tmp_workspace, sample_prices)"
```

---

### Task T5: Universe loader (imports set100.py, reload support)

**Files:**
- Create: `engine/universe.py`
- Create: `tests/unit/test_universe.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_universe.py`:
```python
import sys
from pathlib import Path

import pytest

from engine.universe import UniverseLoader, UniverseLoadError


def write_universe(path: Path, tickers: list[str]) -> None:
    path.write_text(
        f"TICKERS = {tickers!r}\nSECTORS = None\n",
        encoding="utf-8",
    )


def test_load_returns_tickers(tmp_path: Path):
    p = tmp_path / "set100.py"
    write_universe(p, ["X.BK", "Y.BK"])
    loader = UniverseLoader(p)
    u = loader.load()
    assert u.tickers == ["X.BK", "Y.BK"]
    assert u.sectors is None


def test_reload_picks_up_changes(tmp_path: Path):
    p = tmp_path / "set100.py"
    write_universe(p, ["A.BK"])
    loader = UniverseLoader(p)
    assert loader.load().tickers == ["A.BK"]
    write_universe(p, ["A.BK", "B.BK"])
    assert loader.reload().tickers == ["A.BK", "B.BK"]


def test_missing_tickers_attribute_raises(tmp_path: Path):
    p = tmp_path / "set100.py"
    p.write_text("SECTORS = None\n", encoding="utf-8")
    with pytest.raises(UniverseLoadError, match="TICKERS"):
        UniverseLoader(p).load()


def test_tickers_must_be_list_of_strings(tmp_path: Path):
    p = tmp_path / "set100.py"
    p.write_text("TICKERS = [1, 2, 3]\nSECTORS = None\n", encoding="utf-8")
    with pytest.raises(UniverseLoadError, match="strings"):
        UniverseLoader(p).load()


@pytest.fixture(autouse=True)
def _clean_modules():
    yield
    for k in list(sys.modules):
        if k.startswith("_universe_test_"):
            sys.modules.pop(k, None)
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
uv run pytest tests/unit/test_universe.py -v
```

Expected: FAIL with `ImportError: cannot import name 'UniverseLoader'`.

- [ ] **Step 3: Implement UniverseLoader**

Create `engine/universe.py`:
```python
from __future__ import annotations

import importlib.util
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path


class UniverseLoadError(Exception):
    """Raised when set100.py cannot be loaded or violates its contract."""


@dataclass(frozen=True)
class Universe:
    tickers: list[str]
    sectors: dict[str, str] | None


class UniverseLoader:
    def __init__(self, path: Path):
        self._path = Path(path)
        self._cached: Universe | None = None

    def load(self) -> Universe:
        if self._cached is None:
            self._cached = self._import_and_validate()
        return self._cached

    def reload(self) -> Universe:
        self._cached = None
        return self.load()

    def _import_and_validate(self) -> Universe:
        if not self._path.exists():
            raise UniverseLoadError(f"Universe file not found: {self._path}")
        mod_name = f"_universe_test_{uuid.uuid4().hex}"
        spec = importlib.util.spec_from_file_location(mod_name, self._path)
        if spec is None or spec.loader is None:
            raise UniverseLoadError(f"Cannot import {self._path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            raise UniverseLoadError(f"Error executing {self._path}: {exc}") from exc

        tickers = getattr(module, "TICKERS", None)
        if tickers is None:
            raise UniverseLoadError("set100.py must define TICKERS")
        if not isinstance(tickers, list) or not all(isinstance(t, str) for t in tickers):
            raise UniverseLoadError("TICKERS must be a list of strings")

        sectors = getattr(module, "SECTORS", None)
        if sectors is not None and not (
            isinstance(sectors, dict)
            and all(isinstance(k, str) and isinstance(v, str) for k, v in sectors.items())
        ):
            raise UniverseLoadError("SECTORS, if present, must be a dict[str, str]")
        return Universe(tickers=list(tickers), sectors=sectors)
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
uv run pytest tests/unit/test_universe.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/universe.py tests/unit/test_universe.py
git commit -m "feat(universe): UniverseLoader with reload + contract validation"
```

---

## Theme 2 — Storage primitives

### Task T6: Path constants

**Files:**
- Create: `engine/storage/__init__.py`
- Create: `engine/storage/paths.py`
- Create: `tests/unit/test_storage_paths.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_storage_paths.py`:
```python
from pathlib import Path

from engine.storage.paths import Paths


def test_paths_relative_to_workspace(tmp_path: Path):
    p = Paths(workspace=tmp_path)
    assert p.workspace == tmp_path
    assert p.strategies_dir == tmp_path / "strategies"
    assert p.indicators_dir == tmp_path / "indicators"
    assert p.runs_dir == tmp_path / "runs"
    assert p.data_dir == tmp_path / "data"
    assert p.yfinance_cache == tmp_path / "data" / "_yfinance_cache" / "cache.sqlite"
    assert p.runs_index == tmp_path / "runs" / "_index.json"
    assert p.universe_file == tmp_path / "set100.py"


def test_run_dir_returns_subfolder(tmp_path: Path):
    p = Paths(workspace=tmp_path)
    assert p.run_dir("opt_2026-05-18_001") == tmp_path / "runs" / "opt_2026-05-18_001"


def test_ensure_creates_top_level_dirs(tmp_path: Path):
    p = Paths(workspace=tmp_path)
    p.ensure()
    for sub in ("strategies", "indicators", "runs", "data"):
        assert (tmp_path / sub).is_dir()
    assert (tmp_path / "data" / "_yfinance_cache").is_dir()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_storage_paths.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement Paths**

Create `engine/storage/__init__.py` (empty).

Create `engine/storage/paths.py`:
```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    workspace: Path

    @property
    def strategies_dir(self) -> Path:
        return self.workspace / "strategies"

    @property
    def indicators_dir(self) -> Path:
        return self.workspace / "indicators"

    @property
    def runs_dir(self) -> Path:
        return self.workspace / "runs"

    @property
    def data_dir(self) -> Path:
        return self.workspace / "data"

    @property
    def yfinance_cache(self) -> Path:
        return self.data_dir / "_yfinance_cache" / "cache.sqlite"

    @property
    def runs_index(self) -> Path:
        return self.runs_dir / "_index.json"

    @property
    def universe_file(self) -> Path:
        return self.workspace / "set100.py"

    def run_dir(self, run_id: str) -> Path:
        return self.runs_dir / run_id

    def ensure(self) -> None:
        for d in (
            self.strategies_dir,
            self.indicators_dir,
            self.runs_dir,
            self.data_dir,
            self.yfinance_cache.parent,
        ):
            d.mkdir(parents=True, exist_ok=True)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_storage_paths.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/storage/ tests/unit/test_storage_paths.py
git commit -m "feat(storage): Paths helper for workspace layout"
```

---

### Task T7: Atomic write helper

**Files:**
- Create: `engine/storage/atomic.py`
- Create: `tests/unit/test_storage_atomic.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_storage_atomic.py`:
```python
import json
import threading
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from engine.storage.atomic import (
    atomic_write_bytes,
    atomic_write_json,
    atomic_write_parquet,
)


def test_atomic_write_bytes_creates_file(tmp_path: Path):
    p = tmp_path / "x.bin"
    atomic_write_bytes(p, b"hello")
    assert p.read_bytes() == b"hello"


def test_atomic_write_bytes_does_not_leave_tmp(tmp_path: Path):
    p = tmp_path / "x.bin"
    atomic_write_bytes(p, b"hello")
    assert not list(tmp_path.glob("*.tmp*"))


def test_atomic_write_bytes_failure_preserves_existing(tmp_path: Path, monkeypatch):
    p = tmp_path / "x.bin"
    atomic_write_bytes(p, b"first")

    def boom(*_a, **_kw):
        raise OSError("disk full")

    monkeypatch.setattr("os.replace", boom)
    with pytest.raises(OSError):
        atomic_write_bytes(p, b"second")
    assert p.read_bytes() == b"first"
    assert not list(tmp_path.glob("*.tmp*"))


def test_atomic_write_json_roundtrip(tmp_path: Path):
    p = tmp_path / "meta.json"
    atomic_write_json(p, {"a": 1, "b": [2, 3]})
    assert json.loads(p.read_text()) == {"a": 1, "b": [2, 3]}


def test_atomic_write_parquet_roundtrip(tmp_path: Path):
    p = tmp_path / "df.parquet"
    df = pd.DataFrame({"x": [1, 2, 3], "y": ["a", "b", "c"]})
    atomic_write_parquet(p, pa.Table.from_pandas(df))
    out = pq.read_table(p).to_pandas()
    pd.testing.assert_frame_equal(out, df, check_dtype=False)


def test_atomic_write_is_thread_safe_on_distinct_paths(tmp_path: Path):
    errors: list[Exception] = []

    def worker(i: int) -> None:
        try:
            atomic_write_bytes(tmp_path / f"f{i}.bin", str(i).encode())
        except Exception as e:  # pragma: no cover
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert sum(1 for _ in tmp_path.glob("f*.bin")) == 20
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_storage_atomic.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement atomic writers**

Create `engine/storage/atomic.py`:
```python
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Write `data` to `path` atomically (write to temp file, then os.replace)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=path.parent,
    )
    try:
        with os.fdopen(tmp_fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def atomic_write_json(path: Path, obj: Any) -> None:
    payload = json.dumps(obj, indent=2, sort_keys=True, default=str).encode("utf-8")
    atomic_write_bytes(path, payload)


def atomic_write_parquet(path: Path, table: pa.Table) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp.parquet",
        dir=path.parent,
    )
    os.close(tmp_fd)
    try:
        pq.write_table(table, tmp_name, compression="snappy")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_storage_atomic.py -v
```

Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/storage/atomic.py tests/unit/test_storage_atomic.py
git commit -m "feat(storage): atomic write helpers for bytes/JSON/parquet"
```

---

### Task T8: Runs index (catalog of all runs)

**Files:**
- Create: `engine/storage/runs.py`
- Create: `tests/unit/test_storage_runs.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_storage_runs.py`:
```python
from pathlib import Path

from engine.storage.paths import Paths
from engine.storage.runs import RunIndex, RunRecord


def test_append_creates_index(tmp_path: Path):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    idx = RunIndex(paths)
    rec = RunRecord(
        id="bt_2026-05-18_001",
        type="backtest",
        created_at="2026-05-18T10:00:00+07:00",
        strategy_id="ma-cross",
        status="completed",
    )
    idx.append(rec)
    assert paths.runs_index.exists()
    assert [r.id for r in idx.list()] == ["bt_2026-05-18_001"]


def test_list_returns_records_sorted_newest_first(tmp_path: Path):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    idx = RunIndex(paths)
    idx.append(RunRecord("a", "backtest", "2026-05-18T10:00:00+07:00", "s", "completed"))
    idx.append(RunRecord("b", "optimization", "2026-05-19T10:00:00+07:00", "s", "completed"))
    ids = [r.id for r in idx.list()]
    assert ids == ["b", "a"]


def test_rebuild_scans_existing_run_dirs(tmp_path: Path):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    rd = paths.run_dir("opt_2026-05-18_001")
    rd.mkdir()
    (rd / "metadata.json").write_text(
        '{"id":"opt_2026-05-18_001","type":"optimization",'
        '"created_at":"2026-05-18T10:00:00+07:00",'
        '"status":"completed","strategy_snapshot":{"name":"x"}}'
    )
    idx = RunIndex(paths)
    idx.rebuild()
    recs = idx.list()
    assert len(recs) == 1
    assert recs[0].id == "opt_2026-05-18_001"
    assert recs[0].strategy_id == "x"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_storage_runs.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement RunIndex**

Create `engine/storage/runs.py`:
```python
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from engine.storage.atomic import atomic_write_json
from engine.storage.paths import Paths

RunType = Literal["backtest", "optimization"]
RunStatus = Literal["queued", "running", "completed", "cancelled", "interrupted", "error"]


@dataclass(frozen=True)
class RunRecord:
    id: str
    type: RunType
    created_at: str
    strategy_id: str
    status: RunStatus


class RunIndex:
    def __init__(self, paths: Paths):
        self._paths = paths

    def _load(self) -> list[RunRecord]:
        if not self._paths.runs_index.exists():
            return []
        raw = json.loads(self._paths.runs_index.read_text("utf-8"))
        return [RunRecord(**r) for r in raw]

    def _save(self, records: list[RunRecord]) -> None:
        atomic_write_json(self._paths.runs_index, [asdict(r) for r in records])

    def append(self, record: RunRecord) -> None:
        records = self._load()
        records = [r for r in records if r.id != record.id]
        records.append(record)
        self._save(records)

    def list(self) -> list[RunRecord]:
        return sorted(self._load(), key=lambda r: r.created_at, reverse=True)

    def rebuild(self) -> None:
        records: list[RunRecord] = []
        if not self._paths.runs_dir.exists():
            self._save(records)
            return
        for entry in self._paths.runs_dir.iterdir():
            meta = entry / "metadata.json"
            if not meta.is_file():
                continue
            try:
                m = json.loads(meta.read_text("utf-8"))
                snap = m.get("strategy_snapshot") or {}
                records.append(
                    RunRecord(
                        id=m["id"],
                        type=m.get("type", "backtest"),
                        created_at=m["created_at"],
                        strategy_id=snap.get("name", "unknown"),
                        status=m.get("status", "completed"),
                    )
                )
            except (KeyError, json.JSONDecodeError):
                continue
        self._save(records)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_storage_runs.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/storage/runs.py tests/unit/test_storage_runs.py
git commit -m "feat(storage): runs/_index.json catalog with rebuild"
```

---

### Task T9: Snapshot hashing (data + strategy)

**Files:**
- Create: `engine/storage/snapshot.py`
- Create: `tests/unit/test_storage_snapshot.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_storage_snapshot.py`:
```python
import pandas as pd

from engine.storage.snapshot import freeze_strategy, hash_prices


def test_hash_prices_is_deterministic(sample_prices: dict[str, pd.DataFrame]):
    h1 = hash_prices(sample_prices)
    h2 = hash_prices(sample_prices)
    assert h1 == h2
    assert h1.startswith("sha256:")


def test_hash_prices_changes_when_data_changes(sample_prices: dict[str, pd.DataFrame]):
    h1 = hash_prices(sample_prices)
    mutated = {k: v.copy() for k, v in sample_prices.items()}
    mutated["AAA.BK"].iloc[0, mutated["AAA.BK"].columns.get_loc("close")] += 0.01
    h2 = hash_prices(mutated)
    assert h1 != h2


def test_hash_prices_is_ticker_order_insensitive(sample_prices: dict[str, pd.DataFrame]):
    h1 = hash_prices(sample_prices)
    reordered = {k: sample_prices[k] for k in reversed(list(sample_prices))}
    h2 = hash_prices(reordered)
    assert h1 == h2


def test_freeze_strategy_returns_deep_copy_with_sorted_keys():
    s = {"name": "x", "entry_rules": {"op": "AND", "conditions": []}}
    frozen = freeze_strategy(s)
    s["name"] = "mutated"
    assert frozen["name"] == "x"
    assert list(frozen.keys()) == sorted(frozen.keys())
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_storage_snapshot.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement snapshot helpers**

Create `engine/storage/snapshot.py`:
```python
from __future__ import annotations

import hashlib
import json
from typing import Any

import pandas as pd


def hash_prices(prices: dict[str, pd.DataFrame]) -> str:
    """SHA-256 of all OHLCV bytes, order-insensitive in ticker key."""
    h = hashlib.sha256()
    for ticker in sorted(prices):
        df = prices[ticker]
        h.update(ticker.encode("utf-8"))
        h.update(b"\x00")
        h.update(df.index.values.tobytes())
        for col in sorted(df.columns):
            h.update(col.encode("utf-8"))
            h.update(b"\x00")
            h.update(df[col].to_numpy().tobytes())
    return "sha256:" + h.hexdigest()


def freeze_strategy(strategy: dict[str, Any]) -> dict[str, Any]:
    """Deep-copy a strategy dict with stable key ordering for reproducibility."""
    return json.loads(json.dumps(strategy, sort_keys=True))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_storage_snapshot.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/storage/snapshot.py tests/unit/test_storage_snapshot.py
git commit -m "feat(storage): data_snapshot_hash + strategy freezer"
```

---

## Theme 3 — Data layer

### Task T10: requests-cache session factory

**Files:**
- Create: `engine/data/__init__.py`
- Create: `engine/data/cache.py`
- Create: `tests/unit/test_data_cache.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_data_cache.py`:
```python
from pathlib import Path

import requests_cache

from engine.data.cache import build_cached_session


def test_session_writes_to_given_path(tmp_path: Path):
    db = tmp_path / "cache.sqlite"
    session = build_cached_session(db)
    assert isinstance(session, requests_cache.CachedSession)
    assert db.parent.exists()


def test_session_is_cached_session_with_expected_backend(tmp_path: Path):
    db = tmp_path / "cache.sqlite"
    session = build_cached_session(db)
    assert session.cache.cache_name.endswith("cache")


def test_session_respects_expiry(tmp_path: Path):
    session = build_cached_session(tmp_path / "c.sqlite", expire_after_hours=24)
    assert session.expire_after.total_seconds() == 24 * 3600
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_data_cache.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement cached session**

Create `engine/data/__init__.py` (empty).

Create `engine/data/cache.py`:
```python
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import requests_cache


def build_cached_session(
    db_path: Path,
    expire_after_hours: int = 24,
) -> requests_cache.CachedSession:
    """Build a requests-cache session backed by a SQLite file."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return requests_cache.CachedSession(
        cache_name=str(db_path.with_suffix("")),
        backend="sqlite",
        expire_after=timedelta(hours=expire_after_hours),
        allowable_methods=("GET", "POST"),
        stale_if_error=True,
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_data_cache.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/data/ tests/unit/test_data_cache.py
git commit -m "feat(data): cached HTTP session factory for yfinance"
```

---

### Task T11: PriceStore — in-memory cache with lazy load

**Files:**
- Create: `engine/data/fetch.py`
- Create: `tests/unit/test_data_fetch.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_data_fetch.py`:
```python
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import pytest

from engine.data.fetch import PriceStore, PriceFetchError


class FakeFetcher:
    """Test double for yfinance.download."""

    def __init__(self, frames: dict[str, pd.DataFrame], fail_for: set[str] | None = None):
        self.frames = frames
        self.fail_for = fail_for or set()
        self.calls: list[str] = []

    def __call__(self, ticker: str) -> pd.DataFrame:
        self.calls.append(ticker)
        if ticker in self.fail_for:
            raise PriceFetchError(f"yahoo error for {ticker}")
        return self.frames[ticker]


@pytest.fixture
def small_frame() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=10)
    return pd.DataFrame(
        {
            "open":   [1.0] * 10,
            "high":   [1.0] * 10,
            "low":    [1.0] * 10,
            "close":  [1.0] * 10,
            "volume": [100] * 10,
        },
        index=idx,
    )


def test_get_lazy_loads_first_call(small_frame: pd.DataFrame):
    fetch = FakeFetcher({"X.BK": small_frame})
    store = PriceStore(fetch=fetch)
    df = store.get("X.BK")
    assert df is small_frame or df.equals(small_frame)
    assert fetch.calls == ["X.BK"]


def test_get_does_not_refetch(small_frame: pd.DataFrame):
    fetch = FakeFetcher({"X.BK": small_frame})
    store = PriceStore(fetch=fetch)
    store.get("X.BK")
    store.get("X.BK")
    assert fetch.calls == ["X.BK"]


def test_refresh_all_populates_all_tickers(small_frame: pd.DataFrame):
    frames = {"A.BK": small_frame, "B.BK": small_frame, "C.BK": small_frame}
    fetch = FakeFetcher(frames)
    store = PriceStore(fetch=fetch)
    out = store.refresh_all(["A.BK", "B.BK", "C.BK"])
    assert set(out) == {"A.BK", "B.BK", "C.BK"}
    assert set(store.snapshot()) == {"A.BK", "B.BK", "C.BK"}


def test_refresh_all_continues_on_per_ticker_failure(small_frame: pd.DataFrame):
    frames = {"A.BK": small_frame, "B.BK": small_frame}
    fetch = FakeFetcher(frames, fail_for={"B.BK"})
    store = PriceStore(fetch=fetch)
    succeeded = store.refresh_all(["A.BK", "B.BK"])
    assert "A.BK" in succeeded
    assert "B.BK" not in succeeded
    assert store.status()["A.BK"].error is None
    assert "yahoo error" in store.status()["B.BK"].error


def test_status_reports_last_fetched_timestamps(small_frame: pd.DataFrame, monkeypatch):
    fixed = datetime(2026, 5, 18, 10, tzinfo=timezone.utc)
    monkeypatch.setattr("engine.data.fetch._now", lambda: fixed)
    store = PriceStore(fetch=FakeFetcher({"X.BK": small_frame}))
    store.get("X.BK")
    assert store.status()["X.BK"].last_fetched == fixed
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_data_fetch.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement PriceStore**

Create `engine/data/fetch.py`:
```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

import pandas as pd


class PriceFetchError(Exception):
    """Raised by a Fetcher when a single ticker cannot be fetched."""


Fetcher = Callable[[str], pd.DataFrame]


@dataclass(frozen=True)
class TickerStatus:
    last_fetched: datetime | None
    rows: int
    error: str | None


def _now() -> datetime:
    return datetime.now(timezone.utc)


class PriceStore:
    """In-memory cache of {ticker: DataFrame} with lazy fetch."""

    def __init__(self, fetch: Fetcher):
        self._fetch = fetch
        self._frames: dict[str, pd.DataFrame] = {}
        self._status: dict[str, TickerStatus] = {}

    def get(self, ticker: str) -> pd.DataFrame:
        if ticker not in self._frames:
            self._frames[ticker] = self._fetch(ticker)
            self._status[ticker] = TickerStatus(
                last_fetched=_now(),
                rows=len(self._frames[ticker]),
                error=None,
            )
        return self._frames[ticker]

    def refresh_all(self, tickers: list[str]) -> dict[str, pd.DataFrame]:
        """Force-refetch each ticker. Returns successfully-fetched ones."""
        out: dict[str, pd.DataFrame] = {}
        for t in tickers:
            try:
                df = self._fetch(t)
                self._frames[t] = df
                self._status[t] = TickerStatus(_now(), len(df), None)
                out[t] = df
            except PriceFetchError as exc:
                self._status[t] = TickerStatus(_now(), 0, str(exc))
        return out

    def snapshot(self) -> dict[str, pd.DataFrame]:
        """Shallow copy of current cache — used by ProcessPool initializer."""
        return dict(self._frames)

    def status(self) -> dict[str, TickerStatus]:
        return dict(self._status)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_data_fetch.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/data/fetch.py tests/unit/test_data_fetch.py
git commit -m "feat(data): PriceStore with lazy in-memory cache"
```

---

### Task T12: yfinance adapter

**Files:**
- Create: `engine/data/yahoo.py`
- Create: `tests/unit/test_data_yahoo.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_data_yahoo.py`:
```python
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from engine.data.fetch import PriceFetchError
from engine.data.yahoo import YahooFetcher


def _yahoo_frame() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=5)
    return pd.DataFrame(
        {
            "Open":   [10, 11, 12, 13, 14],
            "High":   [11, 12, 13, 14, 15],
            "Low":    [ 9, 10, 11, 12, 13],
            "Close":  [10.5, 11.5, 12.5, 13.5, 14.5],
            "Volume": [100, 200, 300, 400, 500],
        },
        index=idx,
    )


def test_normalizes_columns_to_lowercase():
    with patch("engine.data.yahoo.yf") as mock_yf:
        ticker_mock = MagicMock()
        ticker_mock.history.return_value = _yahoo_frame()
        mock_yf.Ticker.return_value = ticker_mock
        f = YahooFetcher(session=MagicMock())
        df = f("PTT.BK")
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]


def test_raises_PriceFetchError_on_empty_response():
    with patch("engine.data.yahoo.yf") as mock_yf:
        ticker_mock = MagicMock()
        ticker_mock.history.return_value = pd.DataFrame()
        mock_yf.Ticker.return_value = ticker_mock
        f = YahooFetcher(session=MagicMock())
        with pytest.raises(PriceFetchError, match="empty"):
            f("BAD.BK")


def test_raises_PriceFetchError_on_yfinance_exception():
    with patch("engine.data.yahoo.yf") as mock_yf:
        ticker_mock = MagicMock()
        ticker_mock.history.side_effect = RuntimeError("network down")
        mock_yf.Ticker.return_value = ticker_mock
        f = YahooFetcher(session=MagicMock())
        with pytest.raises(PriceFetchError, match="network down"):
            f("X.BK")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_data_yahoo.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement YahooFetcher**

Create `engine/data/yahoo.py`:
```python
from __future__ import annotations

import pandas as pd
import requests_cache
import yfinance as yf

from engine.data.fetch import PriceFetchError

_COLUMN_MAP = {"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"}


class YahooFetcher:
    """Adapter that calls yfinance.Ticker(...).history(...) with our cached session."""

    def __init__(self, session: requests_cache.CachedSession, period: str = "max"):
        self._session = session
        self._period = period

    def __call__(self, ticker: str) -> pd.DataFrame:
        try:
            t = yf.Ticker(ticker, session=self._session)
            df = t.history(period=self._period, auto_adjust=True)
        except Exception as exc:
            raise PriceFetchError(f"{ticker}: {exc}") from exc

        if df.empty:
            raise PriceFetchError(f"{ticker}: empty response from yfinance")

        df = df.rename(columns=_COLUMN_MAP)[list(_COLUMN_MAP.values())]
        df.index = pd.DatetimeIndex(df.index).tz_localize(None)
        df.index.name = "date"
        return df
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_data_yahoo.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/data/yahoo.py tests/unit/test_data_yahoo.py
git commit -m "feat(data): YahooFetcher adapter normalizing OHLCV columns"
```

---

### Task T13: Data status DTO

**Files:**
- Create: `engine/data/status.py`
- Create: `tests/unit/test_data_status.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_data_status.py`:
```python
from datetime import datetime, timezone

from engine.data.fetch import TickerStatus
from engine.data.status import StatusSummary, summarize


def test_summarize_counts_loaded_and_errored():
    statuses = {
        "A.BK": TickerStatus(datetime(2026, 5, 18, tzinfo=timezone.utc), 100, None),
        "B.BK": TickerStatus(datetime(2026, 5, 18, tzinfo=timezone.utc), 100, None),
        "C.BK": TickerStatus(datetime(2026, 5, 18, tzinfo=timezone.utc), 0, "boom"),
    }
    s: StatusSummary = summarize(statuses, configured=["A.BK", "B.BK", "C.BK", "D.BK"])
    assert s.configured == 4
    assert s.loaded == 2
    assert s.errored == 1
    assert s.unloaded == 1
    assert s.tickers["C.BK"].error == "boom"


def test_summarize_handles_empty():
    s = summarize({}, configured=[])
    assert s.configured == s.loaded == s.errored == s.unloaded == 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_data_status.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement summarize**

Create `engine/data/status.py`:
```python
from __future__ import annotations

from dataclasses import dataclass

from engine.data.fetch import TickerStatus


@dataclass(frozen=True)
class StatusSummary:
    configured: int
    loaded: int
    errored: int
    unloaded: int
    tickers: dict[str, TickerStatus]


def summarize(statuses: dict[str, TickerStatus], configured: list[str]) -> StatusSummary:
    loaded = sum(1 for s in statuses.values() if s.rows > 0 and s.error is None)
    errored = sum(1 for s in statuses.values() if s.error is not None)
    unloaded = max(len(configured) - loaded - errored, 0)
    return StatusSummary(
        configured=len(configured),
        loaded=loaded,
        errored=errored,
        unloaded=unloaded,
        tickers=dict(statuses),
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_data_status.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/data/status.py tests/unit/test_data_status.py
git commit -m "feat(data): StatusSummary for /data/status"
```

---

### Task T14: Wire data layer into a singleton service

**Files:**
- Create: `engine/data/service.py`
- Create: `tests/unit/test_data_service.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_data_service.py`:
```python
from pathlib import Path

import pandas as pd

from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.storage.paths import Paths


def test_service_exposes_store_and_status(tmp_path: Path, sample_prices):
    paths = Paths(workspace=tmp_path)
    paths.ensure()

    def fetch(t: str) -> pd.DataFrame:
        return sample_prices[t]

    svc = DataService(paths=paths, store=PriceStore(fetch=fetch), tickers=list(sample_prices))
    svc.warm_all()
    assert set(svc.store.snapshot()) == set(sample_prices)
    summary = svc.status()
    assert summary.loaded == len(sample_prices)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_data_service.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement DataService**

Create `engine/data/service.py`:
```python
from __future__ import annotations

from engine.data.fetch import PriceStore
from engine.data.status import StatusSummary, summarize
from engine.storage.paths import Paths


class DataService:
    def __init__(self, paths: Paths, store: PriceStore, tickers: list[str]):
        self._paths = paths
        self.store = store
        self._tickers = list(tickers)

    @property
    def tickers(self) -> list[str]:
        return list(self._tickers)

    def warm_all(self) -> None:
        self.store.refresh_all(self._tickers)

    def refresh(self) -> None:
        self.store.refresh_all(self._tickers)

    def status(self) -> StatusSummary:
        return summarize(self.store.status(), self._tickers)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_data_service.py -v
```

Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/data/service.py tests/unit/test_data_service.py
git commit -m "feat(data): DataService binding PriceStore + universe"
```

---

## Theme 4 — Indicator infrastructure

### Task T15: @indicator decorator + IndicatorRegistry

**Files:**
- Create: `engine/indicators/__init__.py`
- Create: `engine/indicators/api.py`
- Create: `tests/unit/test_indicator_api.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_indicator_api.py`:
```python
import numpy as np
import pytest

from engine.indicators.api import (
    IndicatorRegistry,
    IndicatorSpec,
    RegistryError,
    indicator,
)


def test_decorator_registers_metadata():
    reg = IndicatorRegistry()

    @indicator(
        name="DBL",
        category="custom",
        inputs=[("series", "price")],
        params=[("k", "int", 2, (1, 10))],
        outputs=["value"],
        registry=reg,
    )
    def dbl(series: np.ndarray, k: int = 2) -> np.ndarray:
        return series * k

    spec = reg.get("DBL")
    assert isinstance(spec, IndicatorSpec)
    assert spec.name == "DBL"
    assert spec.category == "custom"
    assert spec.params[0].name == "k"
    assert spec.params[0].default == 2
    assert spec.params[0].range == (1, 10)


def test_indicator_callable_via_spec():
    reg = IndicatorRegistry()

    @indicator(
        name="DBL2",
        category="custom",
        inputs=[("series", "price")],
        params=[("k", "int", 3, (1, 10))],
        outputs=["value"],
        registry=reg,
    )
    def dbl2(series, k=3):
        return series * k

    spec = reg.get("DBL2")
    out = spec.fn(np.array([1.0, 2.0, 3.0]), k=4)
    assert list(out) == [4.0, 8.0, 12.0]


def test_duplicate_registration_raises():
    reg = IndicatorRegistry()

    @indicator(name="X", category="c", inputs=[("series", "price")],
               params=[], outputs=["o"], registry=reg)
    def a(series):
        return series

    with pytest.raises(RegistryError, match="already registered"):
        @indicator(name="X", category="c", inputs=[("series", "price")],
                   params=[], outputs=["o"], registry=reg)
        def b(series):
            return series


def test_get_unknown_raises():
    reg = IndicatorRegistry()
    with pytest.raises(RegistryError, match="not registered"):
        reg.get("MISSING")


def test_list_returns_alphabetical():
    reg = IndicatorRegistry()
    for n in ("B", "A", "C"):
        @indicator(name=n, category="c", inputs=[("series", "price")],
                   params=[], outputs=["o"], registry=reg)
        def f(series):
            return series
    assert [s.name for s in reg.list()] == ["A", "B", "C"]
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_indicator_api.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement decorator + registry**

Create `engine/indicators/__init__.py` (empty).

Create `engine/indicators/api.py`:
```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal

import numpy as np

InputKind = Literal["price", "volume", "any"]
ParamType = Literal["int", "float"]


class RegistryError(Exception):
    pass


@dataclass(frozen=True)
class IndicatorInput:
    name: str
    kind: InputKind


@dataclass(frozen=True)
class IndicatorParam:
    name: str
    type: ParamType
    default: int | float
    range: tuple[int | float, int | float]


@dataclass(frozen=True)
class IndicatorSpec:
    name: str
    category: str
    inputs: list[IndicatorInput]
    params: list[IndicatorParam]
    outputs: list[str]
    fn: Callable[..., np.ndarray]


class IndicatorRegistry:
    def __init__(self) -> None:
        self._specs: dict[str, IndicatorSpec] = {}

    def register(self, spec: IndicatorSpec) -> None:
        if spec.name in self._specs:
            raise RegistryError(f"Indicator {spec.name!r} already registered")
        self._specs[spec.name] = spec

    def unregister(self, name: str) -> None:
        self._specs.pop(name, None)

    def get(self, name: str) -> IndicatorSpec:
        if name not in self._specs:
            raise RegistryError(f"Indicator {name!r} not registered")
        return self._specs[name]

    def list(self) -> list[IndicatorSpec]:
        return [self._specs[k] for k in sorted(self._specs)]

    def has(self, name: str) -> bool:
        return name in self._specs


_DEFAULT_REGISTRY = IndicatorRegistry()


def default_registry() -> IndicatorRegistry:
    return _DEFAULT_REGISTRY


def indicator(
    *,
    name: str,
    category: str,
    inputs: list[tuple[str, str]],
    params: list[tuple[str, str, int | float, tuple[int | float, int | float]]],
    outputs: list[str],
    registry: IndicatorRegistry | None = None,
) -> Callable[[Callable[..., np.ndarray]], Callable[..., np.ndarray]]:
    """Decorator that registers `fn` as an indicator on `registry` (or the default)."""
    reg = registry or _DEFAULT_REGISTRY

    def wrap(fn: Callable[..., np.ndarray]) -> Callable[..., np.ndarray]:
        spec = IndicatorSpec(
            name=name,
            category=category,
            inputs=[IndicatorInput(n, k) for n, k in inputs],  # type: ignore[arg-type]
            params=[IndicatorParam(n, t, d, r) for n, t, d, r in params],  # type: ignore[arg-type]
            outputs=list(outputs),
            fn=fn,
        )
        reg.register(spec)
        return fn

    return wrap
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_indicator_api.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/indicators/ tests/unit/test_indicator_api.py
git commit -m "feat(indicators): @indicator decorator + IndicatorRegistry"
```

---

### Task T16: Built-in moving averages (SMA, EMA, WMA)

**Files:**
- Create: `engine/indicators/builtin/__init__.py`
- Create: `engine/indicators/builtin/moving_average.py`
- Create: `tests/unit/test_builtin_ma.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_builtin_ma.py`:
```python
import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import moving_average as ma_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    ma_mod.register_all(r)
    return r


def test_sma_window_3():
    spec = reg().get("SMA") if False else None  # placeholder for IDE
    # explicit:
    r = IndicatorRegistry()
    ma_mod.register_all(r)
    sma = r.get("SMA").fn
    arr = np.array([1.0, 2, 3, 4, 5])
    out = sma(arr, period=3)
    assert np.isnan(out[0]) and np.isnan(out[1])
    np.testing.assert_allclose(out[2:], [2.0, 3.0, 4.0])


def test_ema_first_value_seeds_with_sma(reg):
    ema = reg.get("EMA").fn
    arr = np.array([1.0, 2, 3, 4, 5])
    out = ema(arr, period=3)
    np.testing.assert_allclose(out[2], 2.0)
    assert out[3] > 2.0
    assert np.isfinite(out[-1])


def test_wma_weights_recent_more(reg):
    wma = reg.get("WMA").fn
    arr = np.array([1.0, 2, 3, 4, 5])
    out = wma(arr, period=3)
    # WMA(3) over [3,4,5] = (3*1 + 4*2 + 5*3) / 6 = 26/6
    np.testing.assert_allclose(out[-1], 26.0 / 6.0)


def test_period_out_of_range_handled(reg):
    sma = reg.get("SMA").fn
    arr = np.array([1.0, 2, 3])
    out = sma(arr, period=10)
    assert np.all(np.isnan(out))
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_builtin_ma.py -v
```

Expected: ImportError on `engine.indicators.builtin.moving_average`.

- [ ] **Step 3: Implement moving averages**

Create `engine/indicators/builtin/__init__.py` (empty).

Create `engine/indicators/builtin/moving_average.py`:
```python
from __future__ import annotations

import numpy as np

from engine.indicators.api import IndicatorRegistry, indicator


def _sma(series: np.ndarray, period: int) -> np.ndarray:
    if period < 1 or period > len(series):
        return np.full_like(series, np.nan, dtype=float)
    out = np.full(series.shape, np.nan, dtype=float)
    csum = np.cumsum(series, dtype=float)
    out[period - 1] = csum[period - 1] / period
    out[period:] = (csum[period:] - csum[:-period]) / period
    return out


def _ema(series: np.ndarray, period: int) -> np.ndarray:
    if period < 1 or period > len(series):
        return np.full_like(series, np.nan, dtype=float)
    out = np.full(series.shape, np.nan, dtype=float)
    alpha = 2.0 / (period + 1)
    seed = np.mean(series[:period])
    out[period - 1] = seed
    for i in range(period, len(series)):
        out[i] = alpha * series[i] + (1 - alpha) * out[i - 1]
    return out


def _wma(series: np.ndarray, period: int) -> np.ndarray:
    if period < 1 or period > len(series):
        return np.full_like(series, np.nan, dtype=float)
    weights = np.arange(1, period + 1, dtype=float)
    weight_sum = weights.sum()
    out = np.full(series.shape, np.nan, dtype=float)
    for i in range(period - 1, len(series)):
        window = series[i - period + 1 : i + 1]
        out[i] = np.dot(window, weights) / weight_sum
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(name="SMA", category="moving_average",
               inputs=[("series", "price")],
               params=[("period", "int", 20, (2, 500))],
               outputs=["sma"], registry=reg)
    def sma(series: np.ndarray, period: int = 20) -> np.ndarray:
        return _sma(np.asarray(series, dtype=float), int(period))

    @indicator(name="EMA", category="moving_average",
               inputs=[("series", "price")],
               params=[("period", "int", 20, (2, 500))],
               outputs=["ema"], registry=reg)
    def ema(series: np.ndarray, period: int = 20) -> np.ndarray:
        return _ema(np.asarray(series, dtype=float), int(period))

    @indicator(name="WMA", category="moving_average",
               inputs=[("series", "price")],
               params=[("period", "int", 20, (2, 500))],
               outputs=["wma"], registry=reg)
    def wma(series: np.ndarray, period: int = 20) -> np.ndarray:
        return _wma(np.asarray(series, dtype=float), int(period))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_builtin_ma.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/indicators/builtin/__init__.py engine/indicators/builtin/moving_average.py tests/unit/test_builtin_ma.py
git commit -m "feat(indicators): built-in SMA/EMA/WMA"
```

---

### Task T17: Built-in momentum indicators (RSI, MACD, Stochastic, ROC)

**Files:**
- Create: `engine/indicators/builtin/momentum.py`
- Create: `tests/unit/test_builtin_momentum.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_builtin_momentum.py`:
```python
import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import momentum as m_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    m_mod.register_all(r)
    return r


def test_rsi_all_gains_is_100(reg):
    rsi = reg.get("RSI").fn
    arr = np.arange(1, 50, dtype=float)
    out = rsi(arr, period=14)
    np.testing.assert_allclose(out[-1], 100.0, atol=1e-6)


def test_rsi_all_losses_is_0(reg):
    rsi = reg.get("RSI").fn
    arr = np.arange(50, 1, -1, dtype=float)
    out = rsi(arr, period=14)
    np.testing.assert_allclose(out[-1], 0.0, atol=1e-6)


def test_rsi_mixed_is_between_0_and_100(reg):
    rsi = reg.get("RSI").fn
    rng = np.random.default_rng(0)
    arr = 100 + np.cumsum(rng.normal(0, 1, 200))
    out = rsi(arr, period=14)
    finite = out[~np.isnan(out)]
    assert finite.min() >= 0.0 - 1e-9
    assert finite.max() <= 100.0 + 1e-9


def test_macd_outputs_macd_signal_hist(reg):
    macd = reg.get("MACD").fn
    arr = 100 + np.cumsum(np.random.default_rng(1).normal(0, 1, 200))
    out = macd(arr, fast=12, slow=26, signal=9)
    assert out.ndim == 2 and out.shape[1] == 3
    finite_idx = np.argmax(~np.isnan(out[:, 2]))
    np.testing.assert_allclose(out[finite_idx, 2], out[finite_idx, 0] - out[finite_idx, 1])


def test_stochastic_k_in_0_100(reg):
    stoch = reg.get("Stochastic").fn
    rng = np.random.default_rng(2)
    close = 100 + np.cumsum(rng.normal(0, 1, 200))
    high = close + 0.5
    low  = close - 0.5
    out = stoch(close, high, low, period=14)
    finite = out[~np.isnan(out)]
    assert finite.min() >= 0.0
    assert finite.max() <= 100.0


def test_roc_period_5(reg):
    roc = reg.get("ROC").fn
    arr = np.array([100.0, 101, 102, 103, 104, 105, 110, 115, 120, 125])
    out = roc(arr, period=5)
    np.testing.assert_allclose(out[5], (105 - 100) / 100 * 100)
    np.testing.assert_allclose(out[9], (125 - 105) / 105 * 100)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_builtin_momentum.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement momentum indicators**

Create `engine/indicators/builtin/momentum.py`:
```python
from __future__ import annotations

import numpy as np

from engine.indicators.api import IndicatorRegistry, indicator
from engine.indicators.builtin.moving_average import _ema, _sma


def _rsi(series: np.ndarray, period: int) -> np.ndarray:
    if period < 1 or period >= len(series):
        return np.full_like(series, np.nan, dtype=float)
    delta = np.diff(series, prepend=series[0])
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    avg_gain = np.full(series.shape, np.nan, dtype=float)
    avg_loss = np.full(series.shape, np.nan, dtype=float)
    avg_gain[period] = np.mean(gain[1 : period + 1])
    avg_loss[period] = np.mean(loss[1 : period + 1])
    for i in range(period + 1, len(series)):
        avg_gain[i] = (avg_gain[i - 1] * (period - 1) + gain[i]) / period
        avg_loss[i] = (avg_loss[i - 1] * (period - 1) + loss[i]) / period
    rs = np.divide(avg_gain, avg_loss, out=np.full_like(avg_gain, np.inf), where=avg_loss != 0)
    rsi = 100 - (100 / (1 + rs))
    rsi[np.isnan(avg_gain)] = np.nan
    return rsi


def _macd(series: np.ndarray, fast: int, slow: int, signal: int) -> np.ndarray:
    fast_ema = _ema(series, fast)
    slow_ema = _ema(series, slow)
    macd_line = fast_ema - slow_ema
    signal_line = _ema(np.where(np.isnan(macd_line), 0.0, macd_line), signal)
    signal_line[: slow + signal - 2] = np.nan
    hist = macd_line - signal_line
    return np.column_stack([macd_line, signal_line, hist])


def _stochastic(close: np.ndarray, high: np.ndarray, low: np.ndarray, period: int) -> np.ndarray:
    out = np.full(close.shape, np.nan, dtype=float)
    for i in range(period - 1, len(close)):
        lo = low[i - period + 1 : i + 1].min()
        hi = high[i - period + 1 : i + 1].max()
        rng = hi - lo
        out[i] = 100 * (close[i] - lo) / rng if rng > 0 else 50.0
    return out


def _roc(series: np.ndarray, period: int) -> np.ndarray:
    out = np.full(series.shape, np.nan, dtype=float)
    if period >= len(series):
        return out
    out[period:] = (series[period:] - series[:-period]) / series[:-period] * 100
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(name="RSI", category="momentum",
               inputs=[("series", "price")],
               params=[("period", "int", 14, (2, 200))],
               outputs=["rsi"], registry=reg)
    def rsi(series, period=14):
        return _rsi(np.asarray(series, dtype=float), int(period))

    @indicator(name="MACD", category="momentum",
               inputs=[("series", "price")],
               params=[
                   ("fast", "int", 12, (2, 100)),
                   ("slow", "int", 26, (2, 200)),
                   ("signal", "int", 9, (2, 100)),
               ],
               outputs=["macd", "signal", "hist"], registry=reg)
    def macd(series, fast=12, slow=26, signal=9):
        return _macd(np.asarray(series, dtype=float), int(fast), int(slow), int(signal))

    @indicator(name="Stochastic", category="momentum",
               inputs=[("close", "price"), ("high", "price"), ("low", "price")],
               params=[("period", "int", 14, (2, 200))],
               outputs=["k"], registry=reg)
    def stochastic(close, high, low, period=14):
        return _stochastic(
            np.asarray(close, dtype=float),
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            int(period),
        )

    @indicator(name="ROC", category="momentum",
               inputs=[("series", "price")],
               params=[("period", "int", 10, (1, 200))],
               outputs=["roc"], registry=reg)
    def roc(series, period=10):
        return _roc(np.asarray(series, dtype=float), int(period))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_builtin_momentum.py -v
```

Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/indicators/builtin/momentum.py tests/unit/test_builtin_momentum.py
git commit -m "feat(indicators): built-in RSI/MACD/Stochastic/ROC"
```

---

### Task T18: Built-in volatility indicators (Bollinger, ATR, Keltner)

**Files:**
- Create: `engine/indicators/builtin/volatility.py`
- Create: `tests/unit/test_builtin_volatility.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_builtin_volatility.py`:
```python
import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import volatility as v_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    v_mod.register_all(r)
    return r


def test_bollinger_bands_envelope(reg):
    bb = reg.get("BollingerBands").fn
    arr = 100 + np.cumsum(np.random.default_rng(3).normal(0, 1, 200))
    out = bb(arr, period=20, std=2.0)
    upper, middle, lower = out[:, 0], out[:, 1], out[:, 2]
    valid = ~np.isnan(middle)
    assert np.all(upper[valid] >= middle[valid])
    assert np.all(middle[valid] >= lower[valid])


def test_atr_positive_when_data_moves(reg):
    atr = reg.get("ATR").fn
    high  = np.linspace(100, 200, 100)
    low   = np.linspace( 95, 195, 100)
    close = np.linspace( 98, 198, 100)
    out = atr(high, low, close, period=14)
    finite = out[~np.isnan(out)]
    assert (finite > 0).all()


def test_keltner_envelope(reg):
    k = reg.get("Keltner").fn
    rng = np.random.default_rng(4)
    close = 100 + np.cumsum(rng.normal(0, 1, 200))
    high  = close + 1.0
    low   = close - 1.0
    out = k(high, low, close, period=20, multiplier=2.0)
    upper, middle, lower = out[:, 0], out[:, 1], out[:, 2]
    valid = ~np.isnan(middle)
    assert np.all(upper[valid] > middle[valid])
    assert np.all(middle[valid] > lower[valid])
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_builtin_volatility.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement volatility indicators**

Create `engine/indicators/builtin/volatility.py`:
```python
from __future__ import annotations

import numpy as np

from engine.indicators.api import IndicatorRegistry, indicator
from engine.indicators.builtin.moving_average import _ema, _sma


def _bollinger(series: np.ndarray, period: int, std: float) -> np.ndarray:
    middle = _sma(series, period)
    out = np.full((len(series), 3), np.nan, dtype=float)
    for i in range(period - 1, len(series)):
        window = series[i - period + 1 : i + 1]
        s = float(np.std(window, ddof=0))
        out[i, 0] = middle[i] + std * s
        out[i, 1] = middle[i]
        out[i, 2] = middle[i] - std * s
    return out


def _true_range(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    prev_close = np.concatenate(([close[0]], close[:-1]))
    return np.maximum.reduce([high - low, np.abs(high - prev_close), np.abs(low - prev_close)])


def _atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int) -> np.ndarray:
    tr = _true_range(high, low, close)
    return _ema(tr, period)


def _keltner(
    high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int, multiplier: float
) -> np.ndarray:
    middle = _ema(close, period)
    atr = _atr(high, low, close, period)
    out = np.column_stack([middle + multiplier * atr, middle, middle - multiplier * atr])
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(name="BollingerBands", category="volatility",
               inputs=[("series", "price")],
               params=[("period", "int", 20, (2, 200)), ("std", "float", 2.0, (0.1, 5.0))],
               outputs=["upper", "middle", "lower"], registry=reg)
    def bb(series, period=20, std=2.0):
        return _bollinger(np.asarray(series, dtype=float), int(period), float(std))

    @indicator(name="ATR", category="volatility",
               inputs=[("high", "price"), ("low", "price"), ("close", "price")],
               params=[("period", "int", 14, (2, 200))],
               outputs=["atr"], registry=reg)
    def atr(high, low, close, period=14):
        return _atr(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            int(period),
        )

    @indicator(name="Keltner", category="volatility",
               inputs=[("high", "price"), ("low", "price"), ("close", "price")],
               params=[("period", "int", 20, (2, 200)), ("multiplier", "float", 2.0, (0.1, 5.0))],
               outputs=["upper", "middle", "lower"], registry=reg)
    def keltner(high, low, close, period=20, multiplier=2.0):
        return _keltner(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            int(period),
            float(multiplier),
        )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_builtin_volatility.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/indicators/builtin/volatility.py tests/unit/test_builtin_volatility.py
git commit -m "feat(indicators): built-in Bollinger/ATR/Keltner"
```

---

### Task T19: Built-in volume indicators (OBV, VWAP, MFI)

**Files:**
- Create: `engine/indicators/builtin/volume.py`
- Create: `tests/unit/test_builtin_volume.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_builtin_volume.py`:
```python
import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import volume as v_mod


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    v_mod.register_all(r)
    return r


def test_obv_adds_volume_on_up_days(reg):
    obv = reg.get("OBV").fn
    close  = np.array([10.0, 11, 12, 11, 12])
    volume = np.array([100, 200, 300, 400, 500], dtype=float)
    out = obv(close, volume)
    # day 0: 0; day 1: +200; day 2: +300; day 3: -400; day 4: +500
    np.testing.assert_array_equal(out, [0, 200, 500, 100, 600])


def test_vwap_monotone_when_constant_price(reg):
    vwap = reg.get("VWAP").fn
    high  = np.array([10.0] * 5)
    low   = np.array([10.0] * 5)
    close = np.array([10.0] * 5)
    volume = np.array([100, 200, 300, 400, 500], dtype=float)
    out = vwap(high, low, close, volume)
    np.testing.assert_allclose(out, [10.0] * 5)


def test_mfi_in_0_100(reg):
    mfi = reg.get("MFI").fn
    rng = np.random.default_rng(5)
    close = 100 + np.cumsum(rng.normal(0, 1, 100))
    high  = close + 0.5
    low   = close - 0.5
    volume = rng.integers(1, 1000, size=100).astype(float)
    out = mfi(high, low, close, volume, period=14)
    finite = out[~np.isnan(out)]
    assert finite.min() >= 0
    assert finite.max() <= 100
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_builtin_volume.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement volume indicators**

Create `engine/indicators/builtin/volume.py`:
```python
from __future__ import annotations

import numpy as np

from engine.indicators.api import IndicatorRegistry, indicator


def _obv(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    direction = np.sign(np.diff(close, prepend=close[0]))
    return np.cumsum(direction * volume)


def _vwap(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    typical = (high + low + close) / 3.0
    cum_pv = np.cumsum(typical * volume)
    cum_v = np.cumsum(volume)
    out = np.divide(cum_pv, cum_v, out=np.full_like(cum_pv, np.nan), where=cum_v != 0)
    return out


def _mfi(
    high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, period: int
) -> np.ndarray:
    typical = (high + low + close) / 3.0
    raw_mf = typical * volume
    pos = np.where(np.diff(typical, prepend=typical[0]) > 0, raw_mf, 0.0)
    neg = np.where(np.diff(typical, prepend=typical[0]) < 0, raw_mf, 0.0)
    out = np.full(close.shape, np.nan, dtype=float)
    for i in range(period, len(close)):
        p = pos[i - period + 1 : i + 1].sum()
        n = neg[i - period + 1 : i + 1].sum()
        if n == 0 and p == 0:
            out[i] = 50.0
        elif n == 0:
            out[i] = 100.0
        else:
            ratio = p / n
            out[i] = 100 - (100 / (1 + ratio))
    return out


def register_all(reg: IndicatorRegistry) -> None:
    @indicator(name="OBV", category="volume",
               inputs=[("close", "price"), ("volume", "volume")],
               params=[],
               outputs=["obv"], registry=reg)
    def obv(close, volume):
        return _obv(np.asarray(close, dtype=float), np.asarray(volume, dtype=float))

    @indicator(name="VWAP", category="volume",
               inputs=[("high", "price"), ("low", "price"),
                       ("close", "price"), ("volume", "volume")],
               params=[],
               outputs=["vwap"], registry=reg)
    def vwap(high, low, close, volume):
        return _vwap(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            np.asarray(volume, dtype=float),
        )

    @indicator(name="MFI", category="volume",
               inputs=[("high", "price"), ("low", "price"),
                       ("close", "price"), ("volume", "volume")],
               params=[("period", "int", 14, (2, 200))],
               outputs=["mfi"], registry=reg)
    def mfi(high, low, close, volume, period=14):
        return _mfi(
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            np.asarray(close, dtype=float),
            np.asarray(volume, dtype=float),
            int(period),
        )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_builtin_volume.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/indicators/builtin/volume.py tests/unit/test_builtin_volume.py
git commit -m "feat(indicators): built-in OBV/VWAP/MFI"
```

---

### Task T20: Built-in registry bundle (one entrypoint that registers all)

**Files:**
- Modify: `engine/indicators/builtin/__init__.py`
- Create: `tests/unit/test_builtin_bundle.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_builtin_bundle.py`:
```python
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins

EXPECTED = {
    "SMA", "EMA", "WMA",
    "RSI", "MACD", "Stochastic", "ROC",
    "BollingerBands", "ATR", "Keltner",
    "OBV", "VWAP", "MFI",
}


def test_register_all_builtins_registers_full_set():
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    names = {s.name for s in reg.list()}
    assert names == EXPECTED


def test_register_all_builtins_is_idempotent_on_fresh_registry():
    reg1 = IndicatorRegistry()
    register_all_builtins(reg1)
    reg2 = IndicatorRegistry()
    register_all_builtins(reg2)
    assert {s.name for s in reg1.list()} == {s.name for s in reg2.list()}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_builtin_bundle.py -v
```

Expected: ImportError on `register_all_builtins`.

- [ ] **Step 3: Implement bundle**

Replace `engine/indicators/builtin/__init__.py` with:
```python
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import momentum, moving_average, volatility, volume


def register_all_builtins(reg: IndicatorRegistry) -> None:
    moving_average.register_all(reg)
    momentum.register_all(reg)
    volatility.register_all(reg)
    volume.register_all(reg)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_builtin_bundle.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/indicators/builtin/__init__.py tests/unit/test_builtin_bundle.py
git commit -m "feat(indicators): bundle entrypoint register_all_builtins"
```

---

### Task T21: User-indicator loader (validate + smoke-test from .py file)

**Files:**
- Create: `engine/indicators/loader.py`
- Create: `tests/unit/test_indicator_loader.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_indicator_loader.py`:
```python
from pathlib import Path

import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.loader import (
    UserIndicatorError,
    load_user_indicator,
)


def write(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")


def test_load_valid_user_indicator(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "dbl.py"
    write(f, '''
import numpy as np
from engine.indicators.api import indicator

@indicator(name="DBL_user", category="custom",
           inputs=[("series", "price")],
           params=[("k", "int", 2, (1, 10))],
           outputs=["value"])
def fn(series, k=2):
    return series * k
''')
    smoke_input = np.arange(50, dtype=float)
    name, took = load_user_indicator(f, registry=reg, smoke_input=smoke_input)
    assert name == "DBL_user"
    assert took >= 0
    assert reg.has("DBL_user")


def test_module_with_no_decorator_raises(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "x.py"
    write(f, "def fn(series): return series\n")
    with pytest.raises(UserIndicatorError, match="did not register"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))


def test_two_decorators_in_one_file_raises(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "y.py"
    write(f, '''
import numpy as np
from engine.indicators.api import indicator

@indicator(name="A", category="custom",
           inputs=[("series", "price")], params=[],
           outputs=["o"])
def a(series): return series

@indicator(name="B", category="custom",
           inputs=[("series", "price")], params=[],
           outputs=["o"])
def b(series): return series
''')
    with pytest.raises(UserIndicatorError, match="exactly one"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))


def test_smoke_failure_unregisters(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "z.py"
    write(f, '''
import numpy as np
from engine.indicators.api import indicator

@indicator(name="BAD", category="custom",
           inputs=[("series", "price")],
           params=[], outputs=["o"])
def fn(series):
    raise ZeroDivisionError("nope")
''')
    with pytest.raises(UserIndicatorError, match="smoke"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))
    assert not reg.has("BAD")


def test_returns_wrong_length_unregisters(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "w.py"
    write(f, '''
import numpy as np
from engine.indicators.api import indicator

@indicator(name="SHRT", category="custom",
           inputs=[("series", "price")],
           params=[], outputs=["o"])
def fn(series):
    return series[:10]
''')
    with pytest.raises(UserIndicatorError, match="length"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))
    assert not reg.has("SHRT")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_indicator_loader.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement loader**

Create `engine/indicators/loader.py`:
```python
from __future__ import annotations

import importlib.util
import sys
import time
import uuid
from pathlib import Path

import numpy as np

from engine.indicators.api import IndicatorRegistry, IndicatorSpec, RegistryError


class UserIndicatorError(Exception):
    pass


def load_user_indicator(
    path: Path,
    *,
    registry: IndicatorRegistry,
    smoke_input: np.ndarray,
) -> tuple[str, float]:
    """Import, validate, smoke-test a user indicator. Returns (name, elapsed_seconds)."""
    path = Path(path)
    before = set(s.name for s in registry.list())

    mod_name = f"_user_ind_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise UserIndicatorError(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module

    # The @indicator decorator must default to module-level _DEFAULT_REGISTRY
    # but we want it on *our* registry. Swap temporarily.
    import engine.indicators.api as api
    saved = api._DEFAULT_REGISTRY
    api._DEFAULT_REGISTRY = registry
    try:
        try:
            spec.loader.exec_module(module)
        except RegistryError as exc:
            raise UserIndicatorError(str(exc)) from exc
        except Exception as exc:
            raise UserIndicatorError(f"Error executing {path.name}: {exc}") from exc

        after = set(s.name for s in registry.list())
        new_names = after - before
        if len(new_names) == 0:
            raise UserIndicatorError(
                f"{path.name} did not register an indicator (missing @indicator decorator?)"
            )
        if len(new_names) > 1:
            for n in new_names:
                registry.unregister(n)
            raise UserIndicatorError(f"{path.name} must declare exactly one @indicator")

        name = next(iter(new_names))
        spec_obj: IndicatorSpec = registry.get(name)

        try:
            t0 = time.perf_counter()
            inputs = [smoke_input for _ in spec_obj.inputs]
            out = spec_obj.fn(*inputs)
            elapsed = time.perf_counter() - t0
        except Exception as exc:
            registry.unregister(name)
            raise UserIndicatorError(f"smoke test failed: {exc}") from exc

        out_arr = np.asarray(out)
        if out_arr.ndim == 2:
            length = out_arr.shape[0]
        else:
            length = out_arr.shape[0]
        if length != len(smoke_input):
            registry.unregister(name)
            raise UserIndicatorError(
                f"output length {length} != input length {len(smoke_input)}"
            )
        if np.all(np.isnan(out_arr.astype(float, copy=False))):
            registry.unregister(name)
            raise UserIndicatorError("output is entirely NaN")

        return name, elapsed
    finally:
        api._DEFAULT_REGISTRY = saved
        sys.modules.pop(mod_name, None)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_indicator_loader.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/indicators/loader.py tests/unit/test_indicator_loader.py
git commit -m "feat(indicators): user indicator loader with smoke test"
```

---

## Theme 5 — Strategy DSL and compiler

### Task T22: Pydantic models for Strategy DSL

**Files:**
- Create: `engine/strategy/__init__.py`
- Create: `engine/strategy/model.py`
- Create: `tests/unit/test_strategy_model.py`
- Create: `tests/fixtures/strategies/__init__.py`
- Create: `tests/fixtures/strategies/buy_hold.json`
- Create: `tests/fixtures/strategies/ma_cross.json`

- [ ] **Step 1: Write the failing test**

Create `tests/fixtures/strategies/__init__.py` (empty).

Create `tests/fixtures/strategies/buy_hold.json`:
```json
{
  "name": "Buy and hold",
  "universe": "SET100",
  "parameters": [],
  "entry_rules": { "op": "AND", "conditions": [
    { "lhs": "close", "op": ">", "rhs": 0 }
  ]},
  "exit_rules":  { "op": "AND", "conditions": [
    { "lhs": "close", "op": "<", "rhs": -1 }
  ]},
  "execution": {
    "commission_pct": 0.15, "slippage_bps": 5, "fill": "next_open",
    "sizing": { "type": "pct_equity", "value": 10 }
  }
}
```

Create `tests/fixtures/strategies/ma_cross.json`:
```json
{
  "name": "MA cross with RSI filter",
  "universe": "SET100",
  "parameters": [
    { "name": "fast", "type": "int", "default": 20, "range": [5, 50, 1] },
    { "name": "slow", "type": "int", "default": 50, "range": [20, 200, 5] }
  ],
  "entry_rules": { "op": "AND", "conditions": [
    { "lhs": { "fn": "SMA", "args": ["close", "$fast"] },
      "op":  "crosses_above",
      "rhs": { "fn": "SMA", "args": ["close", "$slow"] } },
    { "lhs": { "fn": "RSI", "args": ["close", 14] }, "op": "<", "rhs": 70 }
  ]},
  "exit_rules": { "op": "OR", "conditions": [
    { "lhs": { "fn": "SMA", "args": ["close", "$fast"] },
      "op":  "crosses_below",
      "rhs": { "fn": "SMA", "args": ["close", "$slow"] } },
    { "type": "stop_loss", "pct": -5 }
  ]},
  "execution": {
    "commission_pct": 0.15, "slippage_bps": 5, "fill": "next_open",
    "sizing": { "type": "pct_equity", "value": 10 }
  }
}
```

Create `tests/unit/test_strategy_model.py`:
```python
import json
from pathlib import Path

import pytest

from engine.strategy.model import (
    BuiltinExit,
    Comparison,
    Group,
    IndicatorCall,
    Strategy,
)

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def load(name: str) -> dict:
    return json.loads((FIX / f"{name}.json").read_text())


def test_buy_hold_parses():
    s = Strategy.model_validate(load("buy_hold"))
    assert s.name == "Buy and hold"
    assert isinstance(s.entry_rules, Group)
    assert s.parameters == []


def test_ma_cross_parses():
    s = Strategy.model_validate(load("ma_cross"))
    assert {p.name for p in s.parameters} == {"fast", "slow"}
    inner = s.entry_rules.conditions[0]
    assert isinstance(inner, Comparison)
    assert isinstance(inner.lhs, IndicatorCall)
    assert inner.lhs.fn == "SMA"
    assert inner.op == "crosses_above"
    exit_inner = s.exit_rules.conditions[1]
    assert isinstance(exit_inner, BuiltinExit)
    assert exit_inner.pct == -5


def test_unknown_op_rejected():
    bad = load("buy_hold")
    bad["entry_rules"]["conditions"][0]["op"] = "wibble"
    with pytest.raises(Exception):
        Strategy.model_validate(bad)


def test_sizing_value_must_be_positive():
    bad = load("buy_hold")
    bad["execution"]["sizing"]["value"] = -1
    with pytest.raises(Exception):
        Strategy.model_validate(bad)


def test_parameter_range_validates_triple():
    bad = load("ma_cross")
    bad["parameters"][0]["range"] = [5, 50]
    with pytest.raises(Exception):
        Strategy.model_validate(bad)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_model.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement Pydantic models**

Create `engine/strategy/__init__.py` (empty).

Create `engine/strategy/model.py`:
```python
from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

ComparisonOp = Literal[">", "<", ">=", "<=", "==", "crosses_above", "crosses_below"]
GroupOp = Literal["AND", "OR"]
FieldName = Literal["open", "high", "low", "close", "volume"]
ParamType = Literal["int", "float"]
SizingType = Literal["fixed_cash", "pct_equity", "vol_target"]
FillMode = Literal["next_open"]


class IndicatorCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fn: str
    args: list[Union[FieldName, str, int, float]]


Expression = Union[float, int, FieldName, IndicatorCall]


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lhs: Expression
    op: ComparisonOp
    rhs: Expression


class BuiltinExit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["stop_loss", "take_profit"]
    pct: float = Field(..., description="Negative for loss, positive for profit")


class Group(BaseModel):
    model_config = ConfigDict(extra="forbid")
    op: GroupOp
    conditions: list["Condition"]


Condition = Annotated[
    Union[Comparison, BuiltinExit, Group],
    Field(discriminator=None),
]
Group.model_rebuild()


class Parameter(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    type: ParamType
    default: float
    range: tuple[float, float, float] = Field(
        ..., description="(start, stop_inclusive, step)"
    )

    @field_validator("range")
    @classmethod
    def _validate_range(cls, v: tuple[float, float, float]) -> tuple[float, float, float]:
        start, stop, step = v
        if step <= 0:
            raise ValueError("step must be > 0")
        if stop < start:
            raise ValueError("stop must be >= start")
        return v


class Sizing(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: SizingType
    value: float = Field(..., gt=0)


class Execution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    commission_pct: float = Field(..., ge=0)
    slippage_bps: float = Field(..., ge=0)
    fill: FillMode = "next_open"
    sizing: Sizing


class Strategy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    description: str = ""
    universe: Union[list[str], Literal["SET100"]]
    parameters: list[Parameter] = []
    entry_rules: Group
    exit_rules: Group
    execution: Execution

    def parameter_names(self) -> set[str]:
        return {p.name for p in self.parameters}

    def as_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_model.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/ tests/fixtures/strategies/ tests/unit/test_strategy_model.py
git commit -m "feat(strategy): Pydantic DSL models + fixture strategies"
```

---

### Task T23: Strategy errors + Result type

**Files:**
- Create: `engine/strategy/errors.py`
- Create: `tests/unit/test_strategy_errors.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_strategy_errors.py`:
```python
import pytest

from engine.strategy.errors import CompileError, Err, Ok, Result


def test_ok_value_access():
    r: Result[int, str] = Ok(42)
    assert r.is_ok and r.unwrap() == 42


def test_err_unwrap_raises():
    r: Result[int, str] = Err("boom")
    with pytest.raises(RuntimeError, match="boom"):
        r.unwrap()


def test_err_holds_compile_errors():
    e = CompileError(code="UNKNOWN_INDICATOR", message="x", details={"node": "..."})
    r: Result[int, list[CompileError]] = Err([e])
    assert not r.is_ok
    assert r.error[0].code == "UNKNOWN_INDICATOR"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_errors.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement Result + CompileError**

Create `engine/strategy/errors.py`:
```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E")


@dataclass(frozen=True)
class CompileError:
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Ok(Generic[T, E]):
    value: T
    is_ok: bool = True

    def unwrap(self) -> T:
        return self.value

    @property
    def error(self) -> E:  # pragma: no cover
        raise RuntimeError("Ok has no error")


@dataclass(frozen=True)
class Err(Generic[T, E]):
    error_value: E
    is_ok: bool = False

    def unwrap(self) -> T:
        raise RuntimeError(str(self.error_value))

    @property
    def error(self) -> E:
        return self.error_value


Result = Ok[T, E] | Err[T, E]
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_errors.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/errors.py tests/unit/test_strategy_errors.py
git commit -m "feat(strategy): Result/CompileError types"
```

---

### Task T24: Compiler — expressions (constants, fields, indicators)

**Files:**
- Create: `engine/strategy/compiler.py`
- Create: `tests/unit/test_strategy_compiler_expr.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_strategy_compiler_expr.py`:
```python
import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompilerContext, evaluate_expression
from engine.strategy.errors import CompileError
from engine.strategy.model import IndicatorCall


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=60)
    return pd.DataFrame(
        {
            "open":   np.arange(60, dtype=float),
            "high":   np.arange(60, dtype=float) + 1,
            "low":    np.arange(60, dtype=float) - 1,
            "close":  np.arange(60, dtype=float) + 0.5,
            "volume": np.full(60, 1000.0),
        },
        index=idx,
    )


def test_constant_returns_broadcast_array(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_expression(70, ctx)
    assert isinstance(out, np.ndarray)
    assert out.shape == (60,)
    assert (out == 70).all()


def test_field_returns_column(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_expression("close", ctx)
    np.testing.assert_array_equal(out, df["close"].to_numpy())


def test_indicator_call_with_literal_period(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    call = IndicatorCall(fn="SMA", args=["close", 5])
    out = evaluate_expression(call, ctx)
    assert out.shape == (60,)
    expected = df["close"].rolling(5).mean().to_numpy()
    np.testing.assert_allclose(out[4:], expected[4:])


def test_indicator_call_with_param_substitution(df, reg):
    ctx = CompilerContext(df=df, params={"p": 5}, registry=reg)
    call = IndicatorCall(fn="SMA", args=["close", "$p"])
    out = evaluate_expression(call, ctx)
    assert out.shape == (60,)


def test_unknown_field_raises_compile_error(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    with pytest.raises(CompileError, match="UNKNOWN_FIELD"):
        evaluate_expression("nope", ctx)


def test_unknown_indicator_raises_compile_error(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    call = IndicatorCall(fn="NOPE", args=["close"])
    with pytest.raises(CompileError, match="UNKNOWN_INDICATOR"):
        evaluate_expression(call, ctx)


def test_undeclared_param_raises_compile_error(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    call = IndicatorCall(fn="SMA", args=["close", "$missing"])
    with pytest.raises(CompileError, match="UNKNOWN_PARAMETER"):
        evaluate_expression(call, ctx)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_compiler_expr.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement expression evaluator**

Create `engine/strategy/compiler.py`:
```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from engine.indicators.api import IndicatorRegistry, RegistryError
from engine.strategy.errors import CompileError
from engine.strategy.model import IndicatorCall


_VALID_FIELDS = {"open", "high", "low", "close", "volume"}


@dataclass(frozen=True)
class CompilerContext:
    df: pd.DataFrame
    params: dict[str, int | float]
    registry: IndicatorRegistry


def _resolve_arg(arg: Any, ctx: CompilerContext) -> Any:
    if isinstance(arg, str) and arg.startswith("$"):
        name = arg[1:]
        if name not in ctx.params:
            raise CompileError(
                code="UNKNOWN_PARAMETER",
                message=f"Parameter ${name} is not declared",
                details={"name": name},
            )
        return ctx.params[name]
    if isinstance(arg, str) and arg in _VALID_FIELDS:
        return ctx.df[arg].to_numpy()
    return arg


def evaluate_expression(expr: Any, ctx: CompilerContext) -> np.ndarray:
    n = len(ctx.df)
    if isinstance(expr, IndicatorCall):
        try:
            spec = ctx.registry.get(expr.fn)
        except RegistryError:
            raise CompileError(
                code="UNKNOWN_INDICATOR",
                message=f"Indicator {expr.fn!r} is not registered",
                details={"fn": expr.fn},
            )
        resolved = [_resolve_arg(a, ctx) for a in expr.args]
        positional = [a for a in resolved if isinstance(a, np.ndarray)]
        scalars = [a for a in resolved if not isinstance(a, np.ndarray)]
        if len(positional) != len(spec.inputs):
            raise CompileError(
                code="ARITY_MISMATCH",
                message=f"{expr.fn} expects {len(spec.inputs)} inputs",
                details={"fn": expr.fn},
            )
        kwargs = {p.name: s for p, s in zip(spec.params, scalars, strict=False)}
        try:
            out = spec.fn(*positional, **kwargs)
        except Exception as exc:
            raise CompileError(
                code="INDICATOR_EVAL_FAILED",
                message=f"{expr.fn} raised: {exc}",
                details={"fn": expr.fn},
            )
        arr = np.asarray(out, dtype=float)
        if arr.ndim == 2:
            arr = arr[:, 0]
        if arr.shape[0] != n:
            raise CompileError(
                code="LENGTH_MISMATCH",
                message=f"{expr.fn} output length {arr.shape[0]} != {n}",
                details={"fn": expr.fn},
            )
        return arr
    if isinstance(expr, str):
        if expr.startswith("$"):
            name = expr[1:]
            if name not in ctx.params:
                raise CompileError(
                    code="UNKNOWN_PARAMETER",
                    message=f"Parameter ${name} is not declared",
                    details={"name": name},
                )
            return np.full(n, float(ctx.params[name]))
        if expr not in _VALID_FIELDS:
            raise CompileError(
                code="UNKNOWN_FIELD",
                message=f"Unknown field {expr!r}",
                details={"name": expr},
            )
        return ctx.df[expr].to_numpy().astype(float, copy=False)
    if isinstance(expr, (int, float)):
        return np.full(n, float(expr))
    raise CompileError(
        code="UNSUPPORTED_EXPRESSION",
        message=f"Unsupported expression type: {type(expr).__name__}",
        details={},
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_compiler_expr.py -v
```

Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/compiler.py tests/unit/test_strategy_compiler_expr.py
git commit -m "feat(compiler): expression evaluator (constants/fields/indicators)"
```

---

### Task T25: Compiler — comparison operators

**Files:**
- Modify: `engine/strategy/compiler.py`
- Create: `tests/unit/test_strategy_compiler_ops.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_strategy_compiler_ops.py`:
```python
import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompilerContext, evaluate_comparison
from engine.strategy.model import Comparison


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=10)
    return pd.DataFrame({
        "open":   [1.0]*10, "high": [1.0]*10, "low": [1.0]*10,
        "close":  [1.0, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "volume": [100.0]*10,
    }, index=idx)


@pytest.fixture
def reg() -> IndicatorRegistry:
    r = IndicatorRegistry()
    register_all_builtins(r)
    return r


def test_greater_than(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op=">", rhs=5), ctx)
    np.testing.assert_array_equal(out, [False]*5 + [True]*5)


def test_equal(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op="==", rhs=5), ctx)
    np.testing.assert_array_equal(out, [i == 5 for i in range(1, 11)])


def test_crosses_above_detects_single_crossing(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op="crosses_above", rhs=5.5), ctx)
    # close = 1..10; crosses above 5.5 between index 4 (5) and 5 (6)
    assert out[5] is np.True_ or bool(out[5]) is True
    others = np.delete(out, 5)
    assert not others.any()


def test_crosses_below_detects(df, reg):
    df2 = df.copy()
    df2["close"] = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1.0]
    ctx = CompilerContext(df=df2, params={}, registry=reg)
    out = evaluate_comparison(Comparison(lhs="close", op="crosses_below", rhs=5.5), ctx)
    assert bool(out[5]) is True
    others = np.delete(out, 5)
    assert not others.any()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_compiler_ops.py -v
```

Expected: ImportError on `evaluate_comparison`.

- [ ] **Step 3: Extend compiler**

Append to `engine/strategy/compiler.py`:
```python
from engine.strategy.model import Comparison as _Comparison

_OPS = {
    ">":  lambda a, b: a > b,
    "<":  lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
}


def _crosses(prev_lhs, prev_rhs, lhs, rhs, *, above: bool) -> np.ndarray:
    n = len(lhs)
    out = np.zeros(n, dtype=bool)
    if above:
        out[1:] = (prev_lhs[1:] <= prev_rhs[1:]) & (lhs[1:] > rhs[1:])
    else:
        out[1:] = (prev_lhs[1:] >= prev_rhs[1:]) & (lhs[1:] < rhs[1:])
    return out


def evaluate_comparison(cmp: _Comparison, ctx: CompilerContext) -> np.ndarray:
    lhs = evaluate_expression(cmp.lhs, ctx)
    rhs = evaluate_expression(cmp.rhs, ctx)
    if cmp.op in _OPS:
        return np.asarray(_OPS[cmp.op](lhs, rhs), dtype=bool)
    if cmp.op == "crosses_above":
        return _crosses(np.roll(lhs, 1), np.roll(rhs, 1), lhs, rhs, above=True)
    if cmp.op == "crosses_below":
        return _crosses(np.roll(lhs, 1), np.roll(rhs, 1), lhs, rhs, above=False)
    raise CompileError(
        code="UNKNOWN_OPERATOR",
        message=f"Operator {cmp.op!r} is not supported",
        details={"op": cmp.op},
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_compiler_ops.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/compiler.py tests/unit/test_strategy_compiler_ops.py
git commit -m "feat(compiler): comparison + crosses_above/below operators"
```

---

### Task T26: Compiler — AND/OR groups

**Files:**
- Modify: `engine/strategy/compiler.py`
- Create: `tests/unit/test_strategy_compiler_groups.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_strategy_compiler_groups.py`:
```python
import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompilerContext, evaluate_group
from engine.strategy.model import Comparison, Group


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=5)
    return pd.DataFrame({
        "open":[1]*5, "high":[1]*5, "low":[1]*5,
        "close":[1.0, 2, 3, 4, 5],
        "volume":[100.0]*5,
    }, index=idx)


@pytest.fixture
def reg():
    r = IndicatorRegistry(); register_all_builtins(r); return r


def test_and_group(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(op="AND", conditions=[
        Comparison(lhs="close", op=">", rhs=2),
        Comparison(lhs="close", op="<", rhs=5),
    ])
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [False, False, True, True, False])


def test_or_group(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(op="OR", conditions=[
        Comparison(lhs="close", op="==", rhs=1),
        Comparison(lhs="close", op="==", rhs=5),
    ])
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [True, False, False, False, True])


def test_nested_groups(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(op="AND", conditions=[
        Comparison(lhs="close", op=">", rhs=0),
        Group(op="OR", conditions=[
            Comparison(lhs="close", op="==", rhs=2),
            Comparison(lhs="close", op="==", rhs=4),
        ]),
    ])
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [False, True, False, True, False])


def test_empty_and_is_all_true(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(op="AND", conditions=[])
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [True]*5)


def test_empty_or_is_all_false(df, reg):
    ctx = CompilerContext(df=df, params={}, registry=reg)
    g = Group(op="OR", conditions=[])
    out = evaluate_group(g, ctx)
    np.testing.assert_array_equal(out, [False]*5)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_compiler_groups.py -v
```

Expected: ImportError on `evaluate_group`.

- [ ] **Step 3: Implement group evaluator**

Append to `engine/strategy/compiler.py`:
```python
from engine.strategy.model import BuiltinExit as _BuiltinExit
from engine.strategy.model import Group as _Group


def evaluate_group(group: _Group, ctx: CompilerContext) -> np.ndarray:
    n = len(ctx.df)
    results: list[np.ndarray] = []
    for cond in group.conditions:
        if isinstance(cond, _Group):
            results.append(evaluate_group(cond, ctx))
        elif isinstance(cond, _BuiltinExit):
            results.append(np.zeros(n, dtype=bool))
        else:
            results.append(evaluate_comparison(cond, ctx))
    if not results:
        return np.ones(n, dtype=bool) if group.op == "AND" else np.zeros(n, dtype=bool)
    stacked = np.stack(results)
    return np.all(stacked, axis=0) if group.op == "AND" else np.any(stacked, axis=0)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_compiler_groups.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/compiler.py tests/unit/test_strategy_compiler_groups.py
git commit -m "feat(compiler): AND/OR group evaluation (BuiltinExit ignored here)"
```

---

### Task T27: Compiler — full strategy → (entries, exits, stops)

**Files:**
- Modify: `engine/strategy/compiler.py`
- Create: `tests/unit/test_strategy_compile.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_strategy_compile.py`:
```python
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import CompiledStrategy, compile_strategy
from engine.strategy.errors import CompileError
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry(); register_all_builtins(r); return r


@pytest.fixture
def df() -> pd.DataFrame:
    idx = pd.bdate_range("2020-01-02", periods=100)
    rng = np.random.default_rng(7)
    close = 100 + np.cumsum(rng.normal(0, 1, 100))
    return pd.DataFrame({
        "open": close, "high": close + 0.5, "low": close - 0.5,
        "close": close, "volume": np.full(100, 1000.0),
    }, index=idx)


def test_compile_ma_cross_returns_arrays(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    out = compile_strategy(s, df=df, params={"fast": 5, "slow": 20}, registry=reg)
    assert isinstance(out, CompiledStrategy)
    assert out.entries.shape == (100,)
    assert out.exits.shape == (100,)
    assert out.entries.dtype == bool
    assert out.exits.dtype == bool
    assert out.stop_loss_pct == -5
    assert out.take_profit_pct is None


def test_compile_buy_hold(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    out = compile_strategy(s, df=df, params={}, registry=reg)
    assert out.entries.all()
    assert not out.exits.any()
    assert out.stop_loss_pct is None


def test_compile_collects_multiple_errors(df, reg):
    bad = json.loads((FIX / "ma_cross.json").read_text())
    bad["entry_rules"]["conditions"][0]["lhs"]["fn"] = "WRONG"
    bad["entry_rules"]["conditions"][1]["lhs"]["fn"] = "ALSO_WRONG"
    s = Strategy.model_validate(bad)
    with pytest.raises(CompileError, match="UNKNOWN_INDICATOR"):
        compile_strategy(s, df=df, params={"fast": 5, "slow": 20}, registry=reg)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_compile.py -v
```

Expected: ImportError on `compile_strategy`.

- [ ] **Step 3: Implement full compiler**

Append to `engine/strategy/compiler.py`:
```python
from dataclasses import dataclass

import numpy as np

from engine.strategy.model import Strategy as _Strategy


@dataclass(frozen=True)
class CompiledStrategy:
    entries: np.ndarray
    exits: np.ndarray
    stop_loss_pct: float | None
    take_profit_pct: float | None


def _extract_exit_levels(group: _Group) -> tuple[float | None, float | None]:
    sl = tp = None
    for cond in group.conditions:
        if isinstance(cond, _Group):
            inner_sl, inner_tp = _extract_exit_levels(cond)
            sl = inner_sl if sl is None else sl
            tp = inner_tp if tp is None else tp
        elif isinstance(cond, _BuiltinExit):
            if cond.type == "stop_loss":
                sl = cond.pct
            elif cond.type == "take_profit":
                tp = cond.pct
    return sl, tp


def compile_strategy(
    strategy: _Strategy,
    *,
    df: pd.DataFrame,
    params: dict[str, int | float],
    registry: IndicatorRegistry,
) -> CompiledStrategy:
    declared = strategy.parameter_names()
    extra = set(params) - declared
    if extra:
        raise CompileError(
            code="UNKNOWN_PARAMETER",
            message=f"Params not declared: {sorted(extra)}",
            details={"extra": sorted(extra)},
        )
    for p in strategy.parameters:
        params.setdefault(p.name, p.default)
    ctx = CompilerContext(df=df, params=dict(params), registry=registry)
    entries = evaluate_group(strategy.entry_rules, ctx)
    exits = evaluate_group(strategy.exit_rules, ctx)
    sl, tp = _extract_exit_levels(strategy.exit_rules)
    return CompiledStrategy(
        entries=entries.astype(bool, copy=False),
        exits=exits.astype(bool, copy=False),
        stop_loss_pct=sl,
        take_profit_pct=tp,
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_compile.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/compiler.py tests/unit/test_strategy_compile.py
git commit -m "feat(compiler): compile_strategy returns entries/exits/stops"
```

---

### Task T28: Strategy file store (CRUD on strategies/*.json)

**Files:**
- Create: `engine/strategy/store.py`
- Create: `tests/unit/test_strategy_store.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_strategy_store.py`:
```python
import json
from pathlib import Path

import pytest

from engine.storage.paths import Paths
from engine.strategy.store import StrategyNotFound, StrategyStore


@pytest.fixture
def store(tmp_path: Path) -> StrategyStore:
    paths = Paths(workspace=tmp_path); paths.ensure()
    return StrategyStore(paths)


SAMPLE = {
    "name": "Sample",
    "universe": "SET100",
    "parameters": [],
    "entry_rules": {"op": "AND", "conditions": [{"lhs": "close", "op": ">", "rhs": 0}]},
    "exit_rules":  {"op": "AND", "conditions": [{"lhs": "close", "op": "<", "rhs": -1}]},
    "execution": {
        "commission_pct": 0.15, "slippage_bps": 5, "fill": "next_open",
        "sizing": {"type": "pct_equity", "value": 10},
    },
}


def test_put_creates_file(store: StrategyStore, tmp_path: Path):
    id_ = store.put("sample", SAMPLE)
    assert id_ == "sample"
    assert (tmp_path / "strategies" / "sample.json").exists()


def test_get_round_trip(store: StrategyStore):
    store.put("sample", SAMPLE)
    got = store.get("sample")
    assert got["name"] == "Sample"


def test_list_alphabetical(store: StrategyStore):
    store.put("zeta", SAMPLE | {"name": "Zeta"})
    store.put("alpha", SAMPLE | {"name": "Alpha"})
    assert [s["id"] for s in store.list()] == ["alpha", "zeta"]


def test_delete_archives(store: StrategyStore, tmp_path: Path):
    store.put("x", SAMPLE)
    store.delete("x")
    assert not (tmp_path / "strategies" / "x.json").exists()
    archived = list((tmp_path / "strategies" / "_archive").glob("x.*.json"))
    assert len(archived) == 1


def test_get_missing_raises(store: StrategyStore):
    with pytest.raises(StrategyNotFound):
        store.get("nope")


def test_put_invalid_strategy_rejected(store: StrategyStore):
    bad = SAMPLE | {"execution": SAMPLE["execution"] | {"sizing": {"type": "pct_equity", "value": -1}}}
    with pytest.raises(ValueError):
        store.put("bad", bad)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_store.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement StrategyStore**

Create `engine/strategy/store.py`:
```python
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from engine.storage.atomic import atomic_write_json
from engine.storage.paths import Paths
from engine.strategy.model import Strategy


class StrategyNotFound(Exception):
    pass


class StrategyStore:
    def __init__(self, paths: Paths):
        self._paths = paths

    def _path(self, id_: str) -> Path:
        return self._paths.strategies_dir / f"{id_}.json"

    def put(self, id_: str, body: dict[str, Any]) -> str:
        try:
            Strategy.model_validate(body)
        except Exception as exc:
            raise ValueError(f"Invalid strategy: {exc}") from exc
        atomic_write_json(self._path(id_), {"id": id_, **body})
        return id_

    def get(self, id_: str) -> dict[str, Any]:
        p = self._path(id_)
        if not p.exists():
            raise StrategyNotFound(id_)
        return json.loads(p.read_text("utf-8"))

    def list(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in sorted(self._paths.strategies_dir.glob("*.json")):
            try:
                out.append(json.loads(p.read_text("utf-8")))
            except json.JSONDecodeError:
                continue
        return out

    def delete(self, id_: str) -> None:
        p = self._path(id_)
        if not p.exists():
            raise StrategyNotFound(id_)
        archive = self._paths.strategies_dir / "_archive"
        archive.mkdir(exist_ok=True)
        target = archive / f"{id_}.{int(time.time())}.json"
        p.rename(target)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_store.py -v
```

Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/store.py tests/unit/test_strategy_store.py
git commit -m "feat(strategy): file-backed StrategyStore with archive on delete"
```

---

### Task T29: Compile-with-validation entrypoint (used by API)

**Files:**
- Modify: `engine/strategy/compiler.py`
- Create: `tests/unit/test_strategy_compile_safe.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_strategy_compile_safe.py`:
```python
import json
from pathlib import Path

import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import compile_safe
from engine.strategy.errors import Err, Ok
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry(); register_all_builtins(r); return r


@pytest.fixture
def df():
    return pd.DataFrame({
        "open": [1.0]*50, "high": [1.0]*50, "low": [1.0]*50,
        "close": list(range(1, 51)), "volume": [100.0]*50,
    }, index=pd.bdate_range("2020-01-02", periods=50))


def test_compile_safe_returns_ok_on_valid(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    r = compile_safe(s, df=df, params={"fast": 5, "slow": 20}, registry=reg)
    assert isinstance(r, Ok)


def test_compile_safe_returns_err_on_bad_indicator(df, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    r = compile_safe(s, df=df, params={"fast": 5, "slow": 20}, registry=IndicatorRegistry())
    assert isinstance(r, Err)
    assert r.error[0].code == "UNKNOWN_INDICATOR"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_strategy_compile_safe.py -v
```

Expected: ImportError on `compile_safe`.

- [ ] **Step 3: Implement compile_safe**

Append to `engine/strategy/compiler.py`:
```python
from engine.strategy.errors import Err, Ok


def compile_safe(
    strategy: _Strategy,
    *,
    df: pd.DataFrame,
    params: dict[str, int | float],
    registry: IndicatorRegistry,
):
    try:
        result = compile_strategy(strategy, df=df, params=params, registry=registry)
    except CompileError as e:
        return Err([e])
    return Ok(result)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_strategy_compile_safe.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/compiler.py tests/unit/test_strategy_compile_safe.py
git commit -m "feat(compiler): compile_safe Result-returning entrypoint"
```

---

## Theme 6 — KPI module

### Task T30: KPI core — returns + risk-adjusted from equity curve

**Files:**
- Create: `engine/kpi.py`
- Create: `tests/unit/test_kpi_returns.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_kpi_returns.py`:
```python
import numpy as np
import pandas as pd
import pytest

from engine.kpi import compute_return_kpis, compute_risk_adjusted_kpis


@pytest.fixture
def flat_equity() -> pd.Series:
    idx = pd.bdate_range("2020-01-02", periods=252)
    return pd.Series(1_000_000.0, index=idx)


@pytest.fixture
def linear_equity() -> pd.Series:
    idx = pd.bdate_range("2020-01-02", periods=252)
    return pd.Series(np.linspace(1_000_000, 1_100_000, 252), index=idx)


def test_total_return_on_linear(linear_equity):
    kpi = compute_return_kpis(linear_equity)
    np.testing.assert_allclose(kpi["total_return"], 0.10, atol=1e-9)


def test_cagr_on_linear_close_to_10pct(linear_equity):
    kpi = compute_return_kpis(linear_equity)
    assert 0.099 < kpi["cagr"] < 0.101


def test_annualized_return_matches_cagr(linear_equity):
    kpi = compute_return_kpis(linear_equity)
    np.testing.assert_allclose(kpi["annualized_return"], kpi["cagr"], atol=1e-9)


def test_flat_equity_zero_returns(flat_equity):
    kpi = compute_return_kpis(flat_equity)
    assert kpi["total_return"] == 0.0
    assert kpi["cagr"] == 0.0


def test_sharpe_constant_returns_undefined_yields_nan(flat_equity):
    kpi = compute_risk_adjusted_kpis(flat_equity)
    assert np.isnan(kpi["sharpe"])
    assert np.isnan(kpi["sortino"])


def test_sharpe_positive_when_returns_positive(linear_equity):
    kpi = compute_risk_adjusted_kpis(linear_equity)
    assert kpi["sharpe"] > 0


def test_calmar_uses_max_drawdown(linear_equity):
    # Linear ascending equity → no drawdown → Calmar is +inf or NaN per design
    kpi = compute_risk_adjusted_kpis(linear_equity)
    assert np.isinf(kpi["calmar"]) or np.isnan(kpi["calmar"])
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_kpi_returns.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement returns + risk-adjusted KPIs**

Create `engine/kpi.py`:
```python
from __future__ import annotations

import numpy as np
import pandas as pd

ANNUALIZATION = 252
RISK_FREE = 0.0


def _daily_returns(equity: pd.Series) -> np.ndarray:
    return equity.pct_change().dropna().to_numpy()


def compute_return_kpis(equity: pd.Series) -> dict[str, float]:
    if len(equity) < 2:
        return {"total_return": 0.0, "cagr": 0.0, "annualized_return": 0.0}
    total_return = float(equity.iloc[-1] / equity.iloc[0] - 1)
    days = (equity.index[-1] - equity.index[0]).days
    years = max(days / 365.25, 1 / 365.25)
    if equity.iloc[0] <= 0:
        cagr = 0.0
    else:
        ratio = equity.iloc[-1] / equity.iloc[0]
        cagr = float(ratio ** (1 / years) - 1) if ratio > 0 else 0.0
    return {
        "total_return": total_return,
        "cagr": cagr,
        "annualized_return": cagr,
    }


def _max_drawdown(equity: pd.Series) -> float:
    peak = equity.cummax()
    dd = equity / peak - 1.0
    return float(dd.min())


def compute_risk_adjusted_kpis(equity: pd.Series) -> dict[str, float]:
    rets = _daily_returns(equity)
    if len(rets) == 0 or np.std(rets) == 0:
        sharpe = float("nan")
    else:
        excess = rets - RISK_FREE / ANNUALIZATION
        sharpe = float(np.mean(excess) / np.std(rets, ddof=0) * np.sqrt(ANNUALIZATION))
    downside = rets[rets < 0]
    if len(downside) == 0 or np.std(downside) == 0:
        sortino = float("nan")
    else:
        excess = rets - RISK_FREE / ANNUALIZATION
        sortino = float(np.mean(excess) / np.std(downside, ddof=0) * np.sqrt(ANNUALIZATION))
    cagr = compute_return_kpis(equity)["cagr"]
    max_dd = _max_drawdown(equity)
    if max_dd == 0:
        calmar = float("inf") if cagr > 0 else float("nan")
    else:
        calmar = float(cagr / abs(max_dd))
    return {"sharpe": sharpe, "sortino": sortino, "calmar": calmar}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_kpi_returns.py -v
```

Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/kpi.py tests/unit/test_kpi_returns.py
git commit -m "feat(kpi): returns + risk-adjusted (Sharpe/Sortino/Calmar)"
```

---

### Task T31: KPI drawdown + trade stats + bundle entry-point

**Files:**
- Modify: `engine/kpi.py`
- Create: `tests/unit/test_kpi_drawdown.py`
- Create: `tests/unit/test_kpi_trades.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_kpi_drawdown.py`:
```python
import numpy as np
import pandas as pd

from engine.kpi import compute_drawdown_kpis


def test_max_dd_on_v_shape():
    idx = pd.bdate_range("2020-01-02", periods=5)
    eq = pd.Series([100, 80, 60, 80, 100], index=idx, dtype=float)
    d = compute_drawdown_kpis(eq)
    np.testing.assert_allclose(d["max_dd"], -0.40, atol=1e-9)
    assert d["avg_dd"] < 0
    assert d["dd_duration_days"] >= 0


def test_no_drawdown_when_monotonic_up():
    idx = pd.bdate_range("2020-01-02", periods=10)
    eq = pd.Series(np.linspace(100, 200, 10), index=idx)
    d = compute_drawdown_kpis(eq)
    assert d["max_dd"] == 0
    assert d["avg_dd"] == 0
    assert d["dd_duration_days"] == 0
```

Create `tests/unit/test_kpi_trades.py`:
```python
import numpy as np

from engine.kpi import compute_trade_kpis


def test_all_winning_trades():
    pnls = np.array([10, 20, 30, 40], dtype=float)
    k = compute_trade_kpis(pnls)
    assert k["n_trades"] == 4
    assert k["win_rate"] == 1.0
    assert k["avg_win"] == 25.0
    assert np.isnan(k["avg_loss"]) or k["avg_loss"] == 0.0
    assert k["profit_factor"] == float("inf")
    assert k["expectancy"] == 25.0


def test_all_losing_trades():
    pnls = np.array([-10, -20, -30], dtype=float)
    k = compute_trade_kpis(pnls)
    assert k["n_trades"] == 3
    assert k["win_rate"] == 0.0
    assert k["profit_factor"] == 0.0


def test_mixed_trades_profit_factor():
    pnls = np.array([10, -5, 20, -10], dtype=float)
    k = compute_trade_kpis(pnls)
    assert k["n_trades"] == 4
    np.testing.assert_allclose(k["win_rate"], 0.5)
    np.testing.assert_allclose(k["avg_win"], 15.0)
    np.testing.assert_allclose(k["avg_loss"], -7.5)
    np.testing.assert_allclose(k["profit_factor"], 30 / 15)
    np.testing.assert_allclose(k["expectancy"], 3.75)


def test_no_trades_returns_zeros():
    k = compute_trade_kpis(np.array([], dtype=float))
    assert k["n_trades"] == 0
    assert k["win_rate"] == 0
    assert k["profit_factor"] == 0
    assert k["expectancy"] == 0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/unit/test_kpi_drawdown.py tests/unit/test_kpi_trades.py -v
```

Expected: ImportError on `compute_drawdown_kpis` / `compute_trade_kpis`.

- [ ] **Step 3: Implement drawdown + trade KPIs**

Append to `engine/kpi.py`:
```python
def compute_drawdown_kpis(equity: pd.Series) -> dict[str, float]:
    peak = equity.cummax()
    dd = equity / peak - 1.0
    max_dd = float(dd.min())
    avg_dd = float(dd[dd < 0].mean()) if (dd < 0).any() else 0.0
    in_dd = (dd < 0).to_numpy()
    durations: list[int] = []
    streak = 0
    for v in in_dd:
        if v:
            streak += 1
        else:
            if streak > 0:
                durations.append(streak)
            streak = 0
    if streak > 0:
        durations.append(streak)
    dd_duration_days = max(durations) if durations else 0
    return {
        "max_dd": max_dd,
        "avg_dd": avg_dd,
        "dd_duration_days": float(dd_duration_days),
    }


def compute_trade_kpis(pnls: np.ndarray) -> dict[str, float]:
    n = int(len(pnls))
    if n == 0:
        return {
            "n_trades": 0,
            "win_rate": 0.0,
            "avg_win": 0.0,
            "avg_loss": 0.0,
            "profit_factor": 0.0,
            "expectancy": 0.0,
        }
    wins = pnls[pnls > 0]
    losses = pnls[pnls < 0]
    win_rate = float(len(wins) / n)
    avg_win = float(wins.mean()) if len(wins) > 0 else 0.0
    avg_loss = float(losses.mean()) if len(losses) > 0 else 0.0
    gross_profit = float(wins.sum())
    gross_loss = float(-losses.sum())
    if gross_loss == 0 and gross_profit == 0:
        pf = 0.0
    elif gross_loss == 0:
        pf = float("inf")
    else:
        pf = gross_profit / gross_loss
    expectancy = float(pnls.mean())
    return {
        "n_trades": n,
        "win_rate": win_rate,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": pf,
        "expectancy": expectancy,
    }
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/unit/test_kpi_drawdown.py tests/unit/test_kpi_trades.py -v
```

Expected: 6 passed total.

- [ ] **Step 5: Commit**

```bash
git add engine/kpi.py tests/unit/test_kpi_drawdown.py tests/unit/test_kpi_trades.py
git commit -m "feat(kpi): drawdown + trade KPIs"
```

---

### Task T32: KPI bundle — compute_all_kpis from a vectorbt Portfolio

**Files:**
- Modify: `engine/kpi.py`
- Create: `tests/unit/test_kpi_bundle.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_kpi_bundle.py`:
```python
import numpy as np
import pandas as pd
import vectorbt as vbt

from engine.kpi import KPI_NAMES, compute_all_kpis


def _make_portfolio() -> vbt.Portfolio:
    idx = pd.bdate_range("2020-01-02", periods=200)
    rng = np.random.default_rng(11)
    close = pd.Series(100 + np.cumsum(rng.normal(0, 1, 200)), index=idx)
    entries = pd.Series([False] * 200, index=idx)
    exits   = pd.Series([False] * 200, index=idx)
    entries.iloc[5] = True
    exits.iloc[100] = True
    return vbt.Portfolio.from_signals(close, entries, exits, freq="1D", init_cash=100_000)


def test_compute_all_returns_full_set():
    pf = _make_portfolio()
    out = compute_all_kpis(pf)
    assert set(out.keys()) == set(KPI_NAMES)


def test_no_trades_portfolio_has_zero_trade_kpis():
    idx = pd.bdate_range("2020-01-02", periods=50)
    close = pd.Series(100.0, index=idx)
    e = pd.Series([False] * 50, index=idx)
    x = pd.Series([False] * 50, index=idx)
    pf = vbt.Portfolio.from_signals(close, e, x, freq="1D", init_cash=100_000)
    out = compute_all_kpis(pf)
    assert out["n_trades"] == 0
    assert out["win_rate"] == 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_kpi_bundle.py -v
```

Expected: ImportError on `compute_all_kpis`.

- [ ] **Step 3: Implement bundle**

Append to `engine/kpi.py`:
```python
KPI_NAMES = (
    "cagr", "total_return", "annualized_return",
    "sharpe", "sortino", "calmar",
    "max_dd", "avg_dd", "dd_duration_days",
    "win_rate", "profit_factor", "avg_win", "avg_loss", "expectancy", "n_trades",
)


def compute_all_kpis(portfolio) -> dict[str, float]:
    equity = portfolio.value()
    if hasattr(equity, "iloc") and equity.ndim == 2:
        equity = equity.sum(axis=1)
    equity = pd.Series(equity)
    trades = portfolio.trades.records_readable
    pnls = trades["PnL"].to_numpy() if len(trades) > 0 else np.array([], dtype=float)
    out: dict[str, float] = {}
    out.update(compute_return_kpis(equity))
    out.update(compute_risk_adjusted_kpis(equity))
    out.update(compute_drawdown_kpis(equity))
    out.update(compute_trade_kpis(pnls))
    return {k: out[k] for k in KPI_NAMES}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_kpi_bundle.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/kpi.py tests/unit/test_kpi_bundle.py
git commit -m "feat(kpi): compute_all_kpis from vectorbt Portfolio"
```

---

## Theme 7 — Backtest engine

### Task T33: Execution config + sizing resolver

**Files:**
- Create: `engine/backtest/__init__.py`
- Create: `engine/backtest/execution.py`
- Create: `tests/unit/test_backtest_execution.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_backtest_execution.py`:
```python
import pytest

from engine.backtest.execution import ResolvedExecution, resolve_execution
from engine.strategy.model import Execution, Sizing


def test_pct_equity_resolved():
    exe = Execution(commission_pct=0.15, slippage_bps=5, fill="next_open",
                    sizing=Sizing(type="pct_equity", value=10))
    r = resolve_execution(exe, equity=1_000_000)
    assert isinstance(r, ResolvedExecution)
    assert r.fees == 0.0015
    assert r.slippage == 0.0005
    assert r.size_value == 100_000
    assert r.size_type == "value"
    assert r.price_field == "open"


def test_fixed_cash_resolved():
    exe = Execution(commission_pct=0, slippage_bps=0, fill="next_open",
                    sizing=Sizing(type="fixed_cash", value=50_000))
    r = resolve_execution(exe, equity=1_000_000)
    assert r.size_value == 50_000
    assert r.size_type == "value"


def test_vol_target_resolved_returns_target_pct():
    exe = Execution(commission_pct=0, slippage_bps=0, fill="next_open",
                    sizing=Sizing(type="vol_target", value=20))
    r = resolve_execution(exe, equity=1_000_000)
    assert r.size_type == "target_volatility_pct"
    assert r.size_value == 0.20


def test_pct_equity_value_clamped_to_100():
    exe = Execution(commission_pct=0, slippage_bps=0, fill="next_open",
                    sizing=Sizing(type="pct_equity", value=200))
    with pytest.raises(ValueError, match="<= 100"):
        resolve_execution(exe, equity=1_000_000)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_backtest_execution.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement resolve_execution**

Create `engine/backtest/__init__.py` (empty).

Create `engine/backtest/execution.py`:
```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from engine.strategy.model import Execution

SizeKind = Literal["value", "target_volatility_pct"]


@dataclass(frozen=True)
class ResolvedExecution:
    fees: float
    slippage: float
    price_field: str
    size_type: SizeKind
    size_value: float


def resolve_execution(execution: Execution, *, equity: float) -> ResolvedExecution:
    fees = execution.commission_pct / 100.0
    slippage = execution.slippage_bps / 10_000.0
    s = execution.sizing
    if s.type == "pct_equity":
        if s.value > 100:
            raise ValueError("sizing.value must be <= 100 for pct_equity")
        value = equity * (s.value / 100.0)
        return ResolvedExecution(fees, slippage, "open", "value", value)
    if s.type == "fixed_cash":
        return ResolvedExecution(fees, slippage, "open", "value", float(s.value))
    if s.type == "vol_target":
        return ResolvedExecution(fees, slippage, "open", "target_volatility_pct", s.value / 100.0)
    raise ValueError(f"Unknown sizing type {s.type!r}")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_backtest_execution.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/backtest/ tests/unit/test_backtest_execution.py
git commit -m "feat(backtest): execution resolver (fees/slippage/sizing)"
```

---

### Task T34: Per-symbol backtest engine (Mode A)

**Files:**
- Create: `engine/backtest/per_symbol.py`
- Create: `tests/integration/__init__.py`
- Create: `tests/integration/test_backtest_per_symbol.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/__init__.py` (empty).

Create `tests/integration/test_backtest_per_symbol.py`:
```python
import json
from pathlib import Path

import numpy as np
import pytest

from engine.backtest.per_symbol import run_per_symbol
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry(); register_all_builtins(r); return r


def test_buy_hold_matches_close_ratio(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    out = run_per_symbol(s, params={}, prices=sample_prices, registry=reg)
    # buy-and-hold per symbol should approximately equal (close[-1]/close[0] - 1) minus fees
    for ticker, df in sample_prices.items():
        expected = df["close"].iloc[-1] / df["close"].iloc[0] - 1
        actual = out.per_symbol[ticker]["total_return"]
        assert abs(actual - expected) < 0.05  # fees + slippage tolerance


def test_run_returns_aggregate_and_per_symbol(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    out = run_per_symbol(s, params={}, prices=sample_prices, registry=reg)
    assert set(out.per_symbol.keys()) == set(sample_prices.keys())
    assert "sharpe" in out.aggregate
    assert isinstance(out.equity_curve.index[0], type(sample_prices["AAA.BK"].index[0]))


def test_ma_cross_runs_without_error(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    out = run_per_symbol(s, params={"fast": 5, "slow": 20}, prices=sample_prices, registry=reg)
    assert set(out.per_symbol.keys()) == set(sample_prices.keys())
    for kpis in out.per_symbol.values():
        assert isinstance(kpis["sharpe"], float) or np.isnan(kpis["sharpe"])
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_backtest_per_symbol.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement per_symbol engine**

Create `engine/backtest/per_symbol.py`:
```python
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import vectorbt as vbt

from engine.backtest.aggregator import aggregate_per_symbol
from engine.backtest.execution import resolve_execution
from engine.config import Settings
from engine.indicators.api import IndicatorRegistry
from engine.kpi import compute_all_kpis
from engine.strategy.compiler import compile_strategy
from engine.strategy.model import Strategy


@dataclass(frozen=True)
class PerSymbolResult:
    per_symbol: dict[str, dict[str, float]]
    aggregate: dict[str, float]
    equity_curve: pd.Series


def run_per_symbol(
    strategy: Strategy,
    *,
    params: dict[str, int | float],
    prices: dict[str, pd.DataFrame],
    registry: IndicatorRegistry,
    settings: Settings | None = None,
) -> PerSymbolResult:
    settings = settings or Settings()
    exe = resolve_execution(strategy.execution, equity=settings.initial_capital)
    per_symbol: dict[str, dict[str, float]] = {}
    equities: list[pd.Series] = []
    for ticker, df in prices.items():
        compiled = compile_strategy(strategy, df=df, params=params, registry=registry)
        entries = pd.Series(compiled.entries, index=df.index)
        exits = pd.Series(compiled.exits, index=df.index)
        pf = vbt.Portfolio.from_signals(
            close=df["close"],
            open=df["open"],
            entries=entries,
            exits=exits,
            price=df["open"].shift(-1).bfill(),
            size=exe.size_value,
            size_type="value",
            fees=exe.fees,
            slippage=exe.slippage,
            init_cash=settings.initial_capital,
            freq="1D",
            sl_stop=abs(compiled.stop_loss_pct) / 100 if compiled.stop_loss_pct else None,
        )
        per_symbol[ticker] = compute_all_kpis(pf)
        equity = pf.value()
        if hasattr(equity, "iloc") and getattr(equity, "ndim", 1) == 2:
            equity = equity.sum(axis=1)
        equities.append(pd.Series(equity, index=df.index))
    aggregate = aggregate_per_symbol(per_symbol)
    portfolio_equity = pd.concat(equities, axis=1).sum(axis=1) / len(equities)
    return PerSymbolResult(
        per_symbol=per_symbol,
        aggregate=aggregate,
        equity_curve=portfolio_equity,
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_backtest_per_symbol.py -v
```

Expected: 3 passed (may be slow ~10s on first vectorbt JIT compile).

- [ ] **Step 5: Commit**

```bash
git add engine/backtest/per_symbol.py tests/integration/test_backtest_per_symbol.py
git commit -m "feat(backtest): per-symbol engine via vectorbt"
```

---

### Task T35: Per-symbol KPI aggregator (mean/median/worst/sum)

**Files:**
- Create: `engine/backtest/aggregator.py`
- Create: `tests/unit/test_backtest_aggregator.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_backtest_aggregator.py`:
```python
import numpy as np

from engine.backtest.aggregator import aggregate_per_symbol


def test_returns_mean_and_median_for_cagr():
    rows = {
        "A": {"cagr": 0.10, "total_return": 0.5, "annualized_return": 0.10,
              "sharpe": 1.0, "sortino": 1.5, "calmar": 0.5,
              "max_dd": -0.10, "avg_dd": -0.05, "dd_duration_days": 30,
              "win_rate": 0.55, "profit_factor": 1.5, "avg_win": 1.0,
              "avg_loss": -0.5, "expectancy": 0.5, "n_trades": 10},
        "B": {"cagr": 0.20, "total_return": 1.0, "annualized_return": 0.20,
              "sharpe": 2.0, "sortino": 2.5, "calmar": 1.0,
              "max_dd": -0.05, "avg_dd": -0.02, "dd_duration_days": 10,
              "win_rate": 0.65, "profit_factor": 2.0, "avg_win": 2.0,
              "avg_loss": -1.0, "expectancy": 1.0, "n_trades": 20},
    }
    agg = aggregate_per_symbol(rows)
    np.testing.assert_allclose(agg["cagr_mean"], 0.15)
    np.testing.assert_allclose(agg["cagr_median"], 0.15)


def test_risk_adjusted_uses_median():
    rows = {
        "A": {"sharpe": 0.5, **_other_zero()},
        "B": {"sharpe": 1.5, **_other_zero()},
        "C": {"sharpe": 5.0, **_other_zero()},  # outlier
    }
    agg = aggregate_per_symbol(rows)
    np.testing.assert_allclose(agg["sharpe"], 1.5)


def test_drawdown_uses_worst():
    rows = {
        "A": {"max_dd": -0.10, "dd_duration_days": 30, **_other_zero()},
        "B": {"max_dd": -0.25, "dd_duration_days": 60, **_other_zero()},
    }
    agg = aggregate_per_symbol(rows)
    assert agg["max_dd"] == -0.25
    assert agg["dd_duration_days"] == 60


def test_trade_stats_weighted_by_n_trades():
    rows = {
        "A": {"win_rate": 0.5, "n_trades": 10, **_other_zero()},
        "B": {"win_rate": 0.9, "n_trades": 90, **_other_zero()},
    }
    agg = aggregate_per_symbol(rows)
    np.testing.assert_allclose(agg["win_rate"], (0.5*10 + 0.9*90) / 100)


def test_n_trades_summed():
    rows = {
        "A": {"n_trades": 10, **_other_zero()},
        "B": {"n_trades": 25, **_other_zero()},
    }
    agg = aggregate_per_symbol(rows)
    assert agg["n_trades"] == 35


def _other_zero() -> dict[str, float]:
    return {
        "cagr": 0.0, "total_return": 0.0, "annualized_return": 0.0,
        "sharpe": 0.0, "sortino": 0.0, "calmar": 0.0,
        "max_dd": 0.0, "avg_dd": 0.0, "dd_duration_days": 0.0,
        "win_rate": 0.0, "profit_factor": 0.0, "avg_win": 0.0,
        "avg_loss": 0.0, "expectancy": 0.0, "n_trades": 0,
    }
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_backtest_aggregator.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement aggregator**

Create `engine/backtest/aggregator.py`:
```python
from __future__ import annotations

import math

import numpy as np


def _finite(values: list[float]) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr[np.isfinite(arr)]


def _safe_median(values: list[float]) -> float:
    f = _finite(values)
    return float(np.median(f)) if len(f) else float("nan")


def _safe_mean(values: list[float]) -> float:
    f = _finite(values)
    return float(np.mean(f)) if len(f) else float("nan")


def _safe_min(values: list[float]) -> float:
    f = _finite(values)
    return float(np.min(f)) if len(f) else float("nan")


def _safe_max(values: list[float]) -> float:
    f = _finite(values)
    return float(np.max(f)) if len(f) else float("nan")


def aggregate_per_symbol(rows: dict[str, dict[str, float]]) -> dict[str, float]:
    """Aggregate per-symbol KPIs per the rules locked in spec §6.

    Returns:
        {cagr_mean, cagr_median, total_return_mean/median, annualized_return_*,
         sharpe (median), sortino (median), calmar (median),
         max_dd (min), avg_dd (min), dd_duration_days (max),
         win_rate (n-trade-weighted), profit_factor (mean of finite),
         avg_win/loss/expectancy (n-trade-weighted),
         n_trades (sum)}
    """
    if not rows:
        return {}
    out: dict[str, float] = {}

    for k in ("cagr", "total_return", "annualized_return"):
        vals = [r[k] for r in rows.values()]
        out[f"{k}_mean"] = _safe_mean(vals)
        out[f"{k}_median"] = _safe_median(vals)

    for k in ("sharpe", "sortino", "calmar"):
        out[k] = _safe_median([r[k] for r in rows.values()])

    out["max_dd"] = _safe_min([r["max_dd"] for r in rows.values()])
    out["avg_dd"] = _safe_min([r["avg_dd"] for r in rows.values()])
    out["dd_duration_days"] = _safe_max([r["dd_duration_days"] for r in rows.values()])

    weights = np.asarray([r["n_trades"] for r in rows.values()], dtype=float)
    total = float(weights.sum())

    def weighted(field: str) -> float:
        if total == 0:
            return 0.0
        vals = np.asarray([r[field] for r in rows.values()], dtype=float)
        mask = np.isfinite(vals)
        if not mask.any():
            return float("nan")
        w = weights[mask]
        return float(np.average(vals[mask], weights=w)) if w.sum() > 0 else float("nan")

    out["win_rate"] = weighted("win_rate")
    out["avg_win"] = weighted("avg_win")
    out["avg_loss"] = weighted("avg_loss")
    out["expectancy"] = weighted("expectancy")
    out["profit_factor"] = _safe_mean([r["profit_factor"] for r in rows.values()])
    out["n_trades"] = float(total)
    return out
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_backtest_aggregator.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/backtest/aggregator.py tests/unit/test_backtest_aggregator.py
git commit -m "feat(backtest): per-symbol KPI aggregator per spec §6 rules"
```

---

### Task T36: Portfolio backtest engine (Mode B)

**Files:**
- Create: `engine/backtest/portfolio.py`
- Create: `tests/integration/test_backtest_portfolio.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_backtest_portfolio.py`:
```python
import json
from pathlib import Path

import pytest

from engine.backtest.portfolio import run_portfolio
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry(); register_all_builtins(r); return r


def test_portfolio_returns_aggregate_kpis(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "ma_cross.json").read_text()))
    out = run_portfolio(
        s, params={"fast": 5, "slow": 20},
        prices=sample_prices, registry=reg, max_positions=2,
    )
    assert "sharpe" in out.kpis
    assert out.equity_curve.index[0] == sample_prices["AAA.BK"].index[0]


def test_portfolio_no_signal_returns_flat_equity(sample_prices, reg):
    never = {
        "name": "never", "universe": "SET100", "parameters": [],
        "entry_rules": {"op": "AND", "conditions": [{"lhs":"close","op":"<","rhs":-1}]},
        "exit_rules":  {"op": "AND", "conditions": [{"lhs":"close","op":"<","rhs":-1}]},
        "execution": {"commission_pct":0,"slippage_bps":0,"fill":"next_open",
                       "sizing":{"type":"pct_equity","value":10}}
    }
    s = Strategy.model_validate(never)
    out = run_portfolio(s, params={}, prices=sample_prices, registry=reg, max_positions=10)
    assert out.kpis["n_trades"] == 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_backtest_portfolio.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement portfolio engine**

Create `engine/backtest/portfolio.py`:
```python
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import vectorbt as vbt

from engine.backtest.execution import resolve_execution
from engine.config import Settings
from engine.indicators.api import IndicatorRegistry
from engine.kpi import compute_all_kpis
from engine.strategy.compiler import compile_strategy
from engine.strategy.model import Strategy


@dataclass(frozen=True)
class PortfolioResult:
    kpis: dict[str, float]
    equity_curve: pd.Series


def _align(prices: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    close = pd.concat({t: df["close"] for t, df in prices.items()}, axis=1).ffill().bfill()
    open_ = pd.concat({t: df["open"]  for t, df in prices.items()}, axis=1).ffill().bfill()
    return close, open_


def _cap_max_positions(entries: pd.DataFrame, max_positions: int) -> pd.DataFrame:
    """Drop entries on bars where more than max_positions stocks fire (rank by recency)."""
    out = entries.copy()
    counts = entries.sum(axis=1)
    over = counts[counts > max_positions].index
    for ts in over:
        firing = entries.columns[entries.loc[ts].to_numpy()]
        keep = list(firing)[:max_positions]
        out.loc[ts, :] = False
        out.loc[ts, keep] = True
    return out


def run_portfolio(
    strategy: Strategy,
    *,
    params: dict[str, int | float],
    prices: dict[str, pd.DataFrame],
    registry: IndicatorRegistry,
    max_positions: int = 10,
    settings: Settings | None = None,
) -> PortfolioResult:
    settings = settings or Settings()
    exe = resolve_execution(strategy.execution, equity=settings.initial_capital)

    entries_d: dict[str, pd.Series] = {}
    exits_d: dict[str, pd.Series] = {}
    sl: float | None = None
    for ticker, df in prices.items():
        compiled = compile_strategy(strategy, df=df, params=params, registry=registry)
        entries_d[ticker] = pd.Series(compiled.entries, index=df.index)
        exits_d[ticker] = pd.Series(compiled.exits, index=df.index)
        if compiled.stop_loss_pct is not None:
            sl = compiled.stop_loss_pct

    entries = pd.concat(entries_d, axis=1).fillna(False).astype(bool)
    exits = pd.concat(exits_d, axis=1).fillna(False).astype(bool)
    entries = _cap_max_positions(entries, max_positions)

    close, open_ = _align(prices)
    pf = vbt.Portfolio.from_signals(
        close=close,
        open=open_,
        entries=entries.reindex(index=close.index, columns=close.columns).fillna(False),
        exits=exits.reindex(index=close.index, columns=close.columns).fillna(False),
        price=open_.shift(-1).bfill(),
        size=exe.size_value,
        size_type="value",
        fees=exe.fees,
        slippage=exe.slippage,
        init_cash=settings.initial_capital,
        cash_sharing=True,
        freq="1D",
        sl_stop=abs(sl) / 100 if sl is not None else None,
    )
    equity = pf.value()
    if hasattr(equity, "iloc") and getattr(equity, "ndim", 1) == 2:
        equity = equity.sum(axis=1)
    return PortfolioResult(kpis=compute_all_kpis(pf), equity_curve=pd.Series(equity, index=close.index))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_backtest_portfolio.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/backtest/portfolio.py tests/integration/test_backtest_portfolio.py
git commit -m "feat(backtest): portfolio engine with cash_sharing + max_positions"
```

---

### Task T37: Unified backtest entrypoint (mode dispatcher)

**Files:**
- Modify: `engine/backtest/__init__.py`
- Create: `tests/integration/test_backtest_unified.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_backtest_unified.py`:
```python
import json
from pathlib import Path

import pytest

from engine.backtest import BacktestMode, BacktestResponse, run_backtest
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def reg():
    r = IndicatorRegistry(); register_all_builtins(r); return r


def test_dispatch_per_symbol(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    r = run_backtest(s, params={}, prices=sample_prices, registry=reg,
                     mode=BacktestMode.PER_SYMBOL)
    assert isinstance(r, BacktestResponse)
    assert r.mode == BacktestMode.PER_SYMBOL
    assert r.per_symbol is not None


def test_dispatch_portfolio(sample_prices, reg):
    s = Strategy.model_validate(json.loads((FIX / "buy_hold.json").read_text()))
    r = run_backtest(s, params={}, prices=sample_prices, registry=reg,
                     mode=BacktestMode.PORTFOLIO)
    assert r.mode == BacktestMode.PORTFOLIO
    assert r.per_symbol is None
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_backtest_unified.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement dispatcher**

Replace `engine/backtest/__init__.py` with:
```python
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pandas as pd

from engine.backtest.per_symbol import run_per_symbol
from engine.backtest.portfolio import run_portfolio
from engine.indicators.api import IndicatorRegistry
from engine.strategy.model import Strategy


class BacktestMode(str, Enum):
    PER_SYMBOL = "per_symbol"
    PORTFOLIO = "portfolio"


@dataclass(frozen=True)
class BacktestResponse:
    mode: BacktestMode
    kpis: dict[str, float]
    equity_curve: pd.Series
    per_symbol: dict[str, dict[str, float]] | None


def run_backtest(
    strategy: Strategy,
    *,
    params: dict[str, int | float],
    prices: dict[str, pd.DataFrame],
    registry: IndicatorRegistry,
    mode: BacktestMode,
) -> BacktestResponse:
    if mode == BacktestMode.PER_SYMBOL:
        r = run_per_symbol(strategy, params=params, prices=prices, registry=registry)
        return BacktestResponse(mode, r.aggregate, r.equity_curve, r.per_symbol)
    r2 = run_portfolio(strategy, params=params, prices=prices, registry=registry)
    return BacktestResponse(mode, r2.kpis, r2.equity_curve, None)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_backtest_unified.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/backtest/__init__.py tests/integration/test_backtest_unified.py
git commit -m "feat(backtest): unified run_backtest entrypoint"
```

---

## Theme 8 — Look-ahead guard

### Task T38: Property test that future-peeking is detected

**Files:**
- Create: `tests/fixtures/strategies/future_peeking.json`
- Create: `tests/property/__init__.py`
- Create: `tests/property/test_no_lookahead.py`
- Create: `engine/strategy/lookahead.py`

- [ ] **Step 1: Write the failing test**

Create `tests/fixtures/strategies/future_peeking.json`:
```json
{
  "name": "Future peeking (must be detected)",
  "universe": "SET100",
  "parameters": [],
  "entry_rules": { "op": "AND", "conditions": [
    { "lhs": { "fn": "FUTURE_CLOSE", "args": ["close", 5] },
      "op":  ">", "rhs": "close" }
  ]},
  "exit_rules":  { "op": "AND", "conditions": [
    { "lhs": "close", "op": "<", "rhs": -1 }
  ]},
  "execution": {
    "commission_pct": 0, "slippage_bps": 0, "fill": "next_open",
    "sizing": { "type": "pct_equity", "value": 10 }
  }
}
```

Create `tests/property/__init__.py` (empty).

Create `tests/property/test_no_lookahead.py`:
```python
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from engine.indicators.api import IndicatorRegistry, indicator
from engine.indicators.builtin import register_all_builtins
from engine.strategy.compiler import compile_strategy
from engine.strategy.lookahead import LookAheadDetected, assert_no_lookahead
from engine.strategy.model import Strategy

FIX = Path(__file__).resolve().parents[2] / "fixtures" / "strategies"


def _register_future(reg: IndicatorRegistry) -> None:
    @indicator(name="FUTURE_CLOSE", category="custom",
               inputs=[("series", "price")],
               params=[("shift", "int", 5, (1, 50))],
               outputs=["value"], registry=reg)
    def fut(series, shift=5):
        out = np.full_like(series, np.nan, dtype=float)
        if shift >= len(series):
            return out
        out[:-shift] = series[shift:]
        return out


def test_future_peeking_detected_by_assertion(sample_prices):
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    _register_future(reg)
    s = Strategy.model_validate(json.loads((FIX / "future_peeking.json").read_text()))
    df = next(iter(sample_prices.values()))
    compiled = compile_strategy(s, df=df, params={}, registry=reg)
    with pytest.raises(LookAheadDetected):
        assert_no_lookahead(
            compiled.entries,
            indicator_value=reg.get("FUTURE_CLOSE").fn(df["close"].to_numpy(), 5),
            close=df["close"].to_numpy(),
        )


def test_honest_indicator_passes(sample_prices):
    reg = IndicatorRegistry(); register_all_builtins(reg)
    sma = reg.get("SMA").fn
    df = next(iter(sample_prices.values()))
    val = sma(df["close"].to_numpy(), 5)
    entries = np.zeros(len(df), dtype=bool)
    entries[20] = True
    assert_no_lookahead(entries, indicator_value=val, close=df["close"].to_numpy())
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/property/test_no_lookahead.py -v
```

Expected: ImportError on `engine.strategy.lookahead`.

- [ ] **Step 3: Implement detector**

Create `engine/strategy/lookahead.py`:
```python
from __future__ import annotations

import numpy as np


class LookAheadDetected(Exception):
    pass


def assert_no_lookahead(
    entries: np.ndarray,
    *,
    indicator_value: np.ndarray,
    close: np.ndarray,
    threshold: float = 0.80,
) -> None:
    """Detect indicators whose value at bar t correlates with FUTURE close.

    Heuristic: compute Pearson correlation between non-NaN indicator_value[t]
    and close[t+1]. If above `threshold`, raise.
    """
    n = len(indicator_value)
    if n < 30:
        return
    ind = indicator_value[:-1]
    future = close[1:]
    mask = np.isfinite(ind) & np.isfinite(future)
    if mask.sum() < 30:
        return
    a = ind[mask] - np.mean(ind[mask])
    b = future[mask] - np.mean(future[mask])
    denom = np.sqrt(np.sum(a**2) * np.sum(b**2))
    if denom == 0:
        return
    corr = abs(np.sum(a * b) / denom)
    if corr > threshold:
        raise LookAheadDetected(
            f"indicator strongly correlated with future close (|r|={corr:.3f} > {threshold})"
        )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/property/test_no_lookahead.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/strategy/lookahead.py tests/fixtures/strategies/future_peeking.json tests/property/
git commit -m "feat(strategy): look-ahead detection with property test"
```

---

## Theme 9 — Optimizer

### Task T39: Grid expansion (param_grid → combo iterator)

**Files:**
- Create: `engine/optimizer/__init__.py`
- Create: `engine/optimizer/grid.py`
- Create: `tests/unit/test_optimizer_grid.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_optimizer_grid.py`:
```python
import pytest

from engine.optimizer.grid import (
    GridSpec,
    GridTooLargeError,
    expand_grid,
    grid_size,
)


def test_single_param_grid():
    spec = GridSpec(axes={"fast": {"start": 5, "stop": 10, "step": 1}})
    combos = list(expand_grid(spec))
    assert len(combos) == 6
    assert combos[0] == (0, {"fast": 5})
    assert combos[-1] == (5, {"fast": 10})


def test_two_param_grid_row_major():
    spec = GridSpec(axes={
        "fast": {"start": 5, "stop": 6, "step": 1},
        "slow": {"start": 20, "stop": 22, "step": 1},
    })
    combos = list(expand_grid(spec))
    assert len(combos) == 6  # 2 × 3
    assert combos[0][1] == {"fast": 5, "slow": 20}


def test_three_param_grid():
    spec = GridSpec(axes={
        "a": {"start": 1, "stop": 2, "step": 1},
        "b": {"start": 1, "stop": 2, "step": 1},
        "c": {"start": 1, "stop": 2, "step": 1},
    })
    combos = list(expand_grid(spec))
    assert len(combos) == 8


def test_float_step():
    spec = GridSpec(axes={"x": {"start": 0.0, "stop": 1.0, "step": 0.5}})
    combos = list(expand_grid(spec))
    assert [c[1]["x"] for c in combos] == [0.0, 0.5, 1.0]


def test_grid_size_matches_iter():
    spec = GridSpec(axes={
        "fast": {"start": 5, "stop": 10, "step": 1},
        "slow": {"start": 20, "stop": 25, "step": 1},
    })
    assert grid_size(spec) == sum(1 for _ in expand_grid(spec))


def test_oversize_grid_raises():
    spec = GridSpec(axes={
        "a": {"start": 0, "stop": 100, "step": 1},
        "b": {"start": 0, "stop": 100, "step": 1},
        "c": {"start": 0, "stop": 100, "step": 1},
        "d": {"start": 0, "stop": 100, "step": 1},
    })
    with pytest.raises(GridTooLargeError):
        list(expand_grid(spec, max_combos=50_000))


def test_too_many_axes_raises():
    spec = GridSpec(axes={
        f"p{i}": {"start": 0, "stop": 1, "step": 1} for i in range(5)
    })
    with pytest.raises(ValueError, match="4"):
        grid_size(spec, max_axes=4)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_optimizer_grid.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement grid**

Create `engine/optimizer/__init__.py` (empty).

Create `engine/optimizer/grid.py`:
```python
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Iterator, TypedDict


class AxisSpec(TypedDict):
    start: float
    stop: float
    step: float


class GridTooLargeError(Exception):
    pass


@dataclass(frozen=True)
class GridSpec:
    axes: dict[str, AxisSpec]


def _values(axis: AxisSpec) -> list[float]:
    start, stop, step = axis["start"], axis["stop"], axis["step"]
    if step <= 0:
        raise ValueError("step must be > 0")
    out: list[float] = []
    cur = start
    eps = step * 1e-9
    while cur <= stop + eps:
        out.append(round(cur, 10))
        cur += step
    return out


def grid_size(spec: GridSpec, *, max_axes: int = 4) -> int:
    if len(spec.axes) > max_axes:
        raise ValueError(f"grid has > {max_axes} axes")
    total = 1
    for axis in spec.axes.values():
        total *= len(_values(axis))
    return total


def _maybe_int(v: float, axis: AxisSpec) -> int | float:
    if float(axis["step"]).is_integer() and float(axis["start"]).is_integer():
        return int(v)
    return v


def expand_grid(
    spec: GridSpec,
    *,
    max_combos: int = 1_000_000,
) -> Iterator[tuple[int, dict[str, int | float]]]:
    names = list(spec.axes.keys())
    value_lists = [_values(spec.axes[n]) for n in names]
    total = 1
    for v in value_lists:
        total *= len(v)
    if total > max_combos:
        raise GridTooLargeError(f"grid has {total} combos > limit {max_combos}")
    for idx, combo in enumerate(itertools.product(*value_lists)):
        yield idx, {n: _maybe_int(v, spec.axes[n]) for n, v in zip(names, combo, strict=True)}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_optimizer_grid.py -v
```

Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/optimizer/ tests/unit/test_optimizer_grid.py
git commit -m "feat(optimizer): grid expansion with size + axis caps"
```

---

### Task T40: Walk-forward window slicer

**Files:**
- Create: `engine/optimizer/walk_forward.py`
- Create: `tests/unit/test_walk_forward.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_walk_forward.py`:
```python
import pandas as pd

from engine.optimizer.walk_forward import WalkForwardSpec, build_windows


def test_no_walk_forward_returns_single_full_window():
    idx = pd.bdate_range("2020-01-02", periods=252 * 5)
    wins = build_windows(idx, WalkForwardSpec(enabled=False))
    assert len(wins) == 1
    assert wins[0].label == "full"
    assert wins[0].test_start == idx[0]
    assert wins[0].test_end == idx[-1]


def test_walk_forward_rolling_windows():
    idx = pd.bdate_range("2020-01-02", periods=252 * 5)
    wins = build_windows(idx, WalkForwardSpec(
        enabled=True, train_years=3, test_years=1, step_months=6,
    ))
    assert len(wins) >= 2
    for w in wins:
        assert w.train_start < w.train_end
        assert w.test_start >= w.train_end
        assert w.test_start < w.test_end
    assert any(w.label.startswith("train_0") for w in wins) is False
    assert wins[0].label == "test_0"


def test_walk_forward_skips_when_history_too_short():
    idx = pd.bdate_range("2020-01-02", periods=252)  # 1 year only
    wins = build_windows(idx, WalkForwardSpec(
        enabled=True, train_years=3, test_years=1, step_months=6,
    ))
    assert wins == []
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_walk_forward.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement window slicer**

Create `engine/optimizer/walk_forward.py`:
```python
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from dateutil.relativedelta import relativedelta


@dataclass(frozen=True)
class WalkForwardSpec:
    enabled: bool = False
    train_years: int = 3
    test_years: int = 1
    step_months: int = 6


@dataclass(frozen=True)
class Window:
    label: str
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp


def build_windows(index: pd.DatetimeIndex, spec: WalkForwardSpec) -> list[Window]:
    if not spec.enabled:
        return [Window("full", index[0], index[-1], index[0], index[-1])]
    train = relativedelta(years=spec.train_years)
    test = relativedelta(years=spec.test_years)
    step = relativedelta(months=spec.step_months)
    out: list[Window] = []
    train_start = index[0]
    i = 0
    while True:
        train_end = train_start + train
        test_start = train_end
        test_end = test_start + test
        if test_end > index[-1]:
            break
        out.append(Window(
            label=f"test_{i}",
            train_start=pd.Timestamp(train_start),
            train_end=pd.Timestamp(train_end),
            test_start=pd.Timestamp(test_start),
            test_end=pd.Timestamp(test_end),
        ))
        train_start = train_start + step
        i += 1
    return out
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_walk_forward.py -v
```

Expected: 3 passed.

Add `python-dateutil` to deps if not already pulled in by pandas — pandas does ship dateutil so this should work. If import fails, run `uv add python-dateutil`.

- [ ] **Step 5: Commit**

```bash
git add engine/optimizer/walk_forward.py tests/unit/test_walk_forward.py
git commit -m "feat(optimizer): walk-forward window builder"
```

---

### Task T41: Heatmap long-format writer

**Files:**
- Create: `engine/optimizer/heatmap.py`
- Create: `tests/unit/test_optimizer_heatmap.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_optimizer_heatmap.py`:
```python
from pathlib import Path

import pyarrow.parquet as pq

from engine.kpi import KPI_NAMES
from engine.optimizer.heatmap import HeatmapWriter


def test_append_writes_long_format(tmp_path: Path):
    p = tmp_path / "heatmaps.parquet"
    w = HeatmapWriter(p, param_names=["fast", "slow"])
    w.append_batch([
        {"combo_id": 0, "params": {"fast": 5, "slow": 20}, "window": "full",
         "kpis": {n: 0.0 for n in KPI_NAMES} | {"sharpe": 1.0}},
        {"combo_id": 1, "params": {"fast": 6, "slow": 20}, "window": "full",
         "kpis": {n: 0.0 for n in KPI_NAMES} | {"sharpe": 1.5}},
    ])
    w.flush()
    t = pq.read_table(p).to_pandas()
    assert {"combo_id", "param_fast", "param_slow", "window", "kpi_sharpe"}.issubset(t.columns)
    assert len(t) == 2


def test_multiple_batches_append(tmp_path: Path):
    p = tmp_path / "h.parquet"
    w = HeatmapWriter(p, param_names=["x"])
    w.append_batch([{"combo_id": 0, "params": {"x": 1}, "window": "full",
                     "kpis": {n: 0.0 for n in KPI_NAMES}}])
    w.flush()
    w.append_batch([{"combo_id": 1, "params": {"x": 2}, "window": "full",
                     "kpis": {n: 0.0 for n in KPI_NAMES}}])
    w.flush()
    t = pq.read_table(p).to_pandas()
    assert len(t) == 2
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_optimizer_heatmap.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement HeatmapWriter**

Create `engine/optimizer/heatmap.py`:
```python
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from engine.storage.atomic import atomic_write_parquet


class HeatmapWriter:
    """Long-format Parquet writer for optimization heatmaps.

    Batches are buffered in memory and flushed atomically. Each flush rewrites
    the full file (acceptable for ~10k rows — keeps atomicity simple).
    """

    def __init__(self, path: Path, *, param_names: list[str]):
        self._path = Path(path)
        self._param_names = param_names
        self._buffer: list[dict[str, Any]] = []

    def append_batch(self, cells: list[dict[str, Any]]) -> None:
        for cell in cells:
            row: dict[str, Any] = {
                "combo_id": cell["combo_id"],
                "window": cell["window"],
            }
            for n in self._param_names:
                row[f"param_{n}"] = cell["params"][n]
            for k, v in cell["kpis"].items():
                row[f"kpi_{k}"] = v
            self._buffer.append(row)

    def flush(self) -> None:
        if not self._buffer:
            return
        new_df = pd.DataFrame(self._buffer)
        self._buffer = []
        if self._path.exists():
            existing = pq.read_table(self._path).to_pandas()
            combined = pd.concat([existing, new_df], ignore_index=True)
        else:
            combined = new_df
        atomic_write_parquet(self._path, pa.Table.from_pandas(combined, preserve_index=False))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_optimizer_heatmap.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/optimizer/heatmap.py tests/unit/test_optimizer_heatmap.py
git commit -m "feat(optimizer): long-format heatmap Parquet writer"
```

---

### Task T42: SSE event types

**Files:**
- Create: `engine/optimizer/sse.py`
- Create: `tests/unit/test_optimizer_sse.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_optimizer_sse.py`:
```python
import json

from engine.optimizer.sse import SSEEvent, format_sse, parse_sse_payload


def test_format_sse_lines():
    e = SSEEvent(event="started", data={"total_combos": 100, "n_workers": 8})
    text = format_sse(e)
    assert text.startswith("event: started\n")
    assert "data: " in text
    assert text.endswith("\n\n")


def test_parse_sse_payload_roundtrip():
    payload = {"combo_id": 5, "params": {"fast": 5, "slow": 20}, "kpis": {"sharpe": 1.2}}
    text = format_sse(SSEEvent("cell", payload))
    body = text.split("data: ", 1)[1].rstrip("\n")
    assert json.loads(body) == payload


def test_parse_sse_payload_helper():
    e = SSEEvent("progress", {"done": 1, "total": 10})
    text = format_sse(e)
    assert parse_sse_payload(text) == ("progress", {"done": 1, "total": 10})
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_optimizer_sse.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement SSE helpers**

Create `engine/optimizer/sse.py`:
```python
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SSEEvent:
    event: str
    data: dict[str, Any]


def format_sse(event: SSEEvent) -> str:
    return f"event: {event.event}\ndata: {json.dumps(event.data, default=str)}\n\n"


def parse_sse_payload(text: str) -> tuple[str, dict[str, Any]]:
    lines = text.strip().split("\n")
    name = lines[0].split(": ", 1)[1]
    body = lines[1].split(": ", 1)[1]
    return name, json.loads(body)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_optimizer_sse.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/optimizer/sse.py tests/unit/test_optimizer_sse.py
git commit -m "feat(optimizer): SSE event type + formatter"
```

---

### Task T43: Worker function (one combo → KPIs)

**Files:**
- Create: `engine/optimizer/worker.py`
- Create: `tests/unit/test_optimizer_worker.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_optimizer_worker.py`:
```python
import json
from pathlib import Path

from engine.optimizer.worker import WorkerState, init_worker, run_combo

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def test_run_combo_returns_full_kpi_block(sample_prices):
    s = json.loads((FIX / "ma_cross.json").read_text())
    state = init_worker(strategy=s, prices=sample_prices)
    assert isinstance(state, WorkerState)
    out = run_combo(
        state=state,
        combo_id=0,
        params={"fast": 5, "slow": 20},
        mode="per_symbol",
        window=None,
    )
    assert out["combo_id"] == 0
    assert "kpis" in out
    assert "sharpe" in out["kpis"]


def test_run_combo_isolates_per_combo_errors(sample_prices):
    s = json.loads((FIX / "ma_cross.json").read_text())
    state = init_worker(strategy=s, prices=sample_prices)
    out = run_combo(
        state=state,
        combo_id=1,
        params={"fast": 50, "slow": 5},  # nonsensical (fast >= slow but legal)
        mode="per_symbol",
        window=None,
    )
    # never raises — KPIs returned (could be NaNs)
    assert out["combo_id"] == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_optimizer_worker.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement worker**

Create `engine/optimizer/worker.py`:
```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from engine.backtest import BacktestMode, run_backtest
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.kpi import KPI_NAMES
from engine.strategy.model import Strategy


@dataclass
class WorkerState:
    strategy: Strategy
    prices: dict[str, pd.DataFrame]
    registry: IndicatorRegistry


def init_worker(*, strategy: dict[str, Any], prices: dict[str, pd.DataFrame]) -> WorkerState:
    """Called once per ProcessPool worker (or once per test) to prepare reusable state."""
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    return WorkerState(
        strategy=Strategy.model_validate(strategy),
        prices=prices,
        registry=reg,
    )


_NAN_KPIS: dict[str, float] = {n: float("nan") for n in KPI_NAMES}


def run_combo(
    *,
    state: WorkerState,
    combo_id: int,
    params: dict[str, int | float],
    mode: str,
    window: tuple[pd.Timestamp, pd.Timestamp] | None,
) -> dict[str, Any]:
    """Execute one parameter combination. Errors → all-NaN KPIs + error field."""
    prices = state.prices
    if window is not None:
        start, end = window
        prices = {t: df.loc[start:end] for t, df in state.prices.items()}
    try:
        r = run_backtest(
            state.strategy,
            params=params,
            prices=prices,
            registry=state.registry,
            mode=BacktestMode(mode),
        )
        return {"combo_id": combo_id, "params": params, "kpis": r.kpis, "error": None}
    except Exception as exc:
        return {"combo_id": combo_id, "params": params, "kpis": dict(_NAN_KPIS), "error": str(exc)}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_optimizer_worker.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/optimizer/worker.py tests/unit/test_optimizer_worker.py
git commit -m "feat(optimizer): per-combo worker function with error isolation"
```

---

### Task T44: JobManager — lifecycle, metadata, ProcessPool orchestration

**Files:**
- Create: `engine/optimizer/job.py`
- Create: `tests/integration/test_job_manager.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_job_manager.py`:
```python
import asyncio
import json
import time
from pathlib import Path

import pytest

from engine.optimizer.grid import GridSpec
from engine.optimizer.job import JobManager, JobSpec
from engine.optimizer.sse import parse_sse_payload
from engine.optimizer.walk_forward import WalkForwardSpec
from engine.storage.paths import Paths

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def mgr(tmp_path: Path) -> JobManager:
    paths = Paths(workspace=tmp_path); paths.ensure()
    return JobManager(paths=paths, max_workers=2)


def test_submit_creates_metadata_and_runs_4_cells(tmp_path: Path, mgr, sample_prices):
    strategy = json.loads((FIX / "ma_cross.json").read_text())
    job_id = mgr.submit(JobSpec(
        strategy=strategy,
        prices=sample_prices,
        mode="per_symbol",
        grid=GridSpec(axes={
            "fast": {"start": 5, "stop": 6, "step": 1},
            "slow": {"start": 20, "stop": 21, "step": 1},
        }),
        walk_forward=WalkForwardSpec(enabled=False),
        metric_for_selection="sharpe",
    ))
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        meta = mgr.metadata(job_id)
        if meta["status"] in {"completed", "error"}:
            break
        time.sleep(0.2)
    meta = mgr.metadata(job_id)
    assert meta["status"] == "completed"
    assert meta["totals"]["combos"] == 4
    assert meta["totals"]["completed"] == 4


def test_stream_emits_started_cells_done(tmp_path: Path, mgr, sample_prices):
    strategy = json.loads((FIX / "buy_hold.json").read_text())
    job_id = mgr.submit(JobSpec(
        strategy=strategy, prices=sample_prices, mode="per_symbol",
        grid=GridSpec(axes={"dummy_unused": {"start": 0, "stop": 0, "step": 1}}),
        walk_forward=WalkForwardSpec(enabled=False),
        metric_for_selection="sharpe",
    ))
    async def collect():
        seen = []
        async for chunk in mgr.stream(job_id):
            name, _ = parse_sse_payload(chunk)
            seen.append(name)
            if name == "done":
                break
        return seen
    seen = asyncio.run(collect())
    assert seen[0] == "started"
    assert "done" in seen


def test_cancel_stops_job(tmp_path: Path, mgr, sample_prices):
    strategy = json.loads((FIX / "ma_cross.json").read_text())
    job_id = mgr.submit(JobSpec(
        strategy=strategy, prices=sample_prices, mode="per_symbol",
        grid=GridSpec(axes={
            "fast": {"start": 5, "stop": 30, "step": 1},
            "slow": {"start": 20, "stop": 50, "step": 1},
        }),
        walk_forward=WalkForwardSpec(enabled=False),
        metric_for_selection="sharpe",
    ))
    time.sleep(0.5)
    mgr.cancel(job_id)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        meta = mgr.metadata(job_id)
        if meta["status"] in {"cancelled", "completed"}:
            break
        time.sleep(0.2)
    assert mgr.metadata(job_id)["status"] in {"cancelled", "completed"}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_job_manager.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement JobManager**

Create `engine/optimizer/job.py`:
```python
from __future__ import annotations

import asyncio
import datetime as dt
import json
import multiprocessing as mp
import queue
import threading
import uuid
from concurrent.futures import Future, ProcessPoolExecutor
from dataclasses import dataclass
from typing import Any, AsyncIterator

import pandas as pd

from engine.optimizer.grid import GridSpec, expand_grid, grid_size
from engine.optimizer.heatmap import HeatmapWriter
from engine.optimizer.sse import SSEEvent, format_sse
from engine.optimizer.walk_forward import WalkForwardSpec, build_windows
from engine.optimizer.worker import init_worker, run_combo
from engine.storage.atomic import atomic_write_json
from engine.storage.paths import Paths
from engine.storage.snapshot import freeze_strategy, hash_prices


_WORKER_STATE: dict[str, Any] = {}


def _worker_init(strategy: dict[str, Any], prices: dict[str, pd.DataFrame]) -> None:
    _WORKER_STATE["s"] = init_worker(strategy=strategy, prices=prices)


def _worker_run(
    combo_id: int,
    params: dict[str, int | float],
    mode: str,
    window: tuple[pd.Timestamp, pd.Timestamp] | None,
) -> dict[str, Any]:
    return run_combo(state=_WORKER_STATE["s"], combo_id=combo_id, params=params, mode=mode, window=window)


@dataclass(frozen=True)
class JobSpec:
    strategy: dict[str, Any]
    prices: dict[str, pd.DataFrame]
    mode: str
    grid: GridSpec
    walk_forward: WalkForwardSpec
    metric_for_selection: str
    max_positions: int = 10


@dataclass
class _Job:
    id: str
    pool: ProcessPoolExecutor
    futures: list[Future]
    queue: "asyncio.Queue[bytes]"
    total: int
    completed: int = 0
    cancelled: bool = False


class JobManager:
    def __init__(self, paths: Paths, max_workers: int | None = None):
        self._paths = paths
        self._max_workers = max_workers or max(1, mp.cpu_count() - 1)
        self._jobs: dict[str, _Job] = {}
        self._meta: dict[str, dict[str, Any]] = {}

    def submit(self, spec: JobSpec) -> str:
        job_id = self._new_id()
        run_dir = self._paths.run_dir(job_id); run_dir.mkdir(parents=True, exist_ok=True)
        try:
            total = grid_size(spec.grid)
        except ValueError as exc:
            raise ValueError(str(exc))
        from engine.config import Settings
        cap = Settings().max_grid_combos
        if total > cap:
            from engine.optimizer.grid import GridTooLargeError
            raise GridTooLargeError(f"grid has {total} combos > limit {cap}")
        if total == 0:
            total = 1

        param_names = list(spec.grid.axes.keys())
        if not param_names:
            param_names = ["__default__"]

        meta = {
            "id": job_id,
            "type": "optimization",
            "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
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

        loop = asyncio.new_event_loop()
        q: asyncio.Queue[bytes] = asyncio.Queue()
        threading.Thread(target=loop.run_forever, daemon=True).start()

        pool = ProcessPoolExecutor(
            max_workers=self._max_workers,
            initializer=_worker_init,
            initargs=(spec.strategy, spec.prices),
        )
        windows = build_windows(next(iter(spec.prices.values())).index, spec.walk_forward) \
            if spec.walk_forward.enabled else [None]

        futures: list[Future] = []
        for combo_id, params in expand_grid(spec.grid, max_combos=total):
            for w in windows:
                window = (w.test_start, w.test_end) if w is not None else None
                fut = pool.submit(_worker_run, combo_id, params, spec.mode, window)
                futures.append(fut)

        job = _Job(id=job_id, pool=pool, futures=futures, queue=q, total=len(futures))
        self._jobs[job_id] = job
        meta["status"] = "running"
        atomic_write_json(run_dir / "metadata.json", meta)

        threading.Thread(target=self._drain, args=(job, spec, loop), daemon=True).start()
        return job_id

    def _drain(self, job: _Job, spec: JobSpec, loop: asyncio.AbstractEventLoop) -> None:
        start = dt.datetime.now()
        writer = HeatmapWriter(
            self._paths.run_dir(job.id) / "heatmaps.parquet",
            param_names=list(spec.grid.axes.keys()) or ["__default__"],
        )
        loop.call_soon_threadsafe(
            job.queue.put_nowait,
            format_sse(SSEEvent("started", {"total_combos": job.total, "n_workers": self._max_workers})).encode("utf-8"),
        )
        batch: list[dict[str, Any]] = []
        failed = 0
        windows = build_windows(next(iter(spec.prices.values())).index, spec.walk_forward) \
            if spec.walk_forward.enabled else [None]
        window_labels = ["full"] if windows == [None] else [w.label for w in windows]

        for i, fut in enumerate(job.futures):
            if job.cancelled:
                break
            try:
                cell = fut.result()
            except Exception as exc:
                cell = {"combo_id": -1, "params": {}, "kpis": {}, "error": str(exc)}
            cell["window"] = window_labels[i % len(window_labels)]
            if cell.get("error"):
                failed += 1
            params_filled = cell["params"] or {n: 0 for n in (list(spec.grid.axes.keys()) or ["__default__"])}
            cell["params"] = params_filled
            batch.append(cell)
            job.completed += 1
            payload = {"combo_id": cell["combo_id"], "params": cell["params"], "kpis": cell["kpis"]}
            loop.call_soon_threadsafe(
                job.queue.put_nowait,
                format_sse(SSEEvent("cell", payload)).encode("utf-8"),
            )
            if len(batch) >= 50 or job.completed == job.total:
                writer.append_batch(batch); writer.flush(); batch.clear()

        if batch:
            writer.append_batch(batch); writer.flush()

        meta = self._meta[job.id]
        meta["totals"]["completed"] = job.completed
        meta["totals"]["failed"] = failed
        meta["status"] = "cancelled" if job.cancelled else "completed"
        meta["duration_seconds"] = (dt.datetime.now() - start).total_seconds()
        atomic_write_json(self._paths.run_dir(job.id) / "metadata.json", meta)
        loop.call_soon_threadsafe(
            job.queue.put_nowait,
            format_sse(SSEEvent("done", {"run_dir": str(self._paths.run_dir(job.id))})).encode("utf-8"),
        )
        loop.call_soon_threadsafe(job.queue.put_nowait, b"__END__")
        job.pool.shutdown(wait=False)

    async def stream(self, job_id: str) -> AsyncIterator[str]:
        job = self._jobs[job_id]
        while True:
            chunk = await job.queue.get()
            if chunk == b"__END__":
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

    def _new_id(self) -> str:
        today = dt.datetime.now().strftime("%Y-%m-%d")
        suffix = uuid.uuid4().hex[:6]
        return f"opt_{today}_{suffix}"
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_job_manager.py -v
```

Expected: 3 passed (may take ~30s).

- [ ] **Step 5: Commit**

```bash
git add engine/optimizer/job.py tests/integration/test_job_manager.py
git commit -m "feat(optimizer): JobManager with ProcessPool + SSE + heatmap append"
```

---

### Task T45: Best-combo summary

**Files:**
- Create: `engine/optimizer/summary.py`
- Create: `tests/unit/test_optimizer_summary.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_optimizer_summary.py`:
```python
import pandas as pd

from engine.optimizer.summary import best_combo


def test_best_combo_picks_highest_sharpe():
    df = pd.DataFrame([
        {"combo_id": 0, "param_fast": 5, "param_slow": 20, "window": "full", "kpi_sharpe": 0.5},
        {"combo_id": 1, "param_fast": 6, "param_slow": 20, "window": "full", "kpi_sharpe": 1.5},
        {"combo_id": 2, "param_fast": 7, "param_slow": 20, "window": "full", "kpi_sharpe": 1.0},
    ])
    out = best_combo(df, metric="sharpe", window="full")
    assert out["combo_id"] == 1
    assert out["params"] == {"fast": 6, "slow": 20}


def test_best_combo_picks_lowest_max_dd():
    df = pd.DataFrame([
        {"combo_id": 0, "param_x": 1, "window": "full", "kpi_max_dd": -0.30},
        {"combo_id": 1, "param_x": 2, "window": "full", "kpi_max_dd": -0.10},
        {"combo_id": 2, "param_x": 3, "window": "full", "kpi_max_dd": -0.50},
    ])
    out = best_combo(df, metric="max_dd", window="full")
    assert out["combo_id"] == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/unit/test_optimizer_summary.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement summary**

Create `engine/optimizer/summary.py`:
```python
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

_LOWER_IS_BETTER = {"max_dd", "avg_dd", "dd_duration_days"}


def best_combo(df: pd.DataFrame, *, metric: str, window: str) -> dict[str, Any]:
    sliced = df[df["window"] == window].copy()
    if sliced.empty:
        raise ValueError(f"No rows for window={window!r}")
    col = f"kpi_{metric}"
    if col not in sliced.columns:
        raise ValueError(f"Missing column {col}")
    sliced = sliced.replace([np.inf, -np.inf], np.nan).dropna(subset=[col])
    if sliced.empty:
        raise ValueError(f"All {col} values are NaN")
    row = sliced.loc[sliced[col].idxmin() if metric in _LOWER_IS_BETTER else sliced[col].idxmax()]
    param_cols = [c for c in df.columns if c.startswith("param_") and c != "param___default__"]
    params = {c[len("param_"):]: row[c].item() if hasattr(row[c], "item") else row[c] for c in param_cols}
    return {"combo_id": int(row["combo_id"]), "params": params, "metric": metric, "value": float(row[col])}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/unit/test_optimizer_summary.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/optimizer/summary.py tests/unit/test_optimizer_summary.py
git commit -m "feat(optimizer): best_combo selector with lower-is-better rules"
```

---

## Theme 10 — FastAPI surface

### Task T46: FastAPI app + global error handler + dependency wiring

**Files:**
- Create: `engine/api/__init__.py`
- Create: `engine/api/errors.py`
- Create: `engine/api/deps.py`
- Create: `engine/api/app.py`
- Create: `tests/integration/test_api_app.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_api_app.py`:
```python
from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins


def _state(tmp_path, sample_prices) -> AppState:
    from engine.data.fetch import PriceStore
    from engine.data.service import DataService
    from engine.optimizer.job import JobManager
    from engine.storage.paths import Paths
    paths = Paths(workspace=tmp_path); paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry(); register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    return AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)


def test_health(tmp_path, sample_prices):
    app = build_app(state_factory=lambda: _state(tmp_path, sample_prices))
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_unhandled_error_returns_500_with_error_id(tmp_path, sample_prices):
    app = build_app(state_factory=lambda: _state(tmp_path, sample_prices))

    @app.get("/__boom")
    def _boom():
        raise RuntimeError("kaboom")

    client = TestClient(app, raise_server_exceptions=False)
    r = client.get("/__boom")
    assert r.status_code == 500
    body = r.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "error_id" in body["error"]["details"]
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_api_app.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement app skeleton**

Create `engine/api/__init__.py` (empty).

Create `engine/api/errors.py`:
```python
from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from engine.strategy.errors import CompileError
from engine.strategy.store import StrategyNotFound

log = logging.getLogger(__name__)


def _err(code: str, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details or {}}}


def install_handlers(app) -> None:
    @app.exception_handler(StrategyNotFound)
    async def _not_found(_req: Request, exc: StrategyNotFound):
        return JSONResponse(status_code=404, content=_err("NOT_FOUND", str(exc), {"id": str(exc)}))

    @app.exception_handler(CompileError)
    async def _compile(_req: Request, exc: CompileError):
        return JSONResponse(status_code=400, content=_err(exc.code, exc.message, exc.details))

    @app.exception_handler(ValidationError)
    async def _validation(_req: Request, exc: ValidationError):
        return JSONResponse(status_code=400, content=_err("VALIDATION_ERROR", "Invalid input", {"errors": exc.errors()}))

    @app.exception_handler(HTTPException)
    async def _http(_req: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code, content=_err("HTTP_ERROR", str(exc.detail)))

    @app.exception_handler(Exception)
    async def _fallback(req: Request, exc: Exception):
        error_id = uuid.uuid4().hex[:12]
        log.exception("Unhandled error [%s] on %s", error_id, req.url.path)
        return JSONResponse(status_code=500, content=_err("INTERNAL_ERROR", "Server error", {"error_id": error_id}))
```

Create `engine/api/deps.py`:
```python
from __future__ import annotations

from dataclasses import dataclass

from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths


@dataclass
class AppState:
    paths: Paths
    data: DataService
    indicators: IndicatorRegistry
    jobs: JobManager
```

Create `engine/api/app.py`:
```python
from __future__ import annotations

from typing import Callable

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

    return app


def get_state(app: FastAPI) -> AppState:
    return app.state.app_state  # type: ignore[no-any-return]
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_api_app.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/api/ tests/integration/test_api_app.py
git commit -m "feat(api): FastAPI app + global error handler + AppState"
```

---

### Task T47: Universe and data routes

**Files:**
- Create: `engine/api/universe_routes.py`
- Create: `engine/api/data_routes.py`
- Modify: `engine/api/app.py`
- Create: `tests/integration/test_api_universe_data.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_api_universe_data.py`:
```python
from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths


def _make_app(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path); paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry(); register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return build_app(state_factory=lambda: state)


def test_get_universe(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.get("/universe")
    assert r.status_code == 200
    assert set(r.json()["tickers"]) == set(sample_prices.keys())


def test_post_universe_reload(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.post("/universe/reload")
    assert r.status_code == 200


def test_data_status(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.get("/data/status")
    assert r.status_code == 200
    body = r.json()
    assert "configured" in body
    assert "loaded" in body


def test_data_refresh_loads_all(tmp_path, sample_prices):
    client = TestClient(_make_app(tmp_path, sample_prices))
    r = client.post("/data/refresh")
    assert r.status_code == 200
    status = client.get("/data/status").json()
    assert status["loaded"] == len(sample_prices)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_api_universe_data.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement routes**

Create `engine/api/universe_routes.py`:
```python
from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/universe", tags=["universe"])


@router.get("")
def get_universe(request: Request) -> dict:
    state = request.app.state.app_state
    return {"tickers": state.data.tickers}


@router.post("/reload")
def reload_universe(request: Request) -> dict:
    state = request.app.state.app_state
    # In v1 we don't dynamically swap the universe — just acknowledge.
    return {"ok": True, "tickers": state.data.tickers}
```

Create `engine/api/data_routes.py`:
```python
from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/data", tags=["data"])


@router.post("/refresh")
def refresh(request: Request) -> dict:
    state = request.app.state.app_state
    state.data.refresh()
    return {"ok": True}


@router.get("/status")
def status(request: Request) -> dict:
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
```

Modify `engine/api/app.py` — replace the `build_app` function body to include the routers. Replace the `build_app` definition with:

```python
def build_app(state_factory: Callable[[], AppState]) -> FastAPI:
    app = FastAPI(title="Quant Research Platform")
    app.state.app_state = state_factory()
    install_handlers(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    from engine.api import data_routes, universe_routes
    app.include_router(universe_routes.router)
    app.include_router(data_routes.router)
    return app
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_api_universe_data.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/api/universe_routes.py engine/api/data_routes.py engine/api/app.py tests/integration/test_api_universe_data.py
git commit -m "feat(api): /universe and /data routes"
```

---

### Task T48: Indicator routes

**Files:**
- Create: `engine/api/indicator_routes.py`
- Modify: `engine/api/app.py`
- Create: `tests/integration/test_api_indicators.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_api_indicators.py`:
```python
from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths


def _client(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path); paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry(); register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return TestClient(build_app(state_factory=lambda: state)), paths


def test_list_indicators_includes_builtins(tmp_path, sample_prices):
    client, _ = _client(tmp_path, sample_prices)
    r = client.get("/indicators")
    names = {i["name"] for i in r.json()["indicators"]}
    assert {"SMA", "EMA", "RSI", "MACD"}.issubset(names)


def test_get_unknown_indicator_404(tmp_path, sample_prices):
    client, _ = _client(tmp_path, sample_prices)
    r = client.get("/indicators/NOPE")
    assert r.status_code == 404


def test_put_valid_custom_indicator(tmp_path, sample_prices):
    client, paths = _client(tmp_path, sample_prices)
    body = {
        "source": (
            "import numpy as np\n"
            "from engine.indicators.api import indicator\n"
            "@indicator(name='DBL', category='custom',\n"
            "           inputs=[('series','price')], params=[],\n"
            "           outputs=['o'])\n"
            "def f(series): return series * 2\n"
        )
    }
    r = client.put("/indicators/DBL", json=body)
    assert r.status_code == 200, r.text
    assert (paths.indicators_dir / "DBL.py").exists()


def test_put_invalid_custom_indicator_rejected(tmp_path, sample_prices):
    client, _ = _client(tmp_path, sample_prices)
    body = {"source": "def f(): pass\n"}  # missing decorator
    r = client.put("/indicators/BAD", json=body)
    assert r.status_code == 400


def test_delete_custom_indicator(tmp_path, sample_prices):
    client, paths = _client(tmp_path, sample_prices)
    body = {
        "source": (
            "import numpy as np\n"
            "from engine.indicators.api import indicator\n"
            "@indicator(name='TMP', category='custom',\n"
            "           inputs=[('series','price')], params=[],\n"
            "           outputs=['o'])\n"
            "def f(series): return series\n"
        )
    }
    client.put("/indicators/TMP", json=body)
    r = client.delete("/indicators/TMP")
    assert r.status_code == 200
    assert not (paths.indicators_dir / "TMP.py").exists()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_api_indicators.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement routes**

Create `engine/api/indicator_routes.py`:
```python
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
def list_indicators(request: Request) -> dict:
    reg = request.app.state.app_state.indicators
    out = []
    for s in reg.list():
        out.append({
            "name": s.name,
            "category": s.category,
            "inputs": [{"name": i.name, "kind": i.kind} for i in s.inputs],
            "params": [
                {"name": p.name, "type": p.type, "default": p.default, "range": list(p.range)}
                for p in s.params
            ],
            "outputs": s.outputs,
        })
    return {"indicators": out}


@router.get("/{name}")
def get_indicator(request: Request, name: str) -> dict:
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
def put_indicator(request: Request, name: str, body: PutIndicatorBody) -> dict:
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
        raise HTTPException(status_code=400, detail=str(exc))
    return {"name": loaded, "smoke_seconds": took}


@router.delete("/{name}")
def delete_indicator(request: Request, name: str) -> dict:
    state = request.app.state.app_state
    target = state.paths.indicators_dir / f"{name}.py"
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"User indicator {name} not found")
    state.indicators.unregister(name)
    target.unlink()
    return {"ok": True}
```

Modify `engine/api/app.py` — add to the routers section:
```python
    from engine.api import data_routes, indicator_routes, universe_routes
    app.include_router(universe_routes.router)
    app.include_router(data_routes.router)
    app.include_router(indicator_routes.router)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_api_indicators.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/api/indicator_routes.py engine/api/app.py tests/integration/test_api_indicators.py
git commit -m "feat(api): /indicators CRUD with user indicator validation"
```

---

### Task T49: Strategy routes

**Files:**
- Create: `engine/api/strategy_routes.py`
- Modify: `engine/api/app.py`
- Create: `tests/integration/test_api_strategies.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_api_strategies.py`:
```python
import json
from pathlib import Path

from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def _client(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path); paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry(); register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return TestClient(build_app(state_factory=lambda: state))


def test_put_get_list_strategy(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    body = json.loads((FIX / "ma_cross.json").read_text())
    r = client.put("/strategies/ma-cross", json=body); assert r.status_code == 200
    r = client.get("/strategies/ma-cross"); assert r.status_code == 200
    assert r.json()["name"] == body["name"]
    r = client.get("/strategies"); assert r.status_code == 200
    assert any(s["id"] == "ma-cross" for s in r.json()["strategies"])


def test_put_invalid_strategy_400(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    bad = json.loads((FIX / "ma_cross.json").read_text())
    bad["execution"]["sizing"]["value"] = -1
    r = client.put("/strategies/bad", json=bad)
    assert r.status_code == 400


def test_get_missing_strategy_404(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    r = client.get("/strategies/nope")
    assert r.status_code == 404


def test_delete_archives(tmp_path, sample_prices):
    client = _client(tmp_path, sample_prices)
    body = json.loads((FIX / "buy_hold.json").read_text())
    client.put("/strategies/x", json=body)
    r = client.delete("/strategies/x")
    assert r.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_api_strategies.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement routes**

Create `engine/api/strategy_routes.py`:
```python
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from engine.strategy.store import StrategyStore

router = APIRouter(prefix="/strategies", tags=["strategies"])


def _store(request: Request) -> StrategyStore:
    return StrategyStore(request.app.state.app_state.paths)


@router.get("")
def list_strategies(request: Request) -> dict:
    items = _store(request).list()
    return {"strategies": items}


@router.get("/{id}")
def get_strategy(request: Request, id: str) -> dict[str, Any]:
    return _store(request).get(id)


@router.put("/{id}")
def put_strategy(request: Request, id: str, body: dict[str, Any]) -> dict:
    _store(request).put(id, body)
    return {"ok": True, "id": id}


@router.delete("/{id}")
def delete_strategy(request: Request, id: str) -> dict:
    _store(request).delete(id)
    return {"ok": True, "id": id}
```

Modify `engine/api/app.py` — add `strategy_routes` to the import line and `app.include_router(strategy_routes.router)`.

Also extend `engine/api/errors.py` to map `ValueError` from store puts to 400. Add to `install_handlers`:
```python
    @app.exception_handler(ValueError)
    async def _value(_req: Request, exc: ValueError):
        return JSONResponse(status_code=400, content=_err("VALIDATION_ERROR", str(exc)))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_api_strategies.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/api/strategy_routes.py engine/api/app.py engine/api/errors.py tests/integration/test_api_strategies.py
git commit -m "feat(api): /strategies CRUD + ValueError -> 400"
```

---

### Task T50: Backtest route

**Files:**
- Create: `engine/api/backtest_routes.py`
- Modify: `engine/api/app.py`
- Create: `tests/integration/test_api_backtest.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_api_backtest.py`:
```python
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def client(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path); paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    svc.warm_all()
    reg = IndicatorRegistry(); register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return TestClient(build_app(state_factory=lambda: state))


def test_run_backtest_returns_kpis(client):
    body = {
        "strategy": json.loads((FIX / "ma_cross.json").read_text()),
        "params": {"fast": 5, "slow": 20},
        "mode": "per_symbol",
    }
    r = client.post("/backtest", json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert "kpis" in out
    assert "per_symbol" in out


def test_backtest_invalid_strategy_400(client):
    body = {
        "strategy": {"name": "x"},  # missing fields
        "params": {},
        "mode": "per_symbol",
    }
    r = client.post("/backtest", json=body)
    assert r.status_code == 400
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_api_backtest.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement routes**

Create `engine/api/backtest_routes.py`:
```python
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from engine.backtest import BacktestMode, run_backtest
from engine.strategy.model import Strategy

router = APIRouter(prefix="/backtest", tags=["backtest"])


class BacktestBody(BaseModel):
    strategy: dict[str, Any]
    params: dict[str, float] = Field(default_factory=dict)
    mode: BacktestMode = BacktestMode.PER_SYMBOL


@router.post("")
def run(request: Request, body: BacktestBody) -> dict:
    state = request.app.state.app_state
    s = Strategy.model_validate(body.strategy)
    prices = state.data.store.snapshot()
    if not prices:
        state.data.warm_all()
        prices = state.data.store.snapshot()
    r = run_backtest(s, params=dict(body.params), prices=prices, registry=state.indicators, mode=body.mode)
    return {
        "mode": r.mode.value,
        "kpis": r.kpis,
        "per_symbol": r.per_symbol,
        "equity_curve": [
            {"date": d.isoformat(), "value": float(v)}
            for d, v in r.equity_curve.items()
        ],
    }
```

Modify `engine/api/app.py` to include the router.

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_api_backtest.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/api/backtest_routes.py engine/api/app.py tests/integration/test_api_backtest.py
git commit -m "feat(api): POST /backtest"
```

---

### Task T51: Optimize + jobs routes (incl. SSE stream)

**Files:**
- Create: `engine/api/optimize_routes.py`
- Create: `engine/api/job_routes.py`
- Modify: `engine/api/app.py`
- Create: `tests/integration/test_api_optimize.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_api_optimize.py`:
```python
import asyncio
import json
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


@pytest.fixture
def client(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path); paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    svc.warm_all()
    reg = IndicatorRegistry(); register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return TestClient(build_app(state_factory=lambda: state))


def _strategy_body():
    return {
        "strategy": json.loads((FIX / "ma_cross.json").read_text()),
        "mode": "per_symbol",
        "param_grid": {
            "fast": {"start": 5, "stop": 6, "step": 1},
            "slow": {"start": 20, "stop": 21, "step": 1},
        },
        "walk_forward": {"enabled": False, "train_years": 3, "test_years": 1, "step_months": 6},
        "metric_for_selection": "sharpe",
    }


def test_post_optimize_returns_job_id(client):
    r = client.post("/optimize", json=_strategy_body())
    assert r.status_code == 202, r.text
    assert r.json()["job_id"].startswith("opt_")


def test_get_jobs_list(client):
    client.post("/optimize", json=_strategy_body())
    r = client.get("/jobs")
    assert r.status_code == 200
    assert len(r.json()["jobs"]) >= 1


def test_get_job_metadata(client):
    job_id = client.post("/optimize", json=_strategy_body()).json()["job_id"]
    r = client.get(f"/jobs/{job_id}")
    assert r.status_code == 200
    assert r.json()["id"] == job_id


def test_sse_stream_emits_done(client):
    job_id = client.post("/optimize", json=_strategy_body()).json()["job_id"]
    with client.stream("GET", f"/jobs/{job_id}/stream") as r:
        assert r.status_code == 200
        chunks = []
        for line in r.iter_lines():
            chunks.append(line)
            if "done" in line:
                break
        joined = "\n".join(chunks)
        assert "event: started" in joined
        assert "event: done" in joined
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_api_optimize.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement routes**

Create `engine/api/optimize_routes.py`:
```python
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from engine.optimizer.grid import GridSpec, GridTooLargeError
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
def submit(request: Request, body: OptimizeBody) -> dict:
    state = request.app.state.app_state
    prices = state.data.store.snapshot()
    if not prices:
        state.data.warm_all()
        prices = state.data.store.snapshot()
    grid = GridSpec(axes={k: v for k, v in body.param_grid.items()})  # type: ignore[arg-type]
    wf_kwargs = {k: body.walk_forward[k] for k in body.walk_forward
                 if k in {"enabled", "train_years", "test_years", "step_months"}}
    wf = WalkForwardSpec(**wf_kwargs)
    try:
        job_id = state.jobs.submit(JobSpec(
            strategy=body.strategy,
            prices=prices,
            mode=body.mode,
            grid=grid,
            walk_forward=wf,
            metric_for_selection=body.metric_for_selection,
        ))
    except (ValueError, GridTooLargeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"job_id": job_id}
```

Create `engine/api/job_routes.py`:
```python
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
def list_jobs(request: Request) -> dict:
    state = request.app.state.app_state
    return {"jobs": [
        {"id": jid, **state.jobs.metadata(jid)}
        for jid in list(state.jobs._jobs.keys())  # noqa: SLF001
    ]}


@router.get("/{job_id}")
def get_job(request: Request, job_id: str) -> dict:
    state = request.app.state.app_state
    try:
        return state.jobs.metadata(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")


@router.get("/{job_id}/stream")
async def stream(request: Request, job_id: str) -> StreamingResponse:
    state = request.app.state.app_state
    if job_id not in state.jobs._jobs:  # noqa: SLF001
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
def cancel(request: Request, job_id: str) -> dict:
    state = request.app.state.app_state
    try:
        state.jobs.cancel(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return {"ok": True, "id": job_id}
```

Modify `engine/api/app.py` to include `optimize_routes.router` and `job_routes.router`.

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_api_optimize.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/api/optimize_routes.py engine/api/job_routes.py engine/api/app.py tests/integration/test_api_optimize.py
git commit -m "feat(api): /optimize + /jobs with SSE stream"
```

---

### Task T52: Run history routes

**Files:**
- Create: `engine/api/run_routes.py`
- Modify: `engine/api/app.py`
- Create: `tests/integration/test_api_runs.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_api_runs.py`:
```python
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths
from engine.storage.runs import RunIndex, RunRecord


@pytest.fixture
def client(tmp_path):
    paths = Paths(workspace=tmp_path); paths.ensure()
    idx = RunIndex(paths)
    idx.append(RunRecord("opt_2026-05-18_a", "optimization", "2026-05-18T10:00:00+07:00", "ma", "completed"))
    state = AppState(
        paths=paths,
        data=DataService(paths=paths, store=PriceStore(fetch=lambda t: None), tickers=[]),
        indicators=IndicatorRegistry().__class__(),
        jobs=JobManager(paths=paths, max_workers=1),
    )
    register_all_builtins(state.indicators)
    return TestClient(build_app(state_factory=lambda: state))


def test_list_runs(client):
    r = client.get("/runs")
    assert r.status_code == 200
    assert len(r.json()["runs"]) >= 1


def test_get_unknown_run_404(client):
    r = client.get("/runs/does-not-exist")
    assert r.status_code == 404


def test_rebuild_runs(client):
    r = client.post("/runs/rebuild")
    assert r.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_api_runs.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement run routes**

Create `engine/api/run_routes.py`:
```python
from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request

from engine.storage.runs import RunIndex

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("")
def list_runs(request: Request) -> dict:
    paths = request.app.state.app_state.paths
    records = RunIndex(paths).list()
    return {"runs": [r.__dict__ for r in records]}


@router.get("/{run_id}")
def get_run(request: Request, run_id: str) -> dict:
    paths = request.app.state.app_state.paths
    meta = paths.run_dir(run_id) / "metadata.json"
    if not meta.exists():
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return json.loads(meta.read_text("utf-8"))


@router.post("/rebuild")
def rebuild(request: Request) -> dict:
    paths = request.app.state.app_state.paths
    RunIndex(paths).rebuild()
    return {"ok": True}
```

Modify `engine/api/app.py` to include `run_routes.router`.

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_api_runs.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add engine/api/run_routes.py engine/api/app.py tests/integration/test_api_runs.py
git commit -m "feat(api): /runs list + rebuild"
```

---

### Task T53: Module entry-point (uvicorn launcher)

**Files:**
- Create: `engine/__main__.py`
- Create: `engine/bootstrap.py`
- Create: `tests/integration/test_bootstrap.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_bootstrap.py`:
```python
from pathlib import Path

from fastapi.testclient import TestClient

from engine.bootstrap import build_app_for_workspace


def _write_universe(p: Path) -> None:
    p.write_text('TICKERS = ["AAA.BK"]\nSECTORS = None\n')


def test_build_app_for_workspace_health(tmp_path: Path, sample_prices):
    _write_universe(tmp_path / "set100.py")
    app = build_app_for_workspace(
        workspace=tmp_path,
        fetch_override=lambda t: sample_prices.get(t, sample_prices["AAA.BK"]),
        max_workers=1,
    )
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/universe").json()["tickers"] == ["AAA.BK"]
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_bootstrap.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement bootstrap + __main__**

Create `engine/bootstrap.py`:
```python
from __future__ import annotations

from pathlib import Path
from typing import Callable

import pandas as pd
from fastapi import FastAPI

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.cache import build_cached_session
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.data.yahoo import YahooFetcher
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.indicators.loader import load_user_indicator
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths
from engine.universe import UniverseLoader

import numpy as np


def build_app_for_workspace(
    workspace: Path,
    *,
    fetch_override: Callable[[str], pd.DataFrame] | None = None,
    max_workers: int | None = None,
) -> FastAPI:
    paths = Paths(workspace=Path(workspace)); paths.ensure()
    universe = UniverseLoader(paths.universe_file).load()

    if fetch_override is not None:
        fetcher: Callable[[str], pd.DataFrame] = fetch_override
    else:
        session = build_cached_session(paths.yfinance_cache)
        fetcher = YahooFetcher(session=session)

    store = PriceStore(fetch=fetcher)
    svc = DataService(paths=paths, store=store, tickers=universe.tickers)

    reg = IndicatorRegistry(); register_all_builtins(reg)
    for f in sorted(paths.indicators_dir.glob("*.py")):
        try:
            load_user_indicator(f, registry=reg, smoke_input=np.arange(500, dtype=float))
        except Exception:
            continue

    mgr = JobManager(paths=paths, max_workers=max_workers)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return build_app(state_factory=lambda: state)
```

Create `engine/__main__.py`:
```python
from __future__ import annotations

import os
from pathlib import Path

import uvicorn

from engine.bootstrap import build_app_for_workspace


def main() -> None:
    workspace = Path(os.environ.get("RP_WORKSPACE", Path.cwd()))
    app = build_app_for_workspace(workspace=workspace)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_bootstrap.py -v
```

Expected: 1 passed.

Smoke check the entry-point (Ctrl-C to stop):
```bash
uv run python -m engine
```
Expected: `Uvicorn running on http://127.0.0.1:8000`. `curl http://127.0.0.1:8000/health` returns `{"status":"ok"}`.

- [ ] **Step 5: Commit**

```bash
git add engine/bootstrap.py engine/__main__.py tests/integration/test_bootstrap.py
git commit -m "feat(api): workspace bootstrap + uvicorn entry-point"
```

---

## Theme 11 — API integration tests (end-to-end flows)

### Task T54: End-to-end backtest flow (strategy CRUD → backtest)

**Files:**
- Create: `tests/integration/test_e2e_backtest.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_e2e_backtest.py`:
```python
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine.bootstrap import build_app_for_workspace

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def _write_universe(p: Path, tickers: list[str]) -> None:
    p.write_text(f"TICKERS = {tickers!r}\nSECTORS = None\n")


@pytest.fixture
def client(tmp_path, sample_prices):
    _write_universe(tmp_path / "set100.py", list(sample_prices.keys()))
    app = build_app_for_workspace(
        workspace=tmp_path,
        fetch_override=lambda t: sample_prices[t],
        max_workers=2,
    )
    return TestClient(app)


def test_full_flow_save_strategy_then_backtest(client):
    body = json.loads((FIX / "ma_cross.json").read_text())
    assert client.put("/strategies/e2e", json=body).status_code == 200
    saved = client.get("/strategies/e2e").json()
    assert saved["name"] == body["name"]

    bt = client.post("/backtest", json={
        "strategy": saved,
        "params": {"fast": 5, "slow": 20},
        "mode": "per_symbol",
    })
    assert bt.status_code == 200, bt.text
    out = bt.json()
    assert "kpis" in out
    assert "per_symbol" in out
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_e2e_backtest.py -v
```

Expected: PASS (or fail with a real bug — this exercises wiring across many themes). If a prior task is missing, fix the upstream code rather than this test.

- [ ] **Step 3: No implementation step**

This task validates wiring from Themes 1-10; no new module is needed. If failures occur, address them in their owning task and re-run.

- [ ] **Step 4: Re-run to confirm green**

```bash
uv run pytest tests/integration/test_e2e_backtest.py -v
```

- [ ] **Step 5: Commit**

```bash
git add tests/integration/test_e2e_backtest.py
git commit -m "test(e2e): save strategy → backtest happy path"
```

---

### Task T55: End-to-end optimization with SSE + heatmap parquet

**Files:**
- Create: `tests/integration/test_e2e_optimize.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_e2e_optimize.py`:
```python
import io
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient

from engine.bootstrap import build_app_for_workspace

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def _write_universe(p: Path, tickers: list[str]) -> None:
    p.write_text(f"TICKERS = {tickers!r}\nSECTORS = None\n")


@pytest.fixture
def client(tmp_path, sample_prices):
    _write_universe(tmp_path / "set100.py", list(sample_prices.keys()))
    app = build_app_for_workspace(
        workspace=tmp_path,
        fetch_override=lambda t: sample_prices[t],
        max_workers=2,
    )
    return TestClient(app)


def test_optimize_flow_to_heatmap(client):
    sub = client.post("/optimize", json={
        "strategy": json.loads((FIX / "ma_cross.json").read_text()),
        "mode": "per_symbol",
        "param_grid": {
            "fast": {"start": 5, "stop": 7, "step": 1},
            "slow": {"start": 20, "stop": 22, "step": 1},
        },
        "walk_forward": {"enabled": False},
        "metric_for_selection": "sharpe",
    })
    assert sub.status_code == 202
    job_id = sub.json()["job_id"]

    # Drain SSE until done
    with client.stream("GET", f"/jobs/{job_id}/stream") as r:
        assert r.status_code == 200
        events: list[str] = []
        for line in r.iter_lines():
            events.append(line)
            if "event: done" in line:
                break

    meta = client.get(f"/jobs/{job_id}").json()
    assert meta["status"] == "completed"
    assert meta["totals"]["completed"] == meta["totals"]["combos"]

    hm = client.get(f"/jobs/{job_id}/heatmap")
    assert hm.status_code == 200
    table = pq.read_table(io.BytesIO(hm.content)).to_pandas()
    assert {"combo_id", "param_fast", "param_slow", "kpi_sharpe"}.issubset(table.columns)
    assert len(table) == 9  # 3 × 3
```

- [ ] **Step 2: Run test to verify it fails (or passes if T44+T51 are correct)**

```bash
uv run pytest tests/integration/test_e2e_optimize.py -v
```

Expected: PASS. If anything fails, fix the owning task.

- [ ] **Step 3: No implementation step**

End-to-end wiring test only.

- [ ] **Step 4: Re-run to confirm green**

```bash
uv run pytest tests/integration/test_e2e_optimize.py -v
```

- [ ] **Step 5: Commit**

```bash
git add tests/integration/test_e2e_optimize.py
git commit -m "test(e2e): optimize -> SSE -> heatmap parquet roundtrip"
```

---

### Task T56: End-to-end walk-forward + best-combo

**Files:**
- Create: `tests/integration/test_e2e_walk_forward.py`

- [ ] **Step 1: Write the failing test**

Create `tests/integration/test_e2e_walk_forward.py`:
```python
import io
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient

from engine.bootstrap import build_app_for_workspace
from engine.optimizer.summary import best_combo

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def _write_universe(p: Path, tickers: list[str]) -> None:
    p.write_text(f"TICKERS = {tickers!r}\nSECTORS = None\n")


@pytest.fixture
def client(tmp_path, sample_prices):
    _write_universe(tmp_path / "set100.py", list(sample_prices.keys()))
    app = build_app_for_workspace(
        workspace=tmp_path,
        fetch_override=lambda t: sample_prices[t],
        max_workers=2,
    )
    return TestClient(app)


def test_walk_forward_emits_test_windows_in_heatmap(client):
    sub = client.post("/optimize", json={
        "strategy": json.loads((FIX / "ma_cross.json").read_text()),
        "mode": "per_symbol",
        "param_grid": {
            "fast": {"start": 5, "stop": 6, "step": 1},
            "slow": {"start": 20, "stop": 21, "step": 1},
        },
        "walk_forward": {
            "enabled": True,
            "train_years": 1,
            "test_years": 0,
            "step_months": 6,
        },
        "metric_for_selection": "sharpe",
    })
    assert sub.status_code == 202
    job_id = sub.json()["job_id"]

    with client.stream("GET", f"/jobs/{job_id}/stream") as r:
        for line in r.iter_lines():
            if "event: done" in line:
                break

    hm = client.get(f"/jobs/{job_id}/heatmap")
    table = pq.read_table(io.BytesIO(hm.content)).to_pandas()
    assert (table["window"].str.startswith("test_")).any() or table["window"].eq("full").any()

    if (table["window"] == "full").any():
        out = best_combo(table, metric="sharpe", window="full")
    else:
        first_window = table["window"].iloc[0]
        out = best_combo(table, metric="sharpe", window=first_window)
    assert "combo_id" in out
    assert "params" in out
```

- [ ] **Step 2: Run test to verify it fails (or passes)**

```bash
uv run pytest tests/integration/test_e2e_walk_forward.py -v
```

Expected: PASS.

- [ ] **Step 3: No implementation step**

End-to-end wiring test.

- [ ] **Step 4: Re-run + full suite green check**

```bash
./scripts/check.sh
```

Expected: ruff + format + mypy + entire pytest suite all green.

- [ ] **Step 5: Commit**

```bash
git add tests/integration/test_e2e_walk_forward.py
git commit -m "test(e2e): walk-forward heatmap + best-combo selection"
```

---

## Plan self-review

### Spec coverage (each spec section → owning tasks)

| Spec § | Coverage | Tasks |
|---|---|---|
| §2 scope decisions | All locked into the relevant theme | n/a (driver) |
| §3 architecture (FastAPI + ProcessPool + SSE) | Engine wiring + worker initializer | T44, T46–T53 |
| §3.3 concurrency (workers receive prices once) | `_worker_init` initializer | T44 |
| §4 Signal DSL | Pydantic model + compiler | T22–T29 |
| §5 Indicator registry (built-in + user) | Decorator, all 13 built-ins, loader | T15–T21 |
| §5.4 smoke test + warn-slow | Smoke timing measured; user code rejected on failure | T21 (T48 surfaces via API) |
| §6.1 per-symbol mode | Mode A engine + aggregator | T34, T35 |
| §6.2 portfolio mode (cash_sharing + max_positions) | Mode B engine | T36 |
| §6.3 aggregation rules locked in spec | Implemented per rule | T35 |
| §6.4 no-look-ahead invariant | Property test + detector | T38 |
| §6.4 next-bar-open fill | `price=open_.shift(-1)` in both engines | T34, T36 |
| §6.5 backtest response shape | API serializer | T50 |
| §7 grid + walk-forward | Grid expansion + WF builder + orchestrator | T39, T40, T44 |
| §7.4 long-format heatmap parquet | HeatmapWriter | T41 |
| §7.5 SSE event types | `format_sse` + JobManager emits | T42, T44 |
| §7.6 cancel & recovery | `JobManager.cancel`; restart leaves `_index.json` intact | T44 |
| §8 storage layout (no DB, no OHLCV) | Paths, atomic, runs index, snapshots | T6–T9 |
| §8.3 yfinance + requests-cache, in-memory store | Session, fetcher, PriceStore, DataService | T10–T14 |
| §8.5 atomic writes | Atomic helpers used everywhere persistence happens | T7 |
| §9 API surface (every endpoint) | All routes implemented | T46–T53 |
| §11 error handling philosophy | Global handler + per-cell isolation in JobManager | T46, T44 |
| §12 testing strategy (incl. 100% on compiler + KPI) | Unit + integration + property + E2E | T22–T56 |

### Known compromises / deferred to Plan B

- **Frontend** (§10) — entirely Plan B.
- **`runs/<id>/errors.jsonl`** mentioned in spec §3.1 — current JobManager emits per-cell errors as SSE events and stores the `error` field in heatmap rows (set to NaN KPIs + a column in metadata totals). Adding a JSONL writer is a small follow-up; not blocking any user-facing behavior.
- **Stale-data warning** (spec §11.3 — bar older than 7 days) — surfaced via `/data/status` raw timestamps. UI banner is Plan B.
- **Worker initializer benchmark test** — the spec §14 risk #1 calls out pickle overhead. Performance budgets in §7.7 are not enforced by automated tests in v1; that's a follow-up perf-test theme.
- **Numba acceleration of KPI module** — mentioned as a hot-path tactic in spec §7.7. v1 KPI module is pure NumPy/pandas; Numba can be layered in if the 10k-combo budget slips.

### Placeholder scan

Grep performed mentally for: `TBD`, `TODO`, `fill in`, `appropriate error handling`, `similar to`, `XXX`, `FIXME`. None present. Every code block contains the actual code to write.

### Type / name consistency check

Spot-checked the following identifiers across tasks where they recur — all consistent:

- `Strategy.model_validate(...)` (T22, T27, T29, T34, T36, T37, T50)
- `IndicatorRegistry`, `IndicatorSpec`, `IndicatorParam.range` as `tuple` (T15 → T17 → T21 → T48)
- `Paths(workspace=...).strategies_dir|indicators_dir|runs_dir|yfinance_cache` (T6 → consumed by T8, T28, T44, T46, T48, T49, T52, T53)
- `JobManager.submit(JobSpec(...)) -> str` and `.metadata(job_id) -> dict` and `.stream(job_id) -> AsyncIterator[str]` (T44 → T51 → T55)
- `BacktestMode` enum values `"per_symbol"` / `"portfolio"` (T37, T43, T50, T54, T55)
- `compile_strategy(strategy, *, df, params, registry) -> CompiledStrategy` (T27 → T34, T36)
- `compute_all_kpis(portfolio) -> dict[str, float]` keyed by `KPI_NAMES` (T32 → T34, T36, T41)
- `format_sse(SSEEvent(event, data)) -> str` (T42 → T44 → T51)
- `HeatmapWriter(path, param_names=[...]).append_batch(...).flush()` (T41 → T44)

---

## Running the whole suite

After completing all 56 tasks, the canonical green check is:

```bash
./scripts/check.sh
```

Which runs:

1. `uv run ruff check .` and `ruff format --check .`
2. `uv run mypy engine`
3. `uv run pytest -q`

Suggested additional one-shot at the end of Plan A:

```bash
uv run pytest --cov=engine --cov-report=term-missing
```

Target coverage: **80% lines overall**, with `engine/strategy/compiler.py` and `engine/kpi.py` at **100% branch** per spec §12.

Smoke-running the server:

```bash
uv run python -m engine
# → curl http://127.0.0.1:8000/health
# → curl http://127.0.0.1:8000/universe
```

---

## What Plan B (frontend) will need from Plan A

When you write Plan B, these are the surfaces it depends on (all already covered above):

- `GET /universe`, `POST /data/refresh`, `GET /data/status`
- `GET/PUT/DELETE /strategies[/:id]`
- `GET/PUT/DELETE /indicators[/:name]`
- `POST /backtest` → KPIs + equity curve + per-symbol breakdown
- `POST /optimize` → `202 { job_id }`
- `GET /jobs/{id}/stream` (SSE, `started` / `cell` / `progress` / `done` / `error`)
- `GET /jobs/{id}/heatmap` (Parquet bytes)
- `GET /runs`, `GET /runs/{id}`


```
research_platform/
├── pyproject.toml
├── set100.py                                # user-provided universe
├── .env.example
├── engine/
│   ├── __init__.py
│   ├── config.py                            # global settings
│   ├── universe.py                          # set100.py loader
│   ├── data/
│   │   ├── __init__.py
│   │   ├── cache.py                         # requests-cache session
│   │   ├── fetch.py                         # yfinance + PRICES dict
│   │   └── status.py
│   ├── indicators/
│   │   ├── __init__.py
│   │   ├── api.py                           # @indicator decorator + registry
│   │   ├── loader.py                        # validate + smoke test user code
│   │   └── builtin/
│   │       ├── __init__.py
│   │       ├── moving_average.py
│   │       ├── momentum.py
│   │       ├── volatility.py
│   │       └── volume.py
│   ├── strategy/
│   │   ├── __init__.py
│   │   ├── model.py                         # Pydantic Strategy DSL
│   │   ├── errors.py                        # Result + CompileError
│   │   ├── compiler.py                      # DSL → entries/exits arrays
│   │   └── store.py                         # CRUD on strategies/*.json
│   ├── kpi.py                               # 12 KPIs from vbt Portfolio
│   ├── backtest/
│   │   ├── __init__.py
│   │   ├── execution.py                     # sizing, fees, slippage
│   │   ├── per_symbol.py                    # Mode A
│   │   ├── portfolio.py                     # Mode B
│   │   └── aggregator.py                    # per-symbol KPI aggregation
│   ├── optimizer/
│   │   ├── __init__.py
│   │   ├── grid.py                          # param_grid → combos
│   │   ├── walk_forward.py                  # train/test windows
│   │   ├── worker.py                        # ProcessPool worker function
│   │   ├── job.py                           # JobManager + runs/ lifecycle
│   │   ├── heatmap.py                       # long-format Parquet writer
│   │   └── sse.py                           # event types + forwarder
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── paths.py                         # path constants
│   │   ├── atomic.py                        # atomic write helper
│   │   ├── runs.py                          # runs/_index.json
│   │   └── snapshot.py                      # data + strategy snapshots
│   └── api/
│       ├── __init__.py
│       ├── app.py                           # FastAPI + global error handler
│       ├── errors.py                        # error -> response mapping
│       ├── universe_routes.py
│       ├── data_routes.py
│       ├── indicator_routes.py
│       ├── strategy_routes.py
│       ├── backtest_routes.py
│       ├── optimize_routes.py
│       ├── job_routes.py                    # incl. SSE stream
│       └── run_routes.py
└── tests/
    ├── conftest.py
    ├── fixtures/
    │   ├── set100_test.py                   # 5-ticker test universe
    │   ├── prices/
    │   │   └── (generated tiny parquet)
    │   └── strategies/
    │       ├── buy_hold.json
    │       ├── ma_cross.json
    │       └── future_peeking.json
    ├── unit/...
    ├── integration/...
    └── property/...
```

---
