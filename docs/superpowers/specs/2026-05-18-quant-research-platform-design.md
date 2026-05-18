# Quant Research Platform — Design Spec

**Date:** 2026-05-18
**Status:** Approved for planning (pending user review of this document)
**Owner:** btn

---

## 1. Goal

A local, single-user research platform for the Stock Exchange of Thailand SET100 universe that lets a non-coder:

1. **Create buy/sell signals** by composing IF/THEN rules from a fixed indicator library (and optional custom Python indicators).
2. **Backtest** those signals either per-symbol-aggregated or as a single shared-capital portfolio.
3. **Optimize indicator parameters** by sweeping a grid (up to 3–4 parameters, ~10k combos) and viewing results as **interactive KPI heatmaps** with walk-forward (in-sample / out-of-sample) breakdowns.

Architectural emphasis: **fast** — single-machine, vectorized engine, real concurrency, live UI feedback as results arrive.

---

## 2. Scope decisions (locked)

| Area | Decision |
|---|---|
| Universe | SET100 (top 100 Thai equities), sourced from user-provided `set100.py` |
| Frequency | Daily bars, 10+ years history |
| Data source | Yahoo Finance via `yfinance` (`*.BK` tickers) |
| Signal DSL | IF/THEN rule list (entry rules + exit rules), AND/OR groups |
| Backtest modes | **Both** — per-symbol aggregation **and** portfolio with shared capital |
| Optimizer dims | Up to 3–4 declared parameters → multiple heatmaps (axes pick + facets) |
| Optimizer scale target | ~10k combos in < 90 s (per-symbol, no WF) on an 8-core laptop |
| Deployment | Local, single user |
| Backend engine | Python + **vectorbt**, wrapped behind a custom IF/THEN DSL |
| API server | FastAPI (single uvicorn process) |
| Frontend | Next.js (App Router) + Monaco editor for custom indicators |
| KPIs | CAGR, Total Return, Annualized Return, Sharpe, Sortino, Calmar, Max DD, Avg DD, DD Duration, Win Rate, Profit Factor, Avg Win, Avg Loss, Expectancy, # trades |
| Indicators v1 | MA family (SMA/EMA/WMA), Momentum (RSI/MACD/Stochastic/ROC), Volatility (Bollinger/ATR/Keltner), Volume (OBV/VWAP/MFI) |
| Execution realism | Commission %, slippage bps, next-bar-open fill, sizing (`fixed_cash` \| `pct_equity` \| `vol_target`) |
| Trading mode | Backtest + walk-forward only. **No live or paper trading.** |
| Storage | Plain files. JSON for metadata, Parquet for run arrays. **No DB.** **No on-disk OHLCV store** — prices held in process RAM, with `requests-cache` SQLite as the HTTP cache. |
| Custom indicators | In-app Monaco editor writing `./indicators/*.py`. **No sandbox** (local single user); explicit "don't paste untrusted code" warning. |
| Walk-forward | Yes, v1 — rolling train/test windows with configurable train/test years and step. |
| Save depth | Heatmap matrices only (lightweight). Per-cell drill-in re-runs the single combo (~1 s). |
| Run folder | `runs/<run_id>/` — one folder per run. |

---

## 3. System architecture

### 3.1 Component map

