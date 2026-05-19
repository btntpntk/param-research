"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Banner } from "@/components/ui/Banner";
import { HeatmapViewer } from "@/components/heatmap/HeatmapViewer";
import { CellDrawer } from "@/components/heatmap/CellDrawer";
import { useHeatmap } from "@/lib/hooks/useHeatmap";
import { useRun } from "@/lib/hooks/useRuns";
import type { Strategy } from "@/lib/api/types";

export default function RunPage() {
  const params = useParams<{ id?: string }>();
  const id = params.id ?? "";
  const meta = useRun(id);
  const heat = useHeatmap(id || null);

  const [drillCombo, setDrill] = useState<{
    combo_id: number;
    params: Record<string, number>;
  } | null>(null);

  const snapshot = meta.data?.strategy_snapshot as Strategy | undefined;

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl space-y-6 px-4 py-10">
        <header>
          <h1 className="text-2xl font-semibold">Run viewer</h1>
          <p className="text-text-muted font-mono text-sm">{id}</p>
        </header>

        <Banner tone="info">
          Universe uses current SET100 membership across all history. Results may overstate
          survivorship-biased returns.
        </Banner>

        {meta.isLoading && <p className="text-text-muted">Loading metadata…</p>}
        {heat.isLoading && <p className="text-text-muted">Loading heatmap…</p>}
        {heat.isError && <p className="text-danger text-sm">Failed to load heatmap.</p>}

        {heat.data && (
          <Card>
            <CardHeader>
              <CardTitle>Heatmap</CardTitle>
            </CardHeader>
            <HeatmapViewer
              rows={heat.data}
              onCellClick={(combo_id, p) => setDrill({ combo_id, params: p })}
            />
          </Card>
        )}

        {snapshot && drillCombo && (
          <CellDrawer
            open={!!drillCombo}
            onClose={() => setDrill(null)}
            strategy={snapshot}
            params={drillCombo.params}
            combo_id={drillCombo.combo_id}
          />
        )}

        {meta.data && (
          <Card>
            <CardHeader>
              <CardTitle>Strategy snapshot (read-only)</CardTitle>
            </CardHeader>
            <pre className="bg-surface-2 overflow-auto rounded p-3 text-xs">
              {JSON.stringify(meta.data.strategy_snapshot, null, 2)}
            </pre>
          </Card>
        )}
      </main>
    </div>
  );
}
