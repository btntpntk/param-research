"use client";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import type { ComparisonOp } from "@/lib/api/types";

const labels: Record<ComparisonOp, string> = {
  ">": ">",
  "<": "<",
  ">=": "≥",
  "<=": "≤",
  "==": "=",
  crosses_above: "crosses above",
  crosses_below: "crosses below",
};

export function OperatorSelect({
  value,
  onChange,
}: {
  value: ComparisonOp;
  onChange: (v: ComparisonOp) => void;
}) {
  return (
    <Select value={value} onValueChange={(v) => onChange(v as ComparisonOp)}>
      <SelectTrigger className="w-44">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {(Object.keys(labels) as ComparisonOp[]).map((op) => (
          <SelectItem key={op} value={op}>
            {labels[op]}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
