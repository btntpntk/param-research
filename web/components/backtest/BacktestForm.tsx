"use client";
import { useMemo, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import { EquityChart } from "./EquityChart";
import { KpiCards } from "./KpiCards";
import type { BuilderState } from "@/lib/strategy/builder-state";
import { compileToJson } from "@/lib/strategy/compile-to-json";
import { useBacktest } from "@/lib/hooks/useBacktest";

export function BacktestForm({ state }: { state: BuilderState }) {
  const bt = useBacktest();
  const [mode, setMode] = useState<"per_symbol" | "portfolio">("per_symbol");
  const [params, setParams] = useState<Record<string, number>>({});
  const paramRows = useMemo(() => state.parameters.map((p) => p.name), [state.parameters]);

  function run() {
    const body = {
      strategy: compileToJson(state),
      params: Object.fromEntries(
        state.parameters.map((p) => [p.name, params[p.name] ?? p.default]),
      ),
      mode,
    };
    bt.mutate(body);
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Quick backtest</CardTitle>
      </CardHeader>
      <div className="grid gap-3 md:grid-cols-3">
        <label className="text-sm">
          <span className="text-text-muted mb-1 block">Mode</span>
          <Select value={mode} onValueChange={(v) => setMode(v as typeof mode)}>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="per_symbol">per-symbol</SelectItem>
              <SelectItem value="portfolio">portfolio</SelectItem>
            </SelectContent>
          </Select>
        </label>
        {paramRows.map((n) => (
          <label key={n} className="text-sm">
            <span className="text-text-muted mb-1 block">${n}</span>
            <Input
              type="number"
              value={params[n] ?? ""}
              placeholder="default"
              onChange={(e) => setParams({ ...params, [n]: parseFloat(e.target.value || "NaN") })}
            />
          </label>
        ))}
      </div>
      <Button className="mt-4" onClick={run} disabled={bt.isPending}>
        {bt.isPending ? "Running…" : "Run backtest"}
      </Button>

      {bt.isError && (
        <p className="text-danger mt-4 text-sm">
          {(bt.error as { message?: string }).message ?? "Backtest failed"}
        </p>
      )}

      {bt.data && (
        <div className="mt-6 space-y-4">
          <KpiCards kpis={bt.data.kpis} />
          <EquityChart data={bt.data.equity_curve} />
        </div>
      )}
    </Card>
  );
}
