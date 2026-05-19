"use client";
import { Plus } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Route } from "next";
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
import { GridAxisInput, type GridAxis } from "./GridAxisInput";
import { useToast } from "@/components/ui/Toast";
import type { ParamGrid } from "@/lib/api/optimize";
import { submitOptimize } from "@/lib/api/optimize";
import type { Strategy } from "@/lib/api/types";

function combos(a: GridAxis): number {
  if (a.step <= 0) return 0;
  return Math.max(0, Math.floor((a.stop - a.start) / a.step) + 1);
}

export function OptimizerForm({ strategy }: { strategy: Strategy }) {
  const router = useRouter();
  const toast = useToast();

  const initialAxes: GridAxis[] = strategy.parameters.map((p) => ({
    name: p.name,
    start: p.range[0],
    stop: p.range[1],
    step: p.range[2],
  }));
  const [axes, setAxes] = useState<GridAxis[]>(
    initialAxes.length ? initialAxes : [{ name: "fast", start: 5, stop: 20, step: 1 }],
  );
  const [mode, setMode] = useState<"per_symbol" | "portfolio">("per_symbol");
  const [wfEnabled, setWf] = useState(false);
  const [trainYears, setTrain] = useState(3);
  const [testYears, setTest] = useState(1);
  const [stepMonths, setStepM] = useState(6);
  const [metric, setMetric] = useState("sharpe");
  const [pending, setPending] = useState(false);

  const totalCombos = axes.reduce((acc, a) => acc * Math.max(1, combos(a)), 1);

  async function submit() {
    setPending(true);
    try {
      const param_grid: ParamGrid = Object.fromEntries(
        axes.map((a) => [a.name, { start: a.start, stop: a.stop, step: a.step }]),
      );
      const r = await submitOptimize({
        strategy,
        mode,
        param_grid,
        walk_forward: {
          enabled: wfEnabled,
          train_years: trainYears,
          test_years: testYears,
          step_months: stepMonths,
        },
        metric_for_selection: metric,
      });
      toast({ tone: "success", title: "Optimization submitted", description: r.job_id });
      router.push(`/jobs/${encodeURIComponent(r.job_id)}` as Route<string>);
    } catch (e) {
      toast({
        tone: "error",
        title: "Submit failed",
        description: String((e as { message?: string }).message ?? e),
      });
    } finally {
      setPending(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Optimizer setup</CardTitle>
        <span className="text-text-muted font-mono text-sm">{totalCombos} combos</span>
      </CardHeader>

      <div className="space-y-4">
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
          <label className="text-sm">
            <span className="text-text-muted mb-1 block">Metric to optimize</span>
            <Select value={metric} onValueChange={setMetric}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {[
                  "sharpe",
                  "sortino",
                  "calmar",
                  "cagr",
                  "total_return",
                  "max_dd",
                  "win_rate",
                  "profit_factor",
                ].map((m) => (
                  <SelectItem key={m} value={m}>
                    {m}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </label>
        </div>

        <div className="border-border rounded-md border p-4">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-sm font-medium">Parameter grid (max 4 axes)</span>
            <Button
              variant="secondary"
              size="sm"
              disabled={axes.length >= 4}
              onClick={() =>
                setAxes([...axes, { name: `p${axes.length + 1}`, start: 0, stop: 10, step: 1 }])
              }
            >
              <Plus className="h-4 w-4" /> Add axis
            </Button>
          </div>
          <div className="space-y-2">
            {axes.map((a, idx) => (
              <GridAxisInput
                key={idx}
                axis={a}
                combos={combos(a)}
                onChange={(next) => {
                  const n = [...axes];
                  n[idx] = next;
                  setAxes(n);
                }}
                onDelete={() => setAxes(axes.filter((_, i) => i !== idx))}
              />
            ))}
          </div>
        </div>

        <div className="border-border rounded-md border p-4">
          <label className="mb-2 flex items-center gap-2 text-sm">
            <input type="checkbox" checked={wfEnabled} onChange={(e) => setWf(e.target.checked)} />
            <span>Walk-forward (rolling train / test windows)</span>
          </label>
          {wfEnabled && (
            <div className="grid gap-3 md:grid-cols-3">
              <label className="text-sm">
                <span className="text-text-muted mb-1 block">Train years</span>
                <Input
                  type="number"
                  value={trainYears}
                  onChange={(e) => setTrain(parseInt(e.target.value || "3", 10))}
                />
              </label>
              <label className="text-sm">
                <span className="text-text-muted mb-1 block">Test years</span>
                <Input
                  type="number"
                  value={testYears}
                  onChange={(e) => setTest(parseInt(e.target.value || "1", 10))}
                />
              </label>
              <label className="text-sm">
                <span className="text-text-muted mb-1 block">Step months</span>
                <Input
                  type="number"
                  value={stepMonths}
                  onChange={(e) => setStepM(parseInt(e.target.value || "6", 10))}
                />
              </label>
            </div>
          )}
        </div>

        <Button onClick={submit} disabled={pending}>
          {pending ? "Submitting…" : "Submit optimization"}
        </Button>
      </div>
    </Card>
  );
}