```
┌───────────────────────────────────────────────────────────────────┐
│  Browser (localhost:3000) — Next.js                               │
│   ├─ Strategy Builder (rule list UI, dropdowns + AND/OR groups)   │
│   ├─ Indicator Editor (Monaco)                                    │
│   ├─ Backtest Runner & Equity Chart                               │
│   ├─ Optimizer Setup + Heatmap Viewer (KPI dropdown, WF toggle)   │
│   └─ Run History browser                                          │
└──────────────┬────────────────────────────────────────────────────┘
               │  REST + SSE (localhost:8000)
               ▼
┌───────────────────────────────────────────────────────────────────┐
│  FastAPI (single uvicorn process)                                 │
│   ├─ /universe, /data/*                                           │
│   ├─ /strategies, /indicators                                     │
│   ├─ /backtest        (sync)                                      │
│   ├─ /optimize        (async → job_id)                            │
│   ├─ /jobs, /jobs/{id}/stream  (SSE)                              │
│   ├─ /runs                                                        │
│   │                                                               │
│   ├─ In-process price cache: {ticker: DataFrame}                  │
│   └─ ProcessPoolExecutor(N=cpu_count())                           │
│         └─ workers run vectorbt simulations in parallel           │
└──────────────┬────────────────────────────────────────────────────┘
               │
               ▼
┌───────────────────────────────────────────────────────────────────┐
│  Local filesystem                                                 │
│   set100.py                          ← user-provided universe     │
│   data/_yfinance_cache/cache.sqlite  ← requests-cache (opaque)    │
│   strategies/<name>.json             ← rule lists                 │
│   indicators/<name>.py               ← Monaco-edited scripts      │
│   runs/<run_id>/                                                  │
│     ├─ metadata.json                                              │
│     ├─ heatmaps.parquet              ← KPI matrices (long-format) │
│     └─ errors.jsonl                                               │
└───────────────────────────────────────────────────────────────────┘
```

### 3.2 Key invariants

- One Python process owns vectorbt + the worker pool. No external broker, no DB.
- Time-series data lives in Parquet **when persisted**, in NumPy/pandas in memory.
- Metadata is JSON (human-readable, diffable in git).
- The Next.js dev server only talks REST/SSE — no shared filesystem with the engine.
- Atomic writes (`.tmp` → rename) on every JSON/Parquet write.

### 3.3 Concurrency model (the "make it fast" core)

**Approach C** from brainstorming: FastAPI + `ProcessPoolExecutor` + SSE. Chosen because:

- Real parallelism (bypasses Python GIL) without an external broker.
- Single process to run — fits "local single user".
- SSE gives live cell-by-cell heatmap fill in the browser.
- Recoverable: per-run folder + atomic writes mean a crash never silently corrupts state.

**Worker initialization** is the single most important perf detail: each worker, on spawn, receives the full price DataFrames dict and the frozen strategy snapshot via the `ProcessPoolExecutor` initializer. Subsequent combos sent to that worker carry only `(combo_id, params_dict)` — no per-combo pickling of prices or strategy text.

---

## 4. Signal DSL

### 4.1 Strategy document shape

A `Strategy` is a typed JSON document with these fields:

- `name`, `description`
- `universe`: list of tickers, or `"SET100"` to defer to `set100.py`
- `entry_rules`, `exit_rules`: `Condition` trees
- `execution`: `{commission_pct, slippage_bps, fill: "next_open", sizing: {...}}`
- `parameters`: declared parameters (name, type, default, range) that the optimizer can sweep

A `Condition` is:

- **Comparison** — `{lhs: Expression, op: <op>, rhs: Expression}` with `op ∈ {>, <, >=, <=, ==, crosses_above, crosses_below}`
- **Group** — `{op: "AND" | "OR", conditions: [Condition, …]}`
- **Built-in exit** — e.g., `{type: "stop_loss", pct: -5}` (only valid inside `exit_rules`)

An `Expression` is:

- A constant (`70`, `0.5`)
- A field reference (`"close"`, `"open"`, `"volume"`)
- An indicator call (`{fn: "MA", args: ["close", "$fast"]}`) — args may be field names, constants, or parameter placeholders prefixed with `$`

### 4.2 Example strategy JSON

