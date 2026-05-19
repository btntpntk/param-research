"use client";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/Button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import { ConditionRow } from "./ConditionRow";
import type { IndicatorSpec } from "@/lib/api/types";
import type { ConditionNode } from "@/lib/strategy/builder-state";
import { newId } from "@/lib/strategy/builder-state";

export function RuleList({
  group,
  onChange,
  indicators,
  params,
  allowExits,
}: {
  group: Extract<ConditionNode, { kind: "group" }>;
  onChange: (g: Extract<ConditionNode, { kind: "group" }>) => void;
  indicators: IndicatorSpec[];
  params: string[];
  allowExits: boolean;
}) {
  const addCmp = () =>
    onChange({
      ...group,
      conditions: [
        ...group.conditions,
        {
          kind: "cmp",
          id: newId(),
          lhs: { kind: "field", field: "close" },
          op: ">",
          rhs: { kind: "const", value: 0 },
        },
      ],
    });
  const addExit = () =>
    onChange({
      ...group,
      conditions: [...group.conditions, { kind: "exit", id: newId(), type: "stop_loss", pct: -5 }],
    });

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <span className="text-text-muted text-sm">Match</span>
        <Select
          value={group.op}
          onValueChange={(v) => onChange({ ...group, op: v as "AND" | "OR" })}
        >
          <SelectTrigger className="w-24">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="AND">all (AND)</SelectItem>
            <SelectItem value="OR">any (OR)</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {group.conditions.map((c, idx) => (
        <ConditionRow
          key={c.id}
          value={c}
          onChange={(next) => {
            const conds = [...group.conditions];
            conds[idx] = next;
            onChange({ ...group, conditions: conds });
          }}
          onDelete={() =>
            onChange({ ...group, conditions: group.conditions.filter((_, i) => i !== idx) })
          }
          indicators={indicators}
          params={params}
        />
      ))}

      <div className="flex gap-2">
        <Button variant="secondary" size="sm" onClick={addCmp}>
          <Plus className="h-4 w-4" /> Add condition
        </Button>
        {allowExits && (
          <Button variant="ghost" size="sm" onClick={addExit}>
            <Plus className="h-4 w-4" /> Add stop / take-profit
          </Button>
        )}
      </div>
    </div>
  );
}
