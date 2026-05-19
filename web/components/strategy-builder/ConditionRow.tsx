"use client";
import { Trash2 } from "lucide-react";
import { ExpressionPicker } from "./ExpressionPicker";
import { OperatorSelect } from "./OperatorSelect";
import { Input } from "@/components/ui/Input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import type { IndicatorSpec } from "@/lib/api/types";
import type { ConditionNode } from "@/lib/strategy/builder-state";

export function ConditionRow({
  value,
  onChange,
  onDelete,
  indicators,
  params,
}: {
  value: ConditionNode;
  onChange: (v: ConditionNode) => void;
  onDelete: () => void;
  indicators: IndicatorSpec[];
  params: string[];
}) {
  if (value.kind === "exit") {
    return (
      <div className="border-border bg-surface-2 flex items-center gap-2 rounded-md border p-3">
        <Select
          value={value.type}
          onValueChange={(t) => onChange({ ...value, type: t as "stop_loss" | "take_profit" })}
        >
          <SelectTrigger className="w-32">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="stop_loss">stop loss</SelectItem>
            <SelectItem value="take_profit">take profit</SelectItem>
          </SelectContent>
        </Select>
        <Input
          type="number"
          className="w-24"
          value={value.pct}
          onChange={(e) => onChange({ ...value, pct: parseFloat(e.target.value || "0") })}
        />
        <span className="text-text-muted text-sm">%</span>
        <button
          onClick={onDelete}
          aria-label="Delete condition"
          className="text-text-muted hover:text-danger ml-auto"
        >
          <Trash2 className="h-4 w-4" />
        </button>
      </div>
    );
  }

  if (value.kind === "cmp") {
    return (
      <div className="border-border bg-surface-2 flex flex-wrap items-center gap-2 rounded-md border p-3">
        <ExpressionPicker
          value={value.lhs}
          onChange={(lhs) => onChange({ ...value, lhs })}
          indicators={indicators}
          params={params}
        />
        <OperatorSelect value={value.op} onChange={(op) => onChange({ ...value, op })} />
        <ExpressionPicker
          value={value.rhs}
          onChange={(rhs) => onChange({ ...value, rhs })}
          indicators={indicators}
          params={params}
        />
        <button
          onClick={onDelete}
          aria-label="Delete condition"
          className="text-text-muted hover:text-danger ml-auto"
        >
          <Trash2 className="h-4 w-4" />
        </button>
      </div>
    );
  }

  return null;
}