```json
{
  "name": "MA Cross with RSI filter",
  "universe": "SET100",
  "parameters": [
    {"name": "fast", "type": "int", "default": 20, "range": [5, 50, 1]},
    {"name": "slow", "type": "int", "default": 50, "range": [20, 200, 5]}
  ],
  "entry_rules": {
    "op": "AND",
    "conditions": [
      {"lhs": {"fn":"MA","args":["close","$fast"]},
       "op":  "crosses_above",
       "rhs": {"fn":"MA","args":["close","$slow"]}},
      {"lhs": {"fn":"RSI","args":["close",14]}, "op":"<", "rhs": 70}
    ]
  },
  "exit_rules": {
    "op": "OR",
    "conditions": [
      {"lhs": {"fn":"MA","args":["close","$fast"]},
       "op":  "crosses_below",
       "rhs": {"fn":"MA","args":["close","$slow"]}},
      {"type":"stop_loss", "pct": -5}
    ]
  },
  "execution": {
    "commission_pct": 0.15,
    "slippage_bps": 5,
    "fill": "next_open",
    "sizing": {"type":"pct_equity", "value": 10}
  }
}
```

### 4.3 Compile pipeline

```
Strategy JSON
      │
      ▼  RuleCompiler.compile(strategy, params) -> CompiledStrategy
      │     (pure function, returns Result, never raises for user input)
      ▼
Per-ticker boolean arrays: entries[t,n], exits[t,n]
      │
      ▼  vectorbt.Portfolio.from_signals(prices, entries, exits, …)
```

The compiler walks the rule tree, resolves indicator calls via the registry, evaluates expressions on NumPy arrays, and emits entry/exit boolean matrices. For grid optimization, vectorbt's `IndicatorFactory` is used so identical indicator calls across grid cells are computed once.

### 4.4 Compile-time errors (returned as `Result.Err`, surfaced as HTTP 400)

- Unknown indicator name
- Wrong number / type of arguments to an indicator
- Reference to an undeclared parameter (`$foo` not in `parameters`)
- Operator applied to incompatible types (e.g., `crosses_above` on a constant)

NaN propagation in indicator output is **not** a compile error — it's surfaced in the run summary.

---

## 5. Indicator registry

### 5.1 Decorator contract (built-in and custom share this)

```python
@indicator(
    name="RSI",
    category="momentum",
    inputs=[("series", "price")],
    params=[("period", "int", 14, (2, 200))],
    outputs=["rsi"],
)
def rsi(series: np.ndarray, period: int = 14) -> np.ndarray:
    ...
```

The decorator:

1. Registers metadata so the UI dropdown can render the right parameter inputs.
2. Wraps the function as a vectorbt `IndicatorFactory` so it auto-vectorizes across ticker × parameter grids.
3. Caches output by `(input_hash, params_hash)` **within a single optimization run** — reused for identical indicator calls across grid cells in the same worker process.

### 5.2 Built-in indicators (v1)

| Category | Indicators |
|---|---|
| Moving average | SMA, EMA, WMA |
| Momentum | RSI, MACD, Stochastic, ROC |
| Volatility | Bollinger Bands, ATR, Keltner |
| Volume | OBV, VWAP, MFI |

All live in `engine/indicators/builtin/`, implemented via TA-Lib / vectorbt where available, hand-rolled otherwise.

### 5.3 Custom indicators (Monaco editor flow)

1. UI → **Indicators** tab → **+ New Indicator**.
2. Monaco opens with a template (decorator + function stub).
3. Save → writes `./indicators/<snake_name>.py`.
4. Backend `POST /indicators/{name}` → import module, validate the decorator ran exactly once, check signature against declared params, run smoke test on the last 100 days of one ticker.
5. On success: indicator appears in the strategy builder dropdown.

### 5.4 Validation gates (pre-registration)

- Module import must succeed (no syntax error, no import-time exception).
- Function returns `np.ndarray` of the same length as input.
- Output is not entirely NaN.
- Smoke benchmark on `(250k bars × default params)` completes in < 2 s, else flagged "slow — optimization may be expensive" (warn, not block).

### 5.5 Security stance

User code runs in-process, **no sandbox**. The deployment is local single-user; the Monaco editor displays a persistent warning: *"This code runs as you, in your Python interpreter — don't paste code you don't trust."* If/when this platform ever goes multi-user, sandboxing becomes a hard gate (out of scope for v1).

---

## 6. Backtest engine

### 6.1 Per-symbol mode (independent, parallel)

For each ticker:

