"use client";
import { useMemo } from "react";
import type { HeatmapRow } from "@/lib/api/heatmap";
import {
  buildColormap,
  colormapKindFor,
  formatKpiValue,
  type ColormapKind,
} from "@/lib/design/colormaps";

export type GridProps = {
  rows: HeatmapRow[];
  xParam: string;
  yParam: string;
  kpi: string;
  /** If omitted, derived from the KPI's semantics (max_dd → sequential-bad, etc.). */
  kind?: ColormapKind;
  onCellClick?: (combo_id: number, params: Record<string, number>) => void;
};

const CELL = 44;
const PAD_LEFT = 78;
const PAD_TOP = 36;
const LEGEND_HEIGHT = 32;
const LEGEND_PAD = 12;

export function HeatmapGrid({ rows, xParam, yParam, kpi, kind, onCellClick }: GridProps) {
  const resolvedKind = kind ?? colormapKindFor(kpi);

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

  const cmap = useMemo(
    () =>
      buildColormap(
        rows.map((r) => r[`kpi_${kpi}`] as number | null),
        resolvedKind,
      ),
    [rows, kpi, resolvedKind],
  );

  if (xs.length === 0 || ys.length === 0)
    return <p className="text-text-muted">Not enough data to render.</p>;

  const gridWidth = PAD_LEFT + xs.length * CELL + 10;
  const gridHeight = PAD_TOP + ys.length * CELL + 10;
  const totalHeight = gridHeight + LEGEND_PAD + LEGEND_HEIGHT;

  return (
    <svg
      width={gridWidth}
      height={totalHeight}
      role="img"
      aria-label={`Heatmap of ${kpi} over ${xParam} and ${yParam}`}
    >
      {/* axis labels */}
      <text
        x={PAD_LEFT - 8}
        y={PAD_TOP - 18}
        textAnchor="end"
        fontSize="11"
        fontWeight="600"
        fill="var(--color-text-muted)"
      >
        {yParam} ↓
      </text>
      <text
        x={PAD_LEFT + (xs.length * CELL) / 2}
        y={PAD_TOP - 18}
        textAnchor="middle"
        fontSize="11"
        fontWeight="600"
        fill="var(--color-text-muted)"
      >
        {xParam} →
      </text>

      {xs.map((x, ix) => (
        <text
          key={`x-${x}`}
          x={PAD_LEFT + ix * CELL + CELL / 2}
          y={PAD_TOP - 4}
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
          x={PAD_LEFT - 6}
          y={PAD_TOP + iy * CELL + CELL / 2 + 4}
          textAnchor="end"
          fontSize="10"
          fill="var(--color-text-muted)"
        >
          {y}
        </text>
      ))}

      {/* cells */}
      {ys.map((y, iy) =>
        xs.map((x, ix) => {
          const v = valueByXY.get(`${x}|${y}`);
          const fill = cmap.fill(v ?? null);
          const text = cmap.textColor(v ?? null);
          const label = formatKpiValue(kpi, v ?? null);
          return (
            <g
              key={`${x}-${y}`}
              transform={`translate(${PAD_LEFT + ix * CELL}, ${PAD_TOP + iy * CELL})`}
            >
              <rect
                width={CELL - 1}
                height={CELL - 1}
                fill={fill}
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
                <title>{`${xParam}=${x}, ${yParam}=${y}, ${kpi}=${label || "NaN"}`}</title>
              </rect>
              <text
                x={CELL / 2}
                y={CELL / 2 + 4}
                textAnchor="middle"
                fontSize="11"
                fontWeight="500"
                fill={text}
                style={{ pointerEvents: "none" }}
              >
                {label}
              </text>
            </g>
          );
        }),
      )}

      {/* legend */}
      <ColorLegend
        x={PAD_LEFT}
        y={gridHeight + LEGEND_PAD}
        width={Math.max(160, Math.min(xs.length * CELL, 360))}
        kpi={kpi}
        kind={resolvedKind}
        cmap={cmap}
      />
    </svg>
  );
}

/* -------------------------------------------------------------------------- */
/* Legend                                                                     */
/* -------------------------------------------------------------------------- */

function ColorLegend({
  x,
  y,
  width,
  kpi,
  kind,
  cmap,
}: {
  x: number;
  y: number;
  width: number;
  kpi: string;
  kind: ColormapKind;
  cmap: ReturnType<typeof buildColormap>;
}) {
  if (!cmap.hasData) return null;

  const stops = 12;
  const [d0, d1] = cmap.domain;
  const domain: [number, number] = [d0, d1];
  const step = (domain[1] - domain[0]) / stops;
  const cellW = width / stops;

  // Always show min and max. For diverging metrics that cross zero, also pin
  // a "0" tick at its actual position so the user can tell which side of the
  // gradient is positive vs negative without doing arithmetic.
  const ticks: { value: number; x: number }[] = [
    { value: domain[0], x: 0 },
    { value: domain[1], x: width },
  ];
  if (kind === "diverging" && domain[0] < 0 && domain[1] > 0) {
    const zeroX = ((0 - domain[0]) / (domain[1] - domain[0])) * width;
    ticks.splice(1, 0, { value: 0, x: zeroX });
  } else {
    ticks.splice(1, 0, { value: (domain[0] + domain[1]) / 2, x: width / 2 });
  }

  return (
    <g transform={`translate(${x}, ${y})`}>
      {Array.from({ length: stops }).map((_, i) => {
        const value = domain[0] + step * (i + 0.5);
        return (
          <rect
            key={i}
            x={i * cellW}
            y={0}
            width={cellW + 0.5}
            height={10}
            fill={cmap.fill(value)}
          />
        );
      })}
      <rect x={0} y={0} width={width} height={10} fill="none" stroke="var(--color-border)" />
      {ticks.map((t, idx) => (
        <g key={`tick-${idx}`}>
          <line
            x1={t.x}
            x2={t.x}
            y1={10}
            y2={14}
            stroke="var(--color-text-muted)"
            strokeWidth={1}
          />
          <text
            x={Math.max(0, Math.min(width, t.x))}
            y={24}
            textAnchor={idx === 0 ? "start" : idx === ticks.length - 1 ? "end" : "middle"}
            fontSize="10"
            fill="var(--color-text-muted)"
          >
            {formatKpiValue(kpi, t.value)}
          </text>
        </g>
      ))}
    </g>
  );
}
