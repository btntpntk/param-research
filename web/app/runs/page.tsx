"use client";
import Link from "next/link";
import type { Route } from "next";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { useRuns } from "@/lib/hooks/useRuns";

export default function RunsPage() {
  const { data, isLoading } = useRuns();
  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <h1 className="mb-8 text-2xl font-semibold">Runs</h1>
        {isLoading && <p className="text-text-muted">Loading…</p>}
        {data?.length === 0 && <p className="text-text-muted">No runs yet.</p>}
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {data?.map((r) => (
            <Link key={r.id} href={`/runs/${encodeURIComponent(r.id)}` as Route<string>}>
              <Card className="hover:bg-surface-2 transition-colors">
                <CardHeader>
                  <CardTitle className="font-mono text-sm">{r.id}</CardTitle>
                  <span className="bg-surface-3 text-text-muted rounded px-2 py-0.5 text-xs tracking-wide uppercase">
                    {r.type}
                  </span>
                </CardHeader>
                <p className="text-text-muted text-sm">Strategy: {r.strategy_id}</p>
                <p className="text-text-muted mt-1 text-xs">{r.created_at}</p>
                <p className="text-text-muted mt-1 text-xs">Status: {r.status}</p>
              </Card>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
