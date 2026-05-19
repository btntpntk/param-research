"use client";
import Link from "next/link";
import type { Route } from "next";
import { Plus, Trash2 } from "lucide-react";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { useDeleteStrategy, useStrategies } from "@/lib/hooks/useStrategies";
import { useToast } from "@/components/ui/Toast";

function generateNewStrategyId(): string {
  return `new-${Date.now()}`;
}

export default function StrategiesPage() {
  const { data, isLoading } = useStrategies();
  const del = useDeleteStrategy();
  const toast = useToast();

  const newStrategyId = generateNewStrategyId();
  const newStrategyHref = `/strategies/${encodeURIComponent(newStrategyId)}/edit` as Route<string>;

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <div className="mb-8 flex items-center justify-between">
          <h1 className="text-2xl font-semibold">Strategies</h1>
          <Link href={newStrategyHref}>
            <Button>
              <Plus className="h-4 w-4" /> New strategy
            </Button>
          </Link>
        </div>

        {isLoading && <p className="text-text-muted">Loading…</p>}
        {data?.strategies.length === 0 && (
          <p className="text-text-muted">
            No strategies yet. Click &quot;New strategy&quot; to create one.
          </p>
        )}

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {data?.strategies.map((s) => (
            <Card key={s.id}>
              <CardHeader>
                <CardTitle>{s.name}</CardTitle>
                <button
                  aria-label={`Delete ${s.name}`}
                  className="text-text-muted hover:bg-surface-2 hover:text-danger rounded p-1"
                  onClick={() => {
                    del.mutate(s.id, {
                      onSuccess: () => toast({ tone: "success", title: "Strategy archived" }),
                      onError: (e) =>
                        toast({ tone: "error", title: "Delete failed", description: String(e) }),
                    });
                  }}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </CardHeader>
              <p className="text-text-muted font-mono text-xs">{s.id}</p>
              <Link
                href={`/strategies/${encodeURIComponent(s.id)}/edit` as Route<string>}
                className="text-accent mt-3 inline-block text-sm"
              >
                Edit →
              </Link>
            </Card>
          ))}
        </div>
      </main>
    </div>
  );
}
