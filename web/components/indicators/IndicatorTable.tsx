"use client";
import Link from "next/link";
import { Pencil, Trash2 } from "lucide-react";
import type { Route } from "next";
import type { IndicatorSpec } from "@/lib/api/types";

export function IndicatorTable({
  indicators,
  category,
  onDelete,
}: {
  indicators: IndicatorSpec[];
  category: "builtin" | "custom";
  onDelete?: (name: string) => void;
}) {
  const rows = indicators.filter((i) =>
    category === "custom" ? i.category === "custom" : i.category !== "custom",
  );
  if (rows.length === 0) {
    return <p className="text-text-muted">No {category} indicators.</p>;
  }
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-border text-text-muted border-b text-left">
          <th className="py-2 font-medium">Name</th>
          <th className="py-2 font-medium">Category</th>
          <th className="py-2 font-medium">Inputs</th>
          <th className="py-2 font-medium">Params</th>
          <th className="py-2 font-medium">Outputs</th>
          <th className="py-2"></th>
        </tr>
      </thead>
      <tbody>
        {rows.map((i) => (
          <tr key={i.name} className="border-border/60 border-b">
            <td className="py-2 font-mono">{i.name}</td>
            <td className="text-text-muted py-2">{i.category}</td>
            <td className="text-text-muted py-2">{i.inputs.map((x) => x.name).join(", ")}</td>
            <td className="text-text-muted py-2">
              {i.params.map((p) => p.name).join(", ") || "—"}
            </td>
            <td className="text-text-muted py-2">{i.outputs.join(", ")}</td>
            <td className="py-2 text-right">
              {category === "custom" && (
                <div className="inline-flex gap-2">
                  <Link
                    href={`/indicators/${encodeURIComponent(i.name)}` as Route<string>}
                    aria-label="Edit"
                    className="text-text-muted hover:bg-surface-2 hover:text-text rounded p-1"
                  >
                    <Pencil className="h-4 w-4" />
                  </Link>
                  <button
                    aria-label="Delete"
                    onClick={() => onDelete?.(i.name)}
                    className="text-text-muted hover:bg-surface-2 hover:text-danger rounded p-1"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
