"use client";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type { Route } from "next";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Banner } from "@/components/ui/Banner";
import { MonacoEditor } from "@/components/indicators/MonacoEditor";
import { useToast } from "@/components/ui/Toast";
import { getIndicator } from "@/lib/api/indicators";
import { usePutIndicator } from "@/lib/hooks/useIndicators";

const TEMPLATE = (name: string) => `import numpy as np
from engine.indicators.api import indicator


@indicator(
    name="${name}",
    category="custom",
    inputs=[("series", "price")],
    params=[("period", "int", 10, (2, 100))],
    outputs=["value"],
)
def fn(series, period=10):
    # Your implementation here. Must return a NumPy array of the same length as series.
    return series
`;

export default function IndicatorEditorPage() {
  const params = useParams<{ name?: string }>();
  const name = params.name ?? "";
  const router = useRouter();
  const toast = useToast();
  const put = usePutIndicator();

  // localOverride stores the source the user has typed; null means "use server data or template"
  const [localOverride, setLocalOverride] = useState<string | null>(null);

  const q = useQuery({
    queryKey: ["indicator", name],
    queryFn: () => getIndicator(name),
    enabled: !!name,
    retry: false,
  });

  // Derived source: prefer user edits, then server data, then template
  const source = localOverride ?? q.data?.source ?? TEMPLATE(name);

  function save() {
    put.mutate(
      { name, source },
      {
        onSuccess: (r) => {
          toast({
            tone: "success",
            title: `Saved ${r.name}`,
            description: `smoke test ${r.smoke_seconds.toFixed(2)}s`,
          });
          router.push("/indicators" as Route<string>);
        },
        onError: (e) =>
          toast({
            tone: "error",
            title: "Validation failed",
            description: String((e as { message?: string }).message ?? e),
          }),
      },
    );
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-6xl px-4 py-10">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold">{name}</h1>
            <p className="text-text-muted text-sm">Edit custom Python indicator</p>
          </div>
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => router.push("/indicators" as Route<string>)}>
              Cancel
            </Button>
            <Button onClick={save} disabled={put.isPending}>
              {put.isPending ? "Validating…" : "Save"}
            </Button>
          </div>
        </div>

        <Banner tone="warning" className="mb-4">
          This code runs as you, in your Python interpreter. Don&apos;t paste code you don&apos;t
          trust.
        </Banner>

        <MonacoEditor value={source} onChange={setLocalOverride} />
      </main>
    </div>
  );
}
