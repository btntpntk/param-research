"use client";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { useDataStatus } from "@/lib/hooks/useDataStatus";
import { refreshData } from "@/lib/api/universe";
import { useToast } from "@/components/ui/Toast";
import { useState } from "react";

export default function SettingsPage() {
  const status = useDataStatus();
  const toast = useToast();
  const [pending, setPending] = useState(false);

  async function refresh() {
    setPending(true);
    try {
      await refreshData();
      toast({ tone: "success", title: "Data refresh started" });
      status.refetch();
    } catch (e) {
      toast({ tone: "error", title: "Refresh failed", description: String(e) });
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-3xl space-y-6 px-4 py-10">
        <h1 className="text-2xl font-semibold">Settings</h1>

        <Card>
          <CardHeader>
            <CardTitle>Data freshness</CardTitle>
          </CardHeader>
          {status.data ? (
            <ul className="space-y-1 text-sm">
              <li>
                Configured: <span className="font-mono">{status.data.configured}</span>
              </li>
              <li>
                Loaded: <span className="font-mono">{status.data.loaded}</span>
              </li>
              <li>
                Errored: <span className="font-mono">{status.data.errored}</span>
              </li>
              <li>
                Unloaded: <span className="font-mono">{status.data.unloaded}</span>
              </li>
            </ul>
          ) : (
            <p className="text-text-muted">Loading…</p>
          )}
          <Button className="mt-4" onClick={refresh} disabled={pending}>
            {pending ? "Refreshing…" : "Refresh all SET100"}
          </Button>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Backend</CardTitle>
          </CardHeader>
          <p className="text-text-muted text-sm">
            UI proxies <span className="font-mono">/api/*</span> to{" "}
            <span className="font-mono">
              {process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://127.0.0.1:8000"}
            </span>
            .{" "}
            <span className="text-text-muted/80">
              <span className="font-mono">NEXT_PUBLIC_BACKEND_URL</span> is baked into the bundle at
              build time. To change it: stop the platform (
              <span className="font-mono">./scripts/start.sh kill</span>), set the env var, then{" "}
              <span className="font-mono">./scripts/start.sh build && ./scripts/start.sh</span>.
            </span>
          </p>
        </Card>
      </main>
    </div>
  );
}