1. Pull the in-memory price DataFrame.
2. Compile rules → `entries[n]`, `exits[n]`.
3. Run `vbt.Portfolio.from_signals(price, entries, exits, init_cash=100_000, fees=…, slippage=…, freq="1D")`.
4. Extract KPIs.

Aggregation = `DataFrame` of per-ticker KPIs. Aggregate KPIs are computed from this table, **not** from a merged equity curve. Aggregation function per KPI category (locked):

| KPI category | Aggregation across tickers |
|---|---|
| Returns (CAGR, Total Return, Annualized Return) | **mean** and **median** (both shown) |
| Risk-adjusted (Sharpe, Sortino, Calmar) | **median** (robust to outliers) |
| Drawdown (Max DD, Avg DD, DD Duration) | **worst** (max of Max DD, max of duration) |
| Trade stats (Win Rate, Profit Factor, Avg W/L, Expectancy) | **mean** weighted by # trades |
| # trades | **sum** |

For optimizer's "metric for selection", the user-chosen KPI uses the aggregation rule above.

### 6.2 Portfolio mode (shared capital)

Same compiled signals, but one `from_signals(..., cash_sharing=True)` call. Defaults:

- `init_cash` = 1,000,000 THB
- `max_positions` = 10 — when more signals fire than slots are free, rank by configurable signal-strength rule (default: most-recent crossing); excess signals are dropped.
- Long-only. No margin, no shorting.

### 6.3 Shared KPI module

A single `engine/kpi.py` computes all 12 KPIs from a vectorbt `Portfolio` object using:

- Annualization constant `252`
- Risk-free rate from config (default `0.0`)

Centralization is intentional: every screen that shows a KPI gets the same number.

### 6.4 Execution realism — anti-cheat invariants (tested)

1. **No look-ahead** — signal for bar `N` may only see data up to bar `N-1`. A contrived "future-peeking" rule in the test suite MUST be detected by the engine's assertion harness.
2. **Next-bar-open fill** — entries/exits shifted by 1, executed at next bar's open via `from_signals(..., price="open")`.
3. **Survivorship bias** — SET100 membership is the **current** list across all history. The UI surfaces a banner: *"Universe uses current SET100, may overstate returns."*

### 6.5 Backtest response shape

```json
{
  "kpis": { "sharpe": 1.42, "max_dd": -0.18, ... },
  "equity_curve_url": "/runs/bt_2026-05-18_001/equity_curve.parquet",
  "trades_url":       "/runs/bt_2026-05-18_001/trades.parquet",
  "per_symbol":       { "PTT.BK": {kpis}, ... }   // Mode A only
}
```

Equity curve and trades served as Parquet (binary); the browser already loads `parquet-wasm` for heatmaps.

---

## 7. Optimizer

### 7.1 Submit

```
POST /optimize
{
  "strategy_id": "ma-cross-rsi",
  "mode": "per_symbol" | "portfolio",
  "param_grid": {
    "fast": {"start": 5, "stop": 50, "step": 1},
    "slow": {"start": 20, "stop": 200, "step": 5}
  },
  "walk_forward": {
    "enabled": true,
    "train_years": 3,
    "test_years": 1,
    "step_months": 6
  },
  "metric_for_selection": "sharpe"
}
→ 202  { "job_id": "opt_2026-05-18_001" }
```

Validation: total combos ≤ 50,000 (hard cap), declared parameters ≤ 4.

### 7.2 Execution

```
        JobManager.submit
              │
              ├─ runs/<id>/metadata.json (status=queued)
              ▼
        ProcessPoolExecutor(N = cpu_count())
              │  (workers initialized once with prices + strategy snapshot)
              ▼
         workers → multiprocessing.Queue → SSE forwarder coroutine
                                            │
                                            ├─ batched append to heatmaps.parquet (every ~50 cells)
                                            └─ stream cells to GET /jobs/{id}/stream
```

Each worker, per combo: substitute params → compile → `from_signals` → KPI dict → enqueue.

### 7.3 Walk-forward overlay

