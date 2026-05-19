"use client";
import { Input } from "@/components/ui/Input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/Select";
import type { IndicatorSpec } from "@/lib/api/types";
import type { ExprNode } from "@/lib/strategy/builder-state";

const FIELDS = ["close", "open", "high", "low", "volume"] as const;

export function ExpressionPicker({
  value,
  onChange,
  indicators,
  params,
}: {
  value: ExprNode;
  onChange: (v: ExprNode) => void;
  indicators: IndicatorSpec[];
  params: string[];
}) {
  const kind = value.kind;

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select
        value={kind}
        onValueChange={(k) => {
          if (k === "const") onChange({ kind: "const", value: 0 });
          else if (k === "field") onChange({ kind: "field", field: "close" });
          else if (k === "param") onChange({ kind: "param", name: params[0] ?? "" });
          else
            onChange({
              kind: "indicator",
              fn: indicators[0]?.name ?? "SMA",
              args: [
                { kind: "field", field: "close" },
                { kind: "const", value: 20 },
              ],
            });
        }}
      >
        <SelectTrigger className="w-32">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="field">field</SelectItem>
          <SelectItem value="indicator">indicator</SelectItem>
          <SelectItem value="const">constant</SelectItem>
          <SelectItem value="param" disabled={params.length === 0}>
            parameter
          </SelectItem>
        </SelectContent>
      </Select>

      {value.kind === "const" && (
        <Input
          type="number"
          step="any"
          className="w-32"
          value={value.value}
          onChange={(e) => onChange({ kind: "const", value: parseFloat(e.target.value || "0") })}
        />
      )}
      {value.kind === "field" && (
        <Select
          value={value.field}
          onValueChange={(v) => onChange({ kind: "field", field: v as (typeof FIELDS)[number] })}
        >
          <SelectTrigger className="w-28">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {FIELDS.map((f) => (
              <SelectItem key={f} value={f}>
                {f}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}
      {value.kind === "param" && (
        <Select value={value.name} onValueChange={(v) => onChange({ kind: "param", name: v })}>
          <SelectTrigger className="w-32">
            <SelectValue placeholder="$param" />
          </SelectTrigger>
          <SelectContent>
            {params.map((p) => (
              <SelectItem key={p} value={p}>
                ${p}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}
      {value.kind === "indicator" && (
        <IndicatorInline
          value={value}
          onChange={onChange}
          indicators={indicators}
          params={params}
        />
      )}
    </div>
  );
}

function IndicatorInline({
  value,
  onChange,
  indicators,
  params,
}: {
  value: Extract<ExprNode, { kind: "indicator" }>;
  onChange: (v: ExprNode) => void;
  indicators: IndicatorSpec[];
  params: string[];
}) {
  const spec = indicators.find((i) => i.name === value.fn);
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select value={value.fn} onValueChange={(fn) => onChange({ ...value, fn })}>
        <SelectTrigger className="w-32">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {indicators.map((i) => (
            <SelectItem key={i.name} value={i.name}>
              {i.name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <span className="text-text-muted">(</span>
      {value.args.map((a, idx) => (
        <ExpressionPicker
          key={idx}
          value={a as ExprNode}
          onChange={(next) => {
            const newArgs = [...value.args];
            newArgs[idx] = next;
            onChange({ ...value, args: newArgs });
          }}
          indicators={indicators}
          params={params}
        />
      ))}
      <span className="text-text-muted">)</span>
      {spec && <span className="text-text-muted text-xs">{spec.category}</span>}
    </div>
  );
}
