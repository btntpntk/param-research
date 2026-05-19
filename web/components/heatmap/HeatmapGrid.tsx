"use client";
import { useMemo } from "react";
import type { HeatmapRow } from "@/lib/api/heatmap";
import { buildColormap, type ColormapKind } from "@/lib/design/colormaps";

export type GridProps = {
  rows: HeatmapRow[];
  xParam: string;
  yParam: string;
  kpi: string;
  kind?: ColormapKind;
  onCellClick?: (combo_id: number, params: Record<string, number>) => void;
};

export function HeatmapGrid({
  rows,
  xParam,
  yParam,
  kpi,
  kind = "diverging",
  onCellClick,
}: GridProps) {
  const { xs, ys, valueByXY, paramsByXY } = useMemo(() => {
    const xSet = new Set<number>();
    const ySet = new Set<number>();
    const v = new Map<string, number | null>();
    const p = new Map<string, Record<string, number>>();
    for (const r of rows) {
      const x = r[`param_${xParam}`] as number;
      const y = r[`param_${yParam}`] as number;
      if (x == null || y == null) continue;
      xSet.add(x);
      ySet.add(y);
      v.set(`${x}|${y}`, (r[`kpi_${kpi}`] as number | null) ?? null);
      const params: Record<string, number> = {};
      for (const key of Object.keys(r)) {
        if (key.startsWith("param_")) params[key.slice(6)] = r[key as `param_${string}`] as number;
      }
      p.set(`${x}|${y}`, params);
    }
    return {
      xs: [...xSet].sort((a, b) => a - b),
      ys: [...ySet].sort((a, b) => a - b),
      valueByXY: v,
      paramsByXY: p,
    };
  }, [rows, xParam, yParam, kpi]);

  const colorFor = useMemo(
    () =>
      buildColormap(
        rows.map((r) => r[`kpi_${kpi}`] as number | null),
        kind,
      ),
    [rows, kpi, kind],
  );

  const cellSize = 40;
  const padLeft = 70;
  const padTop = 30;
  const width = padLeft + xs.length * cellSize + 10;
  const height = padTop + ys.length * cellSize + 10;
  if (xs.length === 0 || ys.length === 0)
    return <p className="text-text-muted">Not enough data to render.</p>;

  return (
    <svg
      width={width}
      height={height}
      role="img"
      aria-label={`Heatmap of ${kpi} over ${xParam} and ${yParam}`}
    >
      {xs.map((x, ix) => (
        <text
          key={`x-${x}`}
          x={padLeft + ix * cellSize + cellSize / 2}
          y={padTop - 6}
          textAnchor="middle"
          fontSize="10"
          fill="var(--color-text-muted)"
        >
          {x}
        </text>
      ))}
      {ys.map((y, iy) => (
        <text
          key={`y-${y}`}
          x={padLeft - 6}
          y={padTop + iy * cellSize + cellSize / 2 + 4}
          textAnchor="end"
          fontSize="10"
          fill="var(--color-text-muted)"
        >
          {y}
        </text>
      ))}
      {ys.map((y, iy) =>
        xs.map((x, ix) => {
          const v = valueByXY.get(`${x}|${y}`);
          return (
            <g
              key={`${x}-${y}`}
              transform={`translate(${padLeft + ix * cellSize}, ${padTop + iy * cellSize})`}
            >
              <rect
                width={cellSize - 1}
                height={cellSize - 1}
                fill={colorFor(v ?? null)}
                stroke="var(--color-border)"
                style={{ cursor: onCellClick ? "pointer" : "default" }}
                onClick={() => {
                  if (!onCellClick) return;
                  const cellParams = paramsByXY.get(`${x}|${y}`);
                  if (cellParams) {
                    const row = rows.find(
                      (r) => r[`param_${xParam}`] === x && r[`param_${yParam}`] === y,
                    );
                    if (row) onCellClick(row.combo_id, cellParams);
                  }
                }}
              >
                <title>{`${xParam}=${x}, ${yParam}=${y}, ${kpi}=${v ?? "NaN"}`}</title>
              </rect>
              <text
                x={cellSize / 2}
                y={cellSize / 2 + 3}
                textAnchor="middle"
                fontSize="9"
                fill="var(--color-text)"
              >
                {v == null || !Number.isFinite(v) ? "" : v.toFixed(2)}
              </text>
            </g>
          );
        }),
      )}
    </svg>
  );
}
