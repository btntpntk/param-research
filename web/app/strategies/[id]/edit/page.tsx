"use client";
import type { Route } from "next";
import { useParams, useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { ExecutionPanel } from "@/components/strategy-builder/ExecutionPanel";
import { ParameterList } from "@/components/strategy-builder/ParameterList";
import { RuleList } from "@/components/strategy-builder/RuleList";
import { emptyState, type BuilderState } from "@/lib/strategy/builder-state";
import { compileToJson } from "@/lib/strategy/compile-to-json";
import { useIndicators } from "@/lib/hooks/useIndicators";
import { useStrategy, usePutStrategy } from "@/lib/hooks/useStrategies";
import { useToast } from "@/components/ui/Toast";
import { BacktestForm } from "@/components/backtest/BacktestForm";

export default function StrategyEditPage() {
  const params = useParams<{ id?: string }>();
  const id = params.id ?? "";
  const router = useRouter();
  const toast = useToast();

  const indicatorsQ = useIndicators();
  const strategyQ = useStrategy(id);
  const put = usePutStrategy();

  // Local state stores builder fields (parameters, rules, execution).
  // Identity fields (name, description) are overlaid from server data until
  // the user edits them, tracked via localIdentity overrides.
  const [localState, setLocalState] = useState<BuilderState>(emptyState);
  const [localIdentity, setLocalIdentity] = useState<{ name?: string; description?: string }>({});

  // For v1 we don't reverse-compile JSON back to builder state.
  // We restore name + description from the server; user edits shadow them.
  const serverName = strategyQ.data?.name ?? emptyState.name;
  const serverDesc = strategyQ.data?.description ?? emptyState.description;

  const state: BuilderState = {
    ...localState,
    name: localIdentity.name ?? serverName,
    description: localIdentity.description ?? serverDesc,
  };

  function setState(next: BuilderState) {
    setLocalIdentity({ name: next.name, description: next.description });
    setLocalState(next);
  }

  const indicators = indicatorsQ.data?.indicators ?? [];
  const paramNames = useMemo(() => state.parameters.map((p) => p.name), [state.parameters]);

  function save() {
    const body = compileToJson(state);
    put.mutate(
      { id, body },
      {
        onSuccess: () => toast({ tone: "success", title: "Saved" }),
        onError: (e) => toast({ tone: "error", title: "Save failed", description: String(e) }),
      },
    );
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-5xl space-y-6 px-4 py-10">
        <header className="flex items-center justify-between">
          <h1 className="text-2xl font-semibold">Edit strategy</h1>
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => router.push("/strategies" as Route<string>)}>
              Cancel
            </Button>
            <Button onClick={save} disabled={put.isPending}>
              {put.isPending ? "Saving…" : "Save"}
            </Button>
          </div>
        </header>

        <Card>
          <CardHeader>
            <CardTitle>Identity</CardTitle>
          </CardHeader>
          <div className="grid gap-3 md:grid-cols-2">
            <label className="text-sm">
              <span className="text-text-muted mb-1 block">Name</span>
              <Input
                value={state.name}
                onChange={(e) => setState({ ...state, name: e.target.value })}
              />
            </label>
            <label className="text-sm">
              <span className="text-text-muted mb-1 block">ID</span>
              <Input value={id} disabled />
            </label>
            <label className="text-sm md:col-span-2">
              <span className="text-text-muted mb-1 block">Description</span>
              <Input
                value={state.description}
                onChange={(e) => setState({ ...state, description: e.target.value })}
              />
            </label>
          </div>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Parameters</CardTitle>
          </CardHeader>
          <ParameterList
            params={state.parameters}
            onChange={(p) => setState({ ...state, parameters: p })}
          />
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Entry rules</CardTitle>
          </CardHeader>
          <RuleList
            group={state.entry as Extract<typeof state.entry, { kind: "group" }>}
            onChange={(g) => setState({ ...state, entry: g })}
            indicators={indicators}
            params={paramNames}
            allowExits={false}
          />
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Exit rules</CardTitle>
          </CardHeader>
          <RuleList
            group={state.exit as Extract<typeof state.exit, { kind: "group" }>}
            onChange={(g) => setState({ ...state, exit: g })}
            indicators={indicators}
            params={paramNames}
            allowExits={true}
          />
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Execution</CardTitle>
          </CardHeader>
          <ExecutionPanel
            value={state.execution}
            onChange={(e) => setState({ ...state, execution: e })}
          />
        </Card>

        <BacktestForm state={state} />
      </main>
    </div>
  );
}
