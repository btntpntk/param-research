"use client";
import Link from "next/link";
import { Plus } from "lucide-react";
import type { Route } from "next";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/Tabs";
import { IndicatorTable } from "@/components/indicators/IndicatorTable";
import { useDeleteIndicator, useIndicators } from "@/lib/hooks/useIndicators";
import { useToast } from "@/components/ui/Toast";

export default function IndicatorsPage() {
  const { data, isLoading } = useIndicators();
  const del = useDeleteIndicator();
  const toast = useToast();
  const indicators = data?.indicators ?? [];

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <div className="mb-8 flex items-center justify-between">
          <h1 className="text-2xl font-semibold">Indicators</h1>
          <Link href={`/indicators/${encodeURIComponent("MyIndicator")}` as Route<string>}>
            <Button>
              <Plus className="h-4 w-4" /> New indicator
            </Button>
          </Link>
        </div>

        {isLoading ? (
          <p className="text-text-muted">Loading…</p>
        ) : (
          <Tabs defaultValue="builtin">
            <TabsList>
              <TabsTrigger value="builtin">Built-in</TabsTrigger>
              <TabsTrigger value="custom">Custom</TabsTrigger>
            </TabsList>
            <TabsContent value="builtin">
              <IndicatorTable indicators={indicators} category="builtin" />
            </TabsContent>
            <TabsContent value="custom">
              <IndicatorTable
                indicators={indicators}
                category="custom"
                onDelete={(name) =>
                  del.mutate(name, {
                    onSuccess: () => toast({ tone: "success", title: `Deleted ${name}` }),
                    onError: (e) =>
                      toast({ tone: "error", title: "Delete failed", description: String(e) }),
                  })
                }
              />
            </TabsContent>
          </Tabs>
        )}
      </main>
    </div>
  );
}
