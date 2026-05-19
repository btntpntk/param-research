"use client";
import { Card } from "@/components/ui/Card";
import type { StreamState } from "@/lib/hooks/useJobStream";

export function LiveJobProgress({ state }: { state: StreamState }) {
  const pct = state.total === 0 ? 0 : Math.round((state.completed / state.total) * 100);
  return (
    <Card className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium">
          {state.status === "running" ? "Running" : state.status === "done" ? "Done" : state.status}
        </span>
        <span className="text-text-muted font-mono text-sm">
          {state.completed} / {state.total} ({pct}%)
        </span>
      </div>
      <div className="bg-surface-2 h-2 w-full overflow-hidden rounded">
        <div
          className="bg-accent h-full transition-[width] duration-200 ease-out"
          style={{ width: `${pct}%` }}
        />
      </div>
      {state.error && <p className="text-danger text-sm">{state.error}</p>}
    </Card>
  );
}