When enabled, each combo runs K backtests (one per (train, test) window). Worker output:

```json
{
  "combo_id": 147,
  "params": {"fast": 12, "slow": 60},
  "kpis_full":   {...},
  "kpis_train":  [{window_id, kpis}, ...],
  "kpis_test":   [{window_id, kpis}, ...],
  "is_oos_avg":  {sharpe: 1.1, ...}
}
```

Heatmap viewer gets a second dropdown: "full / in-sample / out-of-sample" — large IS↔OOS gap visualizes overfitting.

### 7.4 Heatmap storage (`runs/<id>/heatmaps.parquet`)

Long-format schema:

| column | type |
|---|---|
| `combo_id` | int |
| `param_<name>` | param's native type (one column per declared param) |
| `kpi_<name>` | float (one column per KPI) |
| `window` | string (`full` \| `train_<i>` \| `test_<i>`) |

Long-format chosen so adding a KPI never requires migration; file stays ~1–5 MB for 10k × 4 windows × 12 KPIs.

### 7.5 SSE events

- `started` — `{total_combos, n_workers}`
- `cell` — `{combo_id, params, kpis}` (fills heatmap live)
- `progress` — `{done, total, eta_seconds}` (coalesced ~1/s)
- `done` — `{run_dir, summary_kpis}`
- `error` — `{combo_id?, message}` — per-cell failures are isolated; job continues, bad cell shows NaN in heatmap with hover tooltip.

### 7.6 Cancel & recovery

- `DELETE /jobs/{id}` → status `cancelling`, `.cancel()` pending futures, partial heatmap preserved.
- On server restart: jobs left `running` are relabeled `interrupted`; not auto-resumed in v1; partial heatmaps remain openable.

### 7.7 Performance budget (8-core laptop)

| Scenario | Target |
|---|---|
| Single backtest, per-symbol, SET100, 10y | < 0.5 s |
| Single backtest, portfolio, SET100, 10y | < 1.5 s |
| 1k-combo optimization, per-symbol, no WF | < 10 s |
| 10k-combo optimization, per-symbol, no WF | < 90 s |
| 10k-combo optimization, portfolio, with WF (4 windows) | < 8 min |

Hot-path tactics: worker-init shared prices, vectorbt `IndicatorFactory.run_combs`, Numba-accelerated KPI module, indicator caching within a worker process.

---

## 8. Storage layout

### 8.1 Folder structure

```
research_platform/
├── set100.py                          # user-provided universe
│
├── data/
│   └── _yfinance_cache/cache.sqlite   # requests-cache, opaque
│
├── strategies/
│   ├── <kebab-id>.json
│   └── _archive/                      # soft-deleted strategies
│
├── indicators/
│   ├── <snake_name>.py                # Monaco-edited custom indicators
│   └── __pycache__/                   # gitignored
│
├── runs/
│   ├── bt_2026-05-18_001/
│   │   ├── metadata.json
│   │   ├── equity_curve.parquet
│   │   ├── trades.parquet
│   │   └── kpis.json
│   ├── opt_2026-05-18_001/
│   │   ├── metadata.json
│   │   ├── heatmaps.parquet
│   │   └── errors.jsonl
│   └── _index.json                    # cached run catalog (rebuildable)
│
├── engine/                            # backend Python package
├── web/                               # Next.js app
└── config.json                        # global settings
```

### 8.2 `set100.py` contract

The user-provided module must expose:

```python
TICKERS: list[str]                     # e.g. ["PTT.BK", "CPALL.BK", ...]
SECTORS: dict[str, str] | None = None  # optional, ticker → sector name
```

The backend imports this module at startup. Reload via `POST /universe/reload`.

### 8.3 Data fetching (no OHLCV persistence)

- yfinance is wired through a `requests-cache` session writing to `data/_yfinance_cache/cache.sqlite`. The HTTP cache survives restarts; we never write our own Parquet.
- In-process `PRICES: dict[str, pd.DataFrame]` is the runtime store, populated lazily on first access (`POST /data/refresh` to force).
- Workers receive `PRICES` once via `ProcessPoolExecutor` initializer.
- `data_snapshot_hash` (stored in run metadata) hashes the in-memory DataFrames at submit time for reproducibility.

