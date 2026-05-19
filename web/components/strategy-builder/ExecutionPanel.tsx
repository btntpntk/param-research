"use client";
import { Input } from "@/components/ui/Input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import type { BuilderExecution } from "@/lib/strategy/builder-state";

export function ExecutionPanel({
  value,
  onChange,
}: {
  value: BuilderExecution;
  onChange: (v: BuilderExecution) => void;
}) {
  return (
    <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
      <Field label="Commission %">
        <Input
          type="number"
          step="0.01"
          value={value.commission_pct}
          onChange={(e) =>
            onChange({ ...value, commission_pct: parseFloat(e.target.value || "0") })
          }
        />
      </Field>
      <Field label="Slippage bps">
        <Input
          type="number"
          step="1"
          value={value.slippage_bps}
          onChange={(e) => onChange({ ...value, slippage_bps: parseFloat(e.target.value || "0") })}
        />
      </Field>
      <Field label="Sizing">
        <Select
          value={value.sizing.type}
          onValueChange={(t) =>
            onChange({
              ...value,
              sizing: { ...value.sizing, type: t as BuilderExecution["sizing"]["type"] },
            })
          }
        >
          <SelectTrigger>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="pct_equity">% equity</SelectItem>
            <SelectItem value="fixed_cash">fixed cash</SelectItem>
            <SelectItem value="vol_target">vol target</SelectItem>
          </SelectContent>
        </Select>
      </Field>
      <Field label="Value">
        <Input
          type="number"
          value={value.sizing.value}
          onChange={(e) =>
            onChange({
              ...value,
              sizing: { ...value.sizing, value: parseFloat(e.target.value || "0") },
            })
          }
        />
      </Field>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="text-text-muted mb-1 block">{label}</span>
      {children}
    </label>
  );
}
