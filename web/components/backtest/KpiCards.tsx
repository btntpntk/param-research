import { Card } from "@/components/ui/Card";
import type { Kpis } from "@/lib/api/types";

const fmtPct = (v: number | null | undefined) =>
  v == null || Number.isNaN(v) ? "—" : `${(v * 100).toFixed(2)}%`;
const fmtNum = (v: number | null | undefined, digits = 2) =>
  v == null || Number.isNaN(v) ? "—" : v.toFixed(digits);
const fmtInt = (v: number | null | undefined) =>
  v == null || Number.isNaN(v) ? "—" : String(Math.round(v));

const ROWS: { label: string; key: keyof Kpis; format: (v: number | null | undefined) => string }[] = [
  { label: "CAGR",          key: "cagr",          format: fmtPct },
  { label: "Total return",  key: "total_return",  format: fmtPct },
  { label: "Sharpe",        key: "sharpe",        format: fmtNum },
  { label: "Sortino",       key: "sortino",       format: fmtNum },
  { label: "Calmar",        key: "calmar",        format: fmtNum },
  { label: "Max DD",        key: "max_dd",        format: fmtPct },
  { label: "Win rate",      key: "win_rate",      format: fmtPct },
  { label: "Profit factor", key: "profit_factor", format: fmtNum },
  { label: "Expectancy",    key: "expectancy",    format: (v) => fmtNum(v, 4) },
  { label: "# trades",      key: "n_trades",      format: fmtInt },
];

export function KpiCards({ kpis }: { kpis: Kpis }) {
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
      {ROWS.map(({ label, key, format }) => (
        <Card key={label} className="p-3">
          <div className="text-xs uppercase tracking-wide text-text-muted">{label}</div>
          <div className="mt-1 font-mono text-lg">{format(kpis[key])}</div>
        </Card>
      ))}
    </div>
  );
}
