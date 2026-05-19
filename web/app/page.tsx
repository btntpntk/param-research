"use client";
import Link from "next/link";
import type { Route } from "next";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Banner } from "@/components/ui/Banner";
import { useRuns } from "@/lib/hooks/useRuns";
import { useDataStatus } from "@/lib/hooks/useDataStatus";

export default function Dashboard() {
  const runs = useRuns();
  const data = useDataStatus();
  const recent = runs.data?.slice(0, 5) ?? [];

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <h1 className="mb-2 text-2xl font-semibold">Dashboard</h1>
        <p className="text-text-muted mb-8">
          Recent runs and quick actions for the SET100 research workspace.
        </p>

        {data.data && data.data.loaded < data.data.configured && (
          <Banner tone="warning" className="mb-6">
            {data.data.loaded} of {data.data.configured} tickers loaded.{" "}
            <Link href={"/settings" as Route<string>} className="underline">
              Open settings
            </Link>{" "}
            to refresh data.
          </Banner>
        )}

        <div className="mb-8 flex gap-3">
          <Link href={"/strategies" as Route<string>}>
            <Button>New backtest</Button>
          </Link>
          <Link href={"/optimize/new" as Route<string>}>
            <Button variant="secondary">New optimization</Button>
          </Link>
        </div>

        <h2 className="mb-3 text-lg font-semibold">Recent runs</h2>
        {runs.isLoading && <p className="text-text-muted">Loading…</p>}
        {recent.length === 0 && !runs.isLoading && (
          <p className="text-text-muted">
            No runs yet. Create a strategy and run a backtest to get started.
          </p>
        )}
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {recent.map((r) => (
            <Link
              key={r.id}
              href={
                r.type === "optimization"
                  ? (`/runs/${r.id}` as Route<string>)
                  : (`/runs/${r.id}` as Route<string>)
              }
            >
              <Card className="hover:bg-surface-2 transition-colors">
                <CardHeader>
                  <CardTitle className="font-mono text-sm">{r.id}</CardTitle>
                  <span className="bg-surface-3 text-text-muted rounded px-2 py-0.5 text-xs tracking-wide uppercase">
                    {r.type}
                  </span>
                </CardHeader>
                <p className="text-text-muted text-sm">Strategy: {r.strategy_id}</p>
                <p className="text-text-muted mt-1 text-xs">{r.created_at}</p>
              </Card>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
