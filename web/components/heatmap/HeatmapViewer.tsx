"use client";
import { useMemo, useState } from "react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import { HeatmapGrid } from "./HeatmapGrid";
import type { HeatmapRow } from "@/lib/api/heatmap";

// Preferred ordering — what we surface first if the run has these columns.
// Anything else found in the data is appended in encounter order.
const KPI_ORDER = [
  "sharpe",
  "sortino",
  "calmar",
  "cagr",
  "total_return",
  "annualized_return",
  "max_dd",
  "avg_dd",
  "dd_duration_days",
  "win_rate",
  "profit_factor",
  "expectancy",
  "avg_win",
  "avg_loss",
  "n_trades",
];

export function HeatmapViewer({
  rows,
  onCellClick,
}: {
  rows: HeatmapRow[];
  onCellClick?: (combo_id: number, params: Record<string, number>) => void;
}) {
  const paramNames = useMemo(() => {
    if (rows.length === 0) return [] as string[];
    return Object.keys(rows[0])
      .filter((k) => k.startsWith("param_") && k !== "param___default__")
      .map((k) => k.slice(6));
  }, [rows]);

  // Derive the KPI dropdown from columns that actually exist in this run.
  // Per-symbol vs portfolio mode produce slightly different column sets, and
  // old runs (before the aggregator emitted unsuffixed names) only have the
  // _mean / _median variants. Read what's there rather than offering KPIs
  // that would render as all-NaN cells.
  const kpiNames = useMemo(() => {
    if (rows.length === 0) return [] as string[];
    const found = new Set<string>();
    for (const key of Object.keys(rows[0])) {
      if (key.startsWith("kpi_")) found.add(key.slice(4));
    }
    const ordered = KPI_ORDER.filter((k) => found.has(k));
    const extras = [...found].filter((k) => !KPI_ORDER.includes(k)).sort();
    return [...ordered, ...extras];
  }, [rows]);

  const windows = useMemo(() => {
    const s = new Set<string>();
    rows.forEach((r) => s.add(r.window));
    return [...s];
  }, [rows]);

  const [xParam, setX] = useState<string>(paramNames[0] ?? "");
  const [yParam, setY] = useState<string>(paramNames[1] ?? paramNames[0] ?? "");
  const [kpi, setKpi] = useState<string>(kpiNames[0] ?? "sharpe");
  const [win, setWin] = useState<string>(windows[0] ?? "full");

  const sliced = useMemo(() => rows.filter((r) => r.window === win), [rows, win]);

  if (paramNames.length === 0)
    return <p className="text-text-muted">No parameter columns in heatmap.</p>;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Picker label="x-axis" value={xParam} onChange={setX} options={paramNames} />
        <Picker label="y-axis" value={yParam} onChange={setY} options={paramNames} />
        <Picker label="KPI" value={kpi} onChange={setKpi} options={kpiNames} />
        <Picker label="Window" value={win} onChange={setWin} options={windows} />
      </div>
      <div className="border-border bg-surface overflow-auto rounded-md border p-3">
        <HeatmapGrid
          rows={sliced}
          xParam={xParam}
          yParam={yParam}
          kpi={kpi}
          onCellClick={onCellClick}
        />
      </div>
    </div>
  );
}

function Picker({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
}) {
  return (
    <label className="text-sm">
      <span className="text-text-muted mr-2">{label}</span>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger className="inline-flex w-40">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {options.map((o) => (
            <SelectItem key={o} value={o}>
              {o}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </label>
  );
}