### 8.4 `metadata.json` (optimization run example)

```json
{
  "id": "opt_2026-05-18_001",
  "type": "optimization",
  "created_at": "2026-05-18T10:42:11+07:00",
  "status": "completed",
  "duration_seconds": 87.4,
  "strategy_snapshot": { /* full Strategy DSL, frozen at submit */ },
  "param_grid": { /* echoed */ },
  "walk_forward": { /* echoed */ },
  "universe_snapshot": ["PTT.BK", "CPALL.BK", ...],
  "data_snapshot_hash": "sha256:...",
  "engine_version": "0.1.0",
  "totals": { "combos": 1702, "completed": 1700, "failed": 2 },
  "summary": {
    "best_combo": { "params": {...}, "kpis": {...} },
    "metric_used_for_best": "sharpe_oos"
  }
}
```

Two load-bearing fields:

- `strategy_snapshot` — frozen copy; editing the strategy later does **not** retroactively change what was run.
- `data_snapshot_hash` — if the user later re-downloads, old runs still know which data they were against.

### 8.5 Atomic writes

Every JSON/Parquet write goes `path.tmp` → `os.rename(path.tmp, path)`. POSIX rename is atomic on the same filesystem. Truncated writes leave the previous good file in place.

### 8.6 Backup & portability

`tar czf snapshot.tar.gz research_platform/` is a full backup. `git init` at the root gives free version history for `strategies/` and `indicators/` (gitignore `data/`, `runs/`, `__pycache__/`).

---

## 9. API surface

### 9.1 REST + SSE endpoints

| Method & path | Purpose | Sync/Async |
|---|---|---|
| `GET  /universe` | Return tickers from `set100.py` | sync |
| `POST /universe/reload` | Re-import `set100.py` | sync |
| `POST /data/refresh` | Force re-fetch all tickers, repopulate in-memory cache | sync (~30–60 s cold) |
| `GET  /data/status` | Last-fetched timestamps per ticker, cache hit rate | sync |
| `GET  /indicators` | List all (built-in + user) + metadata | sync |
| `GET  /indicators/{name}` | Source (user) or signature (built-in) | sync |
| `POST /indicators/{name}` | Save user indicator code → validate → register | sync (~2 s with smoke test) |
| `DELETE /indicators/{name}` | Remove user indicator | sync |
| `GET  /strategies` | List saved strategies | sync |
| `GET  /strategies/{id}` | Load strategy JSON | sync |
| `PUT  /strategies/{id}` | Save/update (validated) | sync |
| `DELETE /strategies/{id}` | Soft-delete to `_archive/` | sync |
| `POST /backtest` | One backtest with explicit params | sync (~0.5–1.5 s) |
| `POST /optimize` | Submit grid → `job_id` | async |
| `GET  /jobs` | List jobs | sync |
| `GET  /jobs/{id}` | Job metadata + summary | sync |
| `GET  /jobs/{id}/stream` | **SSE** live events | streaming |
| `GET  /jobs/{id}/heatmap` | Final heatmap Parquet (binary) | sync |
| `DELETE /jobs/{id}` | Cancel running or delete completed | sync |
| `GET  /runs` | List runs from `runs/_index.json` | sync |
| `GET  /runs/{id}` | Run metadata + summary | sync |

Conventions: JSON in/out except binary Parquet endpoints. Errors are `{error: {code, message, details?}}`. SSE follows standard `event:`/`data:` JSON-per-line format.

---

## 10. Frontend page map (Next.js, App Router)

