# Quant Research Platform

A local, single-user research platform for the **Stock Exchange of Thailand SET100** universe that lets a non-coder:

1. **Compose buy/sell signals** as IF/THEN rules over indicators, fields, constants, and parameters — no Python required.
2. **Backtest** either per-symbol (each ticker independently, then aggregated) or as a single shared-capital portfolio.
3. **Optimize indicator parameters** by sweeping a grid (up to 3–4 params, ~10k combos) and explore results as **live-filling KPI heatmaps** with walk-forward in-sample / out-of-sample breakdowns.

Architectural emphasis: **fast** — single machine, vectorized engine, real concurrency, live UI feedback as results arrive.

---

## Status

| Component | Status |
|---|---|
| **Backend (Plan A)** | ✅ Complete — 56 tasks, 183 tests, 91% coverage, runs via `python -m engine` |
| **Frontend (Plan B)** | 🚧 In progress — bootstrap + design system + Playwright wired (F1–F4) |

---

## Quick start

### Prereqs

- **Python 3.12** (managed by [uv](https://docs.astral.sh/uv/))
- **Node 20.x** + pnpm 9.x (`corepack prepare pnpm@9.15.4 --activate`)

### Run the backend

```bash
cd /Users/btn/research_platform
uv sync                              # installs Python deps into .venv/
uv run python -m engine              # starts uvicorn on 127.0.0.1:8000
```

Smoke-check:

```bash
curl http://127.0.0.1:8000/health
# → {"status":"ok"}
curl http://127.0.0.1:8000/universe
# → {"tickers":["PTT.BK", "CPALL.BK", ...]}
```

### Run the frontend (once Plan B lands)

```bash
cd web
pnpm install
pnpm dev                             # http://127.0.0.1:3000 — proxies /api/* to the backend
```

---

## How to use it (no-code workflow)

Designed for someone who knows trading but not Python:

1. **Browse indicators** — built-ins cover MA family (SMA/EMA/WMA), Momentum (RSI/MACD/Stochastic/ROC), Volatility (Bollinger/ATR/Keltner), Volume (OBV/VWAP/MFI). Add your own as `.py` files via the in-app Monaco editor.
2. **Compose a strategy** — pick entry conditions (e.g., `SMA(close, 20) crosses_above SMA(close, 50) AND RSI(14) < 70`), exit conditions, stops, position sizing, fees, and slippage. Declare parameters as `$fast`, `$slow` so the optimizer can sweep them.
3. **Quick backtest** — see the equity curve, KPI cards (CAGR, Sharpe, Sortino, Calmar, Max DD, Win Rate, Profit Factor, Expectancy, # trades).
4. **Optimize** — pick 2–4 parameter axes, optionally enable walk-forward (rolling train/test windows), submit. Watch the heatmap fill cell-by-cell via Server-Sent Events.
5. **Explore the heatmap** — switch the displayed KPI without refetching; toggle in-sample vs out-of-sample to spot overfitting; click any cell to drill into that combo's equity curve.

---

## Architecture

```
┌────────────────────────────────────────────────────────────────┐
│  Browser — Next.js (localhost:3000)                            │
│  Strategy builder · Monaco · backtest viewer · heatmap viewer  │
└──────────────┬─────────────────────────────────────────────────┘
               │  REST + SSE
               ▼
┌────────────────────────────────────────────────────────────────┐
│  FastAPI (localhost:8000) — single uvicorn process             │
│   ├─ /universe /data /indicators /strategies                   │
│   ├─ /backtest (sync)                                          │
│   ├─ /optimize → 202 {job_id} (async)                          │
│   ├─ /jobs/{id}/stream (SSE: started / cell / done / error)    │
│   ├─ /jobs/{id}/heatmap (Parquet bytes)                        │
│   └─ /runs                                                     │
│                                                                │
│   In-process price cache  ·  ProcessPoolExecutor (N workers)   │
└──────────────┬─────────────────────────────────────────────────┘
               │
               ▼
┌────────────────────────────────────────────────────────────────┐
│  Local filesystem                                              │
│   set100.py                       ← user-provided universe     │
│   data/_yfinance_cache/           ← requests-cache (opaque)    │
│   strategies/<id>.json            ← saved strategies           │
│   indicators/<name>.py            ← Monaco-edited indicators   │
│   runs/<run_id>/                                               │
│     ├─ metadata.json              ← frozen snapshot + status   │
│     └─ heatmaps.parquet           ← long-format KPI matrix     │
└────────────────────────────────────────────────────────────────┘
```

**Key invariants**

- Single Python process owns vectorbt + the worker pool. No broker, no database.
- Prices held in RAM. `requests-cache` SQLite makes Yahoo fetches restart-cheap; no OHLCV Parquet store.
- Every persisted file is JSON or Parquet, written atomically (`.tmp` → rename) — a crash never silently corrupts state.
- Optimization workers receive prices once via the `ProcessPoolExecutor` initializer — per-combo overhead is tiny.

---

## Tech stack

**Backend**
- Python 3.12 · FastAPI · uvicorn · Pydantic v2
- vectorbt (vectorized backtest engine)
- pandas · numpy · pyarrow · numba
- yfinance + requests-cache
- pytest · mypy strict · ruff · hypothesis

**Frontend (when Plan B lands)**
- Next.js 16 (App Router) · React 19 · TypeScript strict
- Tailwind + CSS custom properties for design tokens
- Radix UI primitives (deliberately not shadcn's default look)
- TanStack Query · Zod · React Hook Form
- `@monaco-editor/react` for custom-indicator editing
- `hyparquet` for client-side Parquet decode
- `d3-scale` + hand-rolled SVG for the heatmap
- Recharts for equity curves
- Playwright + axe-core (E2E + visual regression + a11y at 320/768/1440)

---

## Scope

### In scope (v1)

- SET100 daily bars, 10+ years history (Yahoo Finance, `.BK` tickers)
- Per-symbol mode and portfolio mode (`cash_sharing=True`)
- Long-only equity
- Walk-forward with rolling train/test windows
- Grid optimization up to ~10k combos
- Look-ahead bias detector (property test)

### Out of scope (v1, by design)

- Live or paper trading — backtest + walk-forward only
- Short selling, margin, options, futures
- Intraday bars (daily only)
- Historical SET100 membership — uses current list with a survivorship-bias banner in the UI
- Multi-user / authentication — local single user
- Sandboxing user-supplied Python indicators — local single user, explicit "don't paste untrusted code" warning in the editor
- Distributed / GPU — single machine, CPU ProcessPool

---

## Repo layout

```
.
├── README.md                                ← this file
├── set100.py                                ← user-provided universe (TICKERS + SECTORS)
├── pyproject.toml                           ← uv project config + Python deps
├── scripts/check.sh                         ← backend gates: ruff + mypy + pytest
│
├── engine/                                  ← Python backend (Plan A — done)
│   ├── __main__.py                          ← `python -m engine` entry-point
│   ├── bootstrap.py                         ← workspace → FastAPI app
│   ├── config.py                            ← Settings (commission, sizing, etc.)
│   ├── universe.py                          ← imports set100.py
│   ├── data/                                ← yfinance + cache + PriceStore
│   ├── indicators/                          ← @indicator registry + 13 built-ins + user loader
│   ├── strategy/                            ← Pydantic DSL + compiler + store + look-ahead guard
│   ├── kpi.py                               ← 15 KPIs from a vectorbt Portfolio
│   ├── backtest/                            ← per-symbol + portfolio engines + aggregator
│   ├── optimizer/                           ← grid + walk-forward + JobManager + heatmap writer
│   ├── storage/                             ← Paths + atomic writes + RunIndex + snapshots
│   └── api/                                 ← FastAPI app + 8 route modules
│
├── tests/                                   ← Python tests (183 total, 91% coverage)
│   ├── conftest.py                          ← tmp_workspace + sample_prices fixtures
│   ├── unit/  integration/  property/  fixtures/
│
├── web/                                     ← Next.js frontend (Plan B — bootstrap done)
│   ├── package.json
│   ├── app/                                 ← App Router pages
│   ├── components/                          ← (added per Plan B)
│   ├── lib/                                 ← (added per Plan B)
│   └── tests/                               ← Playwright E2E + visual + a11y
│
└── docs/superpowers/
    ├── specs/2026-05-18-quant-research-platform-design.md
    ├── plans/2026-05-18-quant-research-platform-backend.md     ← Plan A (executed)
    └── plans/2026-05-19-quant-research-platform-frontend.md    ← Plan B (in progress)
```

---

## Development

### Backend gates

```bash
./scripts/check.sh                           # ruff + format + mypy strict + pytest
uv run pytest --cov=engine --cov-report=term-missing   # coverage
```

Current: **183 tests, 91% line coverage, all gates green.**

### Frontend gates (once Plan B lands)

```bash
cd web && ./scripts/check.sh                 # next lint + tsc --noEmit + prettier --check
cd web && pnpm test:e2e                      # Playwright (boots backend automatically)
```

### One-shot full check

```bash
./scripts/check.sh && (cd web && ./scripts/check.sh && pnpm test:e2e)
```

---

## Design references

- Full spec: [`docs/superpowers/specs/2026-05-18-quant-research-platform-design.md`](docs/superpowers/specs/2026-05-18-quant-research-platform-design.md)
- Backend plan (executed): [`docs/superpowers/plans/2026-05-18-quant-research-platform-backend.md`](docs/superpowers/plans/2026-05-18-quant-research-platform-backend.md)
- Frontend plan (in progress): [`docs/superpowers/plans/2026-05-19-quant-research-platform-frontend.md`](docs/superpowers/plans/2026-05-19-quant-research-platform-frontend.md)

---

## Notable design decisions (and the bugs we caught while building)

- **vectorbt + plotly < 6 pin** — vectorbt 0.26 uses `plotly.graph_objects.Heatmapgl` which plotly 6.x removed. Pinned in `pyproject.toml` with a comment explaining the constraint.
- **Cross-thread queue in JobManager** — the spec called for `asyncio.Queue + call_soon_threadsafe`, but that pattern breaks when the SSE consumer runs in a different event loop than the worker-pool producer. The implementation uses `stdlib.queue.Queue + run_in_executor` bridging instead. (Both Plan A spec and code now match.)
- **`.gitignore` anchored at root** — `data/` initially excluded `engine/data/` as well, hiding the entire data layer. Now `/data/` and `/runs/` are root-anchored.
- **Look-ahead detector** — a Pearson-correlation heuristic that compares an indicator's value at bar `t` against `close[t+1]`. A contrived `FUTURE_CLOSE` indicator in the test suite **must** trip it; any future custom indicator that secretly uses future data will also trip it.
- **Per-symbol aggregation rules are locked, not improvised** — spec §6.3 specifies mean/median for returns, median for risk-adjusted (outlier-robust), worst for drawdowns, n-trade-weighted for trade stats, sum for `n_trades`. The aggregator has tests for each rule.

---

## License

Private / unlicensed. Local research tool — do not distribute.
