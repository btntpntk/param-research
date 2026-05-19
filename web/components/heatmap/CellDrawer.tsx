"use client";
import { useQuery } from "@tanstack/react-query";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/Dialog";
import { KpiCards } from "@/components/backtest/KpiCards";
import { EquityChart } from "@/components/backtest/EquityChart";
import { Button } from "@/components/ui/Button";
import { runBacktest } from "@/lib/api/backtest";
import type { Strategy } from "@/lib/api/types";

export function CellDrawer({
  open,
  onClose,
  strategy,
  params,
  combo_id,
}: {
  open: boolean;
  onClose: () => void;
  strategy: Strategy;
  params: Record<string, number> | null;
  combo_id: number | null;
}) {
  const bt = useQuery({
    queryKey: ["drill", combo_id, JSON.stringify(params)],
    queryFn: () => runBacktest({ strategy, params: params!, mode: "per_symbol" }),
    enabled: open && !!params,
    staleTime: Infinity,
    retry: false,
  });

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[92vh] w-[92vw] max-w-6xl overflow-y-auto">
        <DialogTitle className="mb-3">Combo #{combo_id ?? "?"}</DialogTitle>
        {params && (
          <p className="text-text-muted mb-4 font-mono text-xs">
            {Object.entries(params)
              .map(([k, v]) => `${k}=${v}`)
              .join("  ")}
          </p>
        )}
        {bt.isLoading && <p className="text-text-muted">Running single-combo backtest…</p>}
        {bt.isError && (
          <p className="text-danger text-sm">
            {(bt.error as { message?: string }).message ?? "Backtest failed"}
          </p>
        )}
        {bt.data && (
          <div className="space-y-4">
            <KpiCards kpis={bt.data.kpis} />
            <EquityChart data={bt.data.equity_curve} className="h-[28rem]" />
          </div>
        )}
        <div className="mt-4 flex justify-end">
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
