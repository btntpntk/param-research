"use client";
import { useState } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import { OptimizerForm } from "@/components/optimizer/OptimizerForm";
import { useStrategies, useStrategy } from "@/lib/hooks/useStrategies";

export default function NewOptimizePage() {
  const list = useStrategies();
  const [id, setId] = useState<string>("");
  const detail = useStrategy(id);

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-5xl space-y-6 px-4 py-10">
        <h1 className="text-2xl font-semibold">New optimization</h1>

        <Card>
          <CardHeader>
            <CardTitle>Pick a strategy</CardTitle>
          </CardHeader>
          {list.isLoading ? (
            <p className="text-text-muted">Loading…</p>
          ) : (
            <Select value={id} onValueChange={setId}>
              <SelectTrigger className="w-80">
                <SelectValue placeholder="Choose strategy" />
              </SelectTrigger>
              <SelectContent>
                {list.data?.strategies.map((s) => (
                  <SelectItem key={s.id} value={s.id}>
                    {s.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </Card>

        {detail.data && <OptimizerForm strategy={detail.data} />}
      </main>
    </div>
  );
}
