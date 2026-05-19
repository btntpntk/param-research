"use client";
import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import type { BuilderParam } from "@/lib/strategy/builder-state";

export function ParameterList({
  params,
  onChange,
}: {
  params: BuilderParam[];
  onChange: (p: BuilderParam[]) => void;
}) {
  const add = () =>
    onChange([
      ...params,
      { name: `p${params.length + 1}`, type: "int", default: 10, range: [1, 50, 1] },
    ]);
  return (
    <div className="space-y-2">
      {params.map((p, idx) => (
        <div
          key={idx}
          className="grid grid-cols-[1fr_8rem_6rem_6rem_6rem_6rem_auto] items-center gap-2"
        >
          <Input
            placeholder="name"
            value={p.name}
            onChange={(e) => {
              const next = [...params];
              next[idx] = { ...p, name: e.target.value };
              onChange(next);
            }}
          />
          <Select
            value={p.type}
            onValueChange={(v) => {
              const n = [...params];
              n[idx] = { ...p, type: v as "int" | "float" };
              onChange(n);
            }}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="int">int</SelectItem>
              <SelectItem value="float">float</SelectItem>
            </SelectContent>
          </Select>
          <Input
            type="number"
            placeholder="default"
            value={p.default}
            onChange={(e) => {
              const n = [...params];
              n[idx] = { ...p, default: parseFloat(e.target.value || "0") };
              onChange(n);
            }}
          />
          <Input
            type="number"
            placeholder="min"
            value={p.range[0]}
            onChange={(e) => {
              const n = [...params];
              const r = [...p.range] as [number, number, number];
              r[0] = parseFloat(e.target.value || "0");
              n[idx] = { ...p, range: r };
              onChange(n);
            }}
          />
          <Input
            type="number"
            placeholder="max"
            value={p.range[1]}
            onChange={(e) => {
              const n = [...params];
              const r = [...p.range] as [number, number, number];
              r[1] = parseFloat(e.target.value || "0");
              n[idx] = { ...p, range: r };
              onChange(n);
            }}
          />
          <Input
            type="number"
            placeholder="step"
            value={p.range[2]}
            onChange={(e) => {
              const n = [...params];
              const r = [...p.range] as [number, number, number];
              r[2] = parseFloat(e.target.value || "0");
              n[idx] = { ...p, range: r };
              onChange(n);
            }}
          />
          <button
            aria-label="Delete parameter"
            onClick={() => onChange(params.filter((_, i) => i !== idx))}
            className="text-text-muted hover:text-danger"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      ))}
      <Button variant="secondary" size="sm" onClick={add}>
        <Plus className="h-4 w-4" /> Add parameter
      </Button>
    </div>
  );
}
