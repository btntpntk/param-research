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

const KPIS = [
  "sharpe",
  "sortino",
  "calmar",
  "cagr",
  "total_return",
  "max_dd",
  "avg_dd",
  "dd_duration_days",
  "win_rate",
  "profit_factor",
  "expectancy",
  "n_trades",
];

const LOWER_IS_BETTER = new Set(["max_dd", "avg_dd", "dd_duration_days"]);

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

  const windows = useMemo(() => {
    const s = new Set<string>();
    rows.forEach((r) => s.add(r.window));
    return [...s];
  }, [rows]);

  const [xParam, setX] = useState<string>(paramNames[0] ?? "");
  const [yParam, setY] = useState<string>(paramNames[1] ?? paramNames[0] ?? "");
  const [kpi, setKpi] = useState<string>("sharpe");
  const [win, setWin] = useState<string>(windows[0] ?? "full");

  const sliced = useMemo(() => rows.filter((r) => r.window === win), [rows, win]);
  const kind = LOWER_IS_BETTER.has(kpi) ? "sequential" : "diverging";

  if (paramNames.length === 0)
    return <p className="text-text-muted">No parameter columns in heatmap.</p>;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Picker label="x-axis" value={xParam} onChange={setX} options={paramNames} />
        <Picker label="y-axis" value={yParam} onChange={setY} options={paramNames} />
        <Picker label="KPI" value={kpi} onChange={setKpi} options={KPIS} />
        <Picker label="Window" value={win} onChange={setWin} options={windows} />
      </div>
      <div className="border-border bg-surface overflow-auto rounded-md border p-3">
        <HeatmapGrid
          rows={sliced}
          xParam={xParam}
          yParam={yParam}
          kpi={kpi}
          kind={kind}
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
