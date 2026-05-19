"use client";
import { Trash2 } from "lucide-react";
import { Input } from "@/components/ui/Input";

export type GridAxis = { name: string; start: number; stop: number; step: number };

export function GridAxisInput({
  axis,
  onChange,
  onDelete,
  combos,
}: {
  axis: GridAxis;
  onChange: (a: GridAxis) => void;
  onDelete: () => void;
  combos: number;
}) {
  return (
    <div className="grid grid-cols-[1fr_5rem_5rem_5rem_5rem_auto] items-center gap-2">
      <Input
        value={axis.name}
        onChange={(e) => onChange({ ...axis, name: e.target.value })}
        placeholder="param name"
      />
      <Input
        type="number"
        value={axis.start}
        onChange={(e) => onChange({ ...axis, start: parseFloat(e.target.value || "0") })}
      />
      <Input
        type="number"
        value={axis.stop}
        onChange={(e) => onChange({ ...axis, stop: parseFloat(e.target.value || "0") })}
      />
      <Input
        type="number"
        value={axis.step}
        onChange={(e) => onChange({ ...axis, step: parseFloat(e.target.value || "1") })}
      />
      <span className="text-text-muted font-mono text-xs">{combos} pts</span>
      <button
        aria-label="Remove axis"
        onClick={onDelete}
        className="text-text-muted hover:text-danger"
      >
        <Trash2 className="h-4 w-4" />
      </button>
    </div>
  );
}
