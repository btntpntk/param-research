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
| **Frontend (Plan B)** | ✅ Complete — 42 tasks, 10 pages, lint + type + format clean. E2E + visual + a11y test files written; run them manually under controlled conditions (see below) |

---

## Quick start

### Prereqs

- **Python 3.12** (managed by [uv](https://docs.astral.sh/uv/))
- **Node 20.x** + pnpm 9.x (`corepack prepare pnpm@9.15.4 --activate`)
- **8 GB RAM is enough** if you use the recommended startup script (see below). Don't run `pnpm dev` and the backend simultaneously on 8 GB — the production build path keeps total memory under ~1.5 GB.

### Run it (recommended) — one script

```bash
cd /Users/btn/research_platform
uv sync && (cd web && pnpm install)  # one-time setup
./scripts/start.sh                   # production mode: backend + frontend, ~1.5 GB total
```

The script kills any stale Next/Python processes first, builds the frontend if needed, starts the backend in the background, waits for `/health`, then runs `next start` (production runtime — no compile, no HMR, light memory). Hit Ctrl-C to shut both down cleanly.

Open <http://127.0.0.1:3000>.

### Other modes

```bash
./scripts/start.sh dev      # development mode: pnpm dev + backend (heavier; only when editing code)
./scripts/start.sh build    # one-shot production build of the frontend
./scripts/start.sh kill     # kill all platform processes
```

Browser smoke check:

```bash
curl http://127.0.0.1:8000/health    # → {"status":"ok"}
curl http://127.0.0.1:8000/universe  # → {"tickers":["PTT.BK","CPALL.BK",...]}
```

---

## Pages

| Route | Purpose |
|---|---|
| `/` | Dashboard — recent runs + data freshness banner + CTAs |
| `/strategies` | Strategy list (cards, delete archives) |
| `/strategies/[id]/edit` | **Strategy Builder** — entry/exit rule editor + parameters + execution + inline quick backtest |
| `/indicators` | Built-in / Custom indicator library (tabbed) |
| `/indicators/[name]` | Monaco Python editor with template + validate-on-save |
| `/optimize/new` | Pick a strategy → declare grid axes (up to 4) → optional walk-forward → submit |
| `/jobs/[id]` | Live optimization with SSE progress bar + cancel button; auto-redirects on done |
| `/runs` | Run history (cards) |
| `/runs/[id]` | **Heatmap dashboard** — KPI/window/x-axis/y-axis dropdowns, click any cell → drill-in single-combo backtest |
| `/settings` | Data freshness + manual SET100 refresh + backend URL info |

---

## How to use it (no-code workflow)

Designed for someone who knows trading but not Python:

1. **Browse indicators** — built-ins cover MA family (SMA/EMA/WMA), Momentum (RSI/MACD/Stochastic/ROC), Volatility (Bollinger/ATR/Keltner), Volume (OBV/VWAP/MFI). Add your own `.py` files via the in-app Monaco editor.
2. **Compose a strategy** — pick entry conditions (e.g., `SMA(close, 20) crosses_above SMA(close, 50) AND RSI(14) < 70`), exit conditions, stops, position sizing, fees, slippage. Declare parameters as `$fast`, `$slow` so the optimizer can sweep them.
3. **Quick backtest** — KPI cards (CAGR, Sharpe, Sortino, Calmar, Max DD, Win Rate, Profit Factor, Expectancy, # trades) + equity curve, inline on the strategy edit page.
4. **Optimize** — pick 2–4 parameter axes, optionally enable walk-forward (rolling train/test windows), submit. Watch the heatmap fill cell-by-cell via Server-Sent Events.
5. **Explore the heatmap** — switch the displayed KPI without refetching (re-renders from already-loaded data); toggle in-sample vs out-of-sample to spot overfitting; click any cell to drill into that combo's equity curve.

---

## Architecture

```
┌────────────────────────────────────────────────────────────────┐
│  Browser (localhost:3000) — Next.js 16 App Router              │
│  Strategy builder · Monaco · backtest viewer · heatmap viewer  │
│  TanStack Query · Radix UI · Tailwind v4                       │
└──────────────┬─────────────────────────────────────────────────┘
               │  REST + SSE  (proxied /api/* → 127.0.0.1:8000)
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
- Frontend never refetches heatmap data when you switch KPIs — the entire long-format Parquet is decoded client-side via `hyparquet` and all 12 KPIs are toggled from the same in-memory frame.

---

## Tech stack

**Backend**
- Python 3.12 · FastAPI · uvicorn · Pydantic v2
- vectorbt (vectorized backtest engine, pinned with `plotly<6`)
- pandas · numpy · pyarrow · numba
- yfinance + requests-cache
- pytest · mypy strict · ruff · hypothesis

**Frontend**
- Next.js 16 (App Router, typed routes) · React 19 · TypeScript strict
- **Webpack** for dev/build (opted out of Turbopack via `--webpack` — Turbopack's per-loader subprocess pool blows up on 8 GB machines)
- Tailwind v4 (CSS variables in `@theme inline { ... }`)
- Radix UI primitives (Select, Dialog, Dropdown, Tabs, Toast — deliberately not shadcn's default look)
- TanStack Query 5 · Zod 3 · React Hook Form 7
- `@monaco-editor/react` lazy-loaded via `next/dynamic` so it stays out of the initial chunk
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
├── scripts/
│   ├── start.sh                             ← prod | dev | build | kill  (8 GB-friendly launcher)
│   └── check.sh                             ← backend gates: ruff + mypy + pytest
│
├── engine/                                  ← Python backend (Plan A)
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
│
├── web/                                     ← Next.js frontend (Plan B)
│   ├── package.json
│   ├── playwright.config.ts                 ← boots backend + frontend together
│   ├── scripts/check.sh                     ← frontend gates: lint + tsc + prettier
│   ├── app/                                 ← App Router pages (10 routes)
│   ├── components/
│   │   ├── ui/                              ← Button, Input, Select, Dialog, Dropdown, Tabs, Card, Banner, Toast
│   │   ├── nav/TopNav.tsx
│   │   ├── strategy-builder/                ← ExpressionPicker, OperatorSelect, ConditionRow, RuleList, ParameterList, ExecutionPanel
│   │   ├── backtest/                        ← KpiCards, EquityChart, BacktestForm
│   │   ├── optimizer/                       ← GridAxisInput, OptimizerForm, LiveJobProgress
│   │   ├── heatmap/                         ← HeatmapGrid (SVG), HeatmapViewer, CellDrawer
│   │   └── indicators/                      ← IndicatorTable, MonacoEditor
│   ├── lib/
│   │   ├── api/                             ← typed client, Zod schemas, 7 resource modules, heatmap parquet decode
│   │   ├── hooks/                           ← TanStack Query hooks + useJobStream (SSE) + useHeatmap
│   │   ├── strategy/                        ← builder-state.ts + compile-to-json.ts
│   │   └── design/                          ← colormaps.ts, tokens.ts
│   └── tests/
│       ├── e2e/                             ← golden-path / monaco / optimize-flow
│       └── visual/                          ← a11y (axe) + screens (snapshots at 320/768/1440)
│
└── docs/superpowers/
    ├── specs/2026-05-18-quant-research-platform-design.md
    ├── plans/2026-05-18-quant-research-platform-backend.md     ← Plan A (executed)
    └── plans/2026-05-19-quant-research-platform-frontend.md    ← Plan B (executed)
```

---

## Development

### Backend gates

```bash
./scripts/check.sh                                  # ruff + format + mypy strict + pytest
uv run pytest --cov=engine --cov-report=term-missing
```

Current: **183 tests, 91% line coverage, all gates green.**

### Frontend gates

```bash
cd web && ./scripts/check.sh                        # next lint + tsc --noEmit + prettier --check
```

All green. No bundle size budget enforcement yet.

### E2E + visual + a11y (run manually — see safety note)

**Important on 8 GB machines:** running `pnpm test:e2e` spawns the FastAPI backend + Next.js dev server + Chromium + Monaco. Close non-essential apps first (VS Code, Notion, etc.) and shut down the platform if it's running.

```bash
./scripts/start.sh kill          # clear any platform processes first
cd web

# First run records baselines for screens.spec.ts
pnpm test:e2e tests/visual --update-snapshots

# Then run everything (or one suite at a time on low-RAM machines)
pnpm test:e2e tests/e2e/golden-path.spec.ts
pnpm test:e2e tests/e2e/monaco.spec.ts
pnpm test:e2e tests/e2e/optimize-flow.spec.ts
pnpm test:e2e tests/visual/a11y.spec.ts
pnpm test:e2e tests/visual/screens.spec.ts
```

Playwright's `webServer` config owns the lifecycle of both servers and shuts them down on exit.

---

## Troubleshooting

### Mac freezes / lag during `pnpm dev`

You're swap-thrashing. The platform is designed for production mode on 8 GB. Use:

```bash
./scripts/start.sh kill          # clear leaks
./scripts/start.sh               # prod mode — ~1.5 GB total
```

`pnpm dev` is only for when you're actively editing TSX. Don't leave it running while you use the app.

### `FATAL: An unexpected Turbopack error occurred. ... Resource temporarily unavailable (os error 35)`

EAGAIN — your user process table is full of zombies from a previous crashed Next/Node session. Fix:

```bash
./scripts/start.sh kill
ps -u "$USER" | wc -l            # if > 600, you still have zombies
# if zombies remain, log out and back in (process table is per-session)
```

The platform's `pnpm dev` already opts out of Turbopack (`--webpack`), so this should only happen if you manually invoke `next dev --turbopack`. Don't.

### "Persisting failed: Another write batch or compaction is already active"

Same root cause as above — your machine is so resource-starved that even unrelated processes can't acquire locks. Run `./scripts/start.sh kill` and free memory before retrying.

### `corepack` rejects pnpm with signature errors

The corepack bundled with Node 20.13 has outdated pnpm signing keys. Install pnpm directly instead:

```bash
corepack prepare pnpm@9.15.4 --activate
```

This pins to pnpm 9.x — pnpm 11+ requires Node 22 which we don't use.

### Backend imports fail after `uv sync`

Verify the plotly pin landed:

```bash
uv pip list | grep -i plotly     # should show plotly < 6
```

vectorbt 0.26 needs plotly < 6 (uses removed `Heatmapgl` API). `pyproject.toml` pins it.

---

## Design references

- Full spec: [`docs/superpowers/specs/2026-05-18-quant-research-platform-design.md`](docs/superpowers/specs/2026-05-18-quant-research-platform-design.md)
- Backend plan: [`docs/superpowers/plans/2026-05-18-quant-research-platform-backend.md`](docs/superpowers/plans/2026-05-18-quant-research-platform-backend.md) — 56 tasks across 11 themes
- Frontend plan: [`docs/superpowers/plans/2026-05-19-quant-research-platform-frontend.md`](docs/superpowers/plans/2026-05-19-quant-research-platform-frontend.md) — 42 tasks across 12 themes

---

## Notable design decisions (and the bugs caught while building)

### Backend (Plan A)

- **vectorbt + plotly < 6 pin** — vectorbt 0.26 uses `plotly.graph_objects.Heatmapgl`, which plotly 6.x removed. Pinned in `pyproject.toml` with a comment explaining the constraint.
- **Cross-thread queue in JobManager** — the spec originally called for `asyncio.Queue + call_soon_threadsafe`, but that pattern breaks when the SSE consumer runs in a different event loop than the worker-pool producer. The implementation uses `stdlib.queue.Queue + run_in_executor` bridging instead.
- **`.gitignore` anchored at root** — initial pattern `data/` excluded `engine/data/` too, hiding the entire data layer. Now `/data/` and `/runs/` are root-anchored.
- **Look-ahead detector** — a Pearson-correlation heuristic that compares an indicator's value at bar `t` against `close[t+1]`. A contrived `FUTURE_CLOSE` indicator in the test suite **must** trip it; any future custom indicator that secretly uses future data will also trip it.
- **Per-symbol aggregation rules are locked, not improvised** — spec §6.3 specifies mean/median for returns, median for risk-adjusted (outlier-robust), worst for drawdowns, n-trade-weighted for trade stats, sum for `n_trades`. The aggregator has tests for each rule.

### Frontend (Plan B)

- **Next 16, not 15** — `create-next-app@latest` resolved to 16 mid-execution. All planned APIs (App Router, typed routes, `rewrites()`) work identically; only `experimental.typedRoutes` graduated to top-level `typedRoutes`.
- **Tailwind v4** — uses CSS variables in `@theme inline { ... }` rather than a v3-style JS config. Design tokens live primarily in `app/globals.css`.
- **Strict ESLint blocks `useEffect → setState`** — the `react-hooks/set-state-in-effect` rule forced two notable refactors:
  - Strategy edit page (F20) — switched from `useEffect`-seeded state to a **derived-state overlay** (server data + local edit overrides merged at render time). Cleaner than the original spec.
  - CellDrawer (F34) — switched from `useMutation` + `useEffect` to `useQuery` with `enabled: open && !!params`. Sidesteps both ESLint and the re-fire-on-reopen subtlety.
- **`window` state collision** — `HeatmapViewer` had a `window` state variable shadowing the browser global. Renamed to `win`.
- **Dev-server-per-task = memory blowup** — first attempt at Plan B execution crashed the machine twice from stacked Next.js / Turbopack / Monaco compilations on top of the running backend. Plan B was completed under strict rules: no `pnpm dev`, no `pnpm test:e2e`, only `pnpm exec tsc --noEmit` + `./scripts/check.sh` between tasks. E2E test files written but execution deferred to the user.
- **Turbopack panics with `os error 35` on 8 GB Macs** — Next 16 ships Turbopack as the default bundler, and it spawns one Node child per PostCSS loader invocation. With leftover zombie processes from a prior crashed session, the kernel returns EAGAIN ("resource temporarily unavailable") and Turbopack panics on `globals.css`. Permanent fix: `pnpm dev --webpack` (Webpack uses one persistent worker pool) plus `NODE_OPTIONS='--max-old-space-size=3072'` to cap heap. Codified in `web/package.json` and `scripts/start.sh`.
- **Monaco is lazy-loaded via `next/dynamic`** — `@monaco-editor/react` is ~5 MB minified plus language workers. Importing it directly puts it in every page's initial JS chunk. Now it's `dynamic(() => import("@monaco-editor/react"), { ssr: false, loading: ... })` so it only loads when the user actually navigates to `/indicators/[name]`. Smaller dashboard payload + dramatically lower peak dev compile memory.
- **Heatmap is hand-rolled SVG, not a chart library** — `HeatmapGrid` is ~120 lines of plain SVG with `d3-scale` for color interpolation. Total control over click-to-drill, KPI dropdown live re-render, and cell tooltips, without pulling in a multi-MB chart lib.

---

## License

Private / unlicensed. Local research tool — do not distribute.