```
/                       Dashboard
                        - last 5 runs (cards)
                        - "+ New Backtest" / "+ New Optimization" CTAs
                        - SET100 data freshness banner

/strategies             Strategy list (cards, new/duplicate/archive)

/strategies/[id]/edit   Strategy Builder ← core UX
                        - Universe picker (single | basket | SET100)
                        - Entry/Exit rule editor (LHS | op | RHS, AND/OR groups)
                        - Parameters panel (declare $name, default, range)
                        - Execution settings (commission, slippage, sizing)
                        - "Quick Backtest" → /backtest, inline equity chart
                        - "Optimize" → /optimize/new modal

/indicators             Library, tabs: Built-in | Custom; "+ New" opens editor

/indicators/[name]      Full-page Monaco editor with validation panel

/optimize/new           Optimizer setup
                        - pick strategy, declare grid per param
                        - mode toggle (per-symbol/portfolio)
                        - walk-forward toggle (train/test years, step)
                        - KPI for selection
                        → POST /optimize → redirect to /jobs/{id}

/jobs/[id]              Live job view
                        - progress bar (SSE)
                        - heatmap fills cell-by-cell
                        - cancel button
                        - on done: open run viewer

/runs                   Run history (filter by type/date/strategy)

/runs/[id]              Run viewer (heatmap dashboard)
                        - axes: pick 2 of declared params
                        - facets: remaining params (small-multiples grid)
                        - KPI dropdown: re-renders from already-loaded data
                        - window dropdown: full / in-sample / out-of-sample
                        - best-combo summary card
                        - click cell → "Run this combo" → equity drawer
                        - strategy snapshot viewer (read-only JSON)

/settings               Global config (commission default, slippage default, refresh interval)
```

**Load-bearing UX choices:**

- KPI dropdown re-renders from already-loaded data — switching never refetches.
- Click-cell-to-drill issues `POST /backtest` for that single combo (~1 s); avoids storing per-cell equity curves.
- Strategy edits do not invalidate old runs; run viewer surfaces "snapshot is N edits behind current".

---

## 11. Error handling

### 11.1 HTTP layer

Global handler maps known errors:

- `ValidationError` (Pydantic) → `400`
- `StrategyCompileError` → `400` with offending node in `details`
- `IndicatorRegistrationError` → `400`
- `NotFoundError` → `404`
- `JobNotCancellableError` → `409`
- Anything else → `500` with a stable `error_id` logged server-side

Tracebacks never reach the client; they go to server logs with the request path and `error_id`.

### 11.2 Engine layer

- Rule compiler returns `Result[CompiledStrategy, list[CompileError]]` — pure function, never raises for user input.
- Per-combo indicator/computation errors in the optimizer are caught, emitted as `error` SSE events, and appended to `runs/<id>/errors.jsonl`. **One bad cell never kills the job.**
- vectorbt simulations with no trades produce `NaN`/`0` KPIs — not errors. Heatmap renders blank cell.

### 11.3 Data layer

- Yahoo fetch failure → fall back to `requests-cache`. If both fail → `{error: {code: "DATA_UNAVAILABLE", details: {ticker}}}`. Optimizer treats it as a per-ticker skip with warning, not job failure.
- Stale-data warning when any ticker's last bar is older than `now - 7 days` on a weekday.

### 11.4 File I/O

- Atomic writes via `.tmp` → rename.
- Corrupt `metadata.json` on startup → moved to `metadata.json.corrupt-<timestamp>`; run marked `interrupted`; never silently deleted.

### 11.5 Philosophy

Validation errors are loud and structured. Computation errors are isolated and surfaced as data, not exceptions. Crashes preserve prior good state.

---

## 12. Testing strategy

