"use client";
import { useParams, useRouter } from "next/navigation";
import { useEffect } from "react";
import type { Route } from "next";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { LiveJobProgress } from "@/components/optimizer/LiveJobProgress";
import { useJobStream } from "@/lib/hooks/useJobStream";
import { cancelJob } from "@/lib/api/jobs";
import { useToast } from "@/components/ui/Toast";

export default function JobPage() {
  const params = useParams<{ id?: string }>();
  const id = params.id ?? "";
  const router = useRouter();
  const stream = useJobStream(id || null);
  const toast = useToast();

  useEffect(() => {
    if (stream.status === "done") {
      const t = setTimeout(
        () => router.push(`/runs/${encodeURIComponent(id)}` as Route<string>),
        600,
      );
      return () => clearTimeout(t);
    }
  }, [stream.status, id, router]);

  const handleCancel = async () => {
    await cancelJob(id);
    toast({ tone: "info", title: "Cancellation requested" });
  };

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-5xl space-y-6 px-4 py-10">
        <header className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold">Live optimization</h1>
            <p className="text-text-muted font-mono text-sm">{id}</p>
          </div>
          {stream.status === "running" && (
            <Button variant="danger" onClick={handleCancel}>
              Cancel
            </Button>
          )}
        </header>

        <LiveJobProgress state={stream} />

        <Card>
          <CardHeader>
            <CardTitle>Cells received</CardTitle>
          </CardHeader>
          <p className="text-text-muted text-sm">
            {stream.cells.length === 0
              ? "Waiting for the first result…"
              : `Latest: combo ${stream.cells[stream.cells.length - 1].combo_id} (sharpe=${stream.cells[stream.cells.length - 1].kpis.sharpe?.toFixed(2) ?? "—"})`}
          </p>
        </Card>
      </main>
    </div>
  );
}