| Layer | Type | Target |
|---|---|---|
| Rule compiler | Unit, table-driven | All operator/grouping permutations + every error path. **100% branch coverage.** |
| Indicators (built-in) | Unit | Known-input → known-output vectors; golden values from TA-Lib reference. |
| Indicator decorator + registry | Unit | Registration, shadowing, hot-reload, smoke-test gating. |
| KPI module | Unit | Hand-computed values on a 50-bar fixture portfolio; all 12 KPIs. **100% branch coverage.** |
| Look-ahead guard | Property | A contrived "future-peeking" rule MUST be detected. |
| Backtest engine | Integration | Buy-and-hold matches `close[-1]/close[0]-1`; Mode A vs Mode B with `max_positions=∞` agree on totals. |
| Optimizer | Integration | 4-cell grid completes; heatmap parquet shape correct; SSE sequence is `started`/`cell`×4/`done`. |
| Walk-forward | Integration | OOS Sharpe = mean of test-window Sharpes; train/test windows non-overlapping; dates align. |
| Storage atomicity | Integration | Kill -9 mid-write → prior good file intact. |
| API contract | Integration | Each endpoint: one happy + one error case (FastAPI `TestClient`). |
| Frontend visual | Playwright + axe-core | Screenshots: strategy builder, heatmap viewer (Sharpe + Max DD), Monaco editor, live job page. |
| Frontend E2E | Playwright | Golden path: create strategy → quick backtest → 100-combo optimize → open heatmap → switch KPI → click cell → see equity chart. |

Coverage target: **80% lines overall**, **100% branch on rule compiler and KPI module**.

---

## 13. Out of scope (v1)

- Live trading or paper trading.
- Short selling, margin, options, futures (long-only equity).
- Intraday bars (daily only).
- Historical SET100 membership (uses current list with banner).
- Multi-user / auth.
- Sandboxing user Python.
- Bayesian / genetic optimizers (architecture has a clean place to add them later).
- Distributed / GPU.
- Per-cell equity curve persistence (drill-in re-runs ~1 s).
- Strategy version control beyond `git init` on `strategies/`.

---

## 14. Architectural risks

1. **Worker pickle overhead** — strategy snapshots with many custom indicators could dominate per-combo pickle cost. Mitigation: workers pre-load via initializer; combos ship only `(combo_id, params)`. Has a test.
2. **Cold price cache** — restart loses in-memory prices; first-run pays Yahoo cost. `requests-cache` keeps it cheap; startup pre-warms asynchronously; `/data/status` exposes readiness.
3. **Heatmap viewer with 4 params** — facets get crowded. Hard cap of 4 declared parameters enforced server-side.
4. **vectorbt version pinning** — pinned in `pyproject.toml`; engine accesses it through a thin internal wrapper so future migration touches one file.
5. **Slow custom indicators** — silently degrade optimization speed. Smoke test measures per-call time and warns; optimizer logs per-combo wall time so slow indicators surface.

---

## 15. Implementation order (proposed sprint slicing)

To be expanded by the writing-plans skill, but the natural order is:

1. **Data layer** — `set100.py` loader, yfinance + `requests-cache` wrapper, in-memory `PRICES`.
2. **Indicator registry** — decorator, built-ins, hot-reload + smoke test.
3. **Rule compiler** — DSL → entries/exits arrays, with full unit coverage.
4. **KPI module** — all 12 metrics with golden fixtures.
5. **Per-symbol backtest engine** — vectorbt wrapper, `/backtest` endpoint.
6. **Portfolio backtest engine** — `cash_sharing=True` path, sizing resolver.
7. **Optimizer** — `ProcessPoolExecutor`, SSE forwarder, `runs/` storage.
8. **Walk-forward overlay** — train/test windows, OOS aggregation.
9. **Frontend** — Strategy Builder → Backtest viewer → Optimizer setup → Heatmap viewer → Monaco editor.
10. **Polish** — error UI, data freshness banner, settings page, E2E + visual tests.

---

## Appendix A — Glossary

- **DSL** — Domain-Specific Language; here, the typed JSON document describing a strategy.
- **KPI** — Key Performance Indicator; the 12 backtest metrics listed in §2.
- **Walk-forward** — sliding-window backtest: optimize on a training window, evaluate on the following held-out test window, slide, repeat.
- **In-sample (IS)** — training-window KPIs.
- **Out-of-sample (OOS)** — test-window KPIs; the honest metric.
- **Per-cell drill-in** — clicking a heatmap cell to view the single backtest for that parameter combination.
- **Facet** — a small-multiple view; here, one heatmap per slice of the non-axis parameters.
