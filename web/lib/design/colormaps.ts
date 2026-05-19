import { extent } from "d3-array";
import { rgb } from "d3-color";
import { interpolateRgb } from "d3-interpolate";
import { scaleLinear, scaleSequential, type ScaleLinear, type ScaleSequential } from "d3-scale";

export type ColormapKind = "diverging" | "sequential-good" | "sequential-bad";

export type Colormap = {
  /** Background fill for a cell. */
  fill: (v: number | null | undefined) => string;
  /** Black or white based on the fill's perceived luminance. */
  textColor: (v: number | null | undefined) => string;
  /** Numeric min/max used by the scale (NaN-stripped). */
  domain: [number, number];
  /** Whether any finite values were found. */
  hasData: boolean;
};

const COLORS = {
  good: "#16a34a", // green-600
  mid: "#e5e7eb", // gray-200
  bad: "#dc2626", // red-600
  empty: "#f3f4f6", // gray-100  — for NaN
} as const;

const TEXT_LIGHT = "#f9fafb"; // gray-50
const TEXT_DARK = "#111827"; // gray-900

function relativeLuminance(color: string): number {
  // ITU-R BT.709
  const c = rgb(color);
  return (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) / 255;
}

function pickTextColor(bg: string): string {
  return relativeLuminance(bg) > 0.55 ? TEXT_DARK : TEXT_LIGHT;
}

function makeScale(
  finite: number[],
  kind: ColormapKind,
): ScaleLinear<string, string> | ScaleSequential<string> {
  const [min, max] = extent(finite) as [number, number];
  if (kind === "diverging") {
    const absMax = Math.max(Math.abs(min), Math.abs(max));
    return scaleLinear<string>()
      .domain([-absMax, 0, absMax])
      .range([COLORS.bad, COLORS.mid, COLORS.good])
      .interpolate(interpolateRgb)
      .clamp(true);
  }
  if (kind === "sequential-bad") {
    // Higher absolute value = worse. Used for max_dd which is ≤ 0.
    // Map [most-negative, least-negative] → [red, light].
    return scaleSequential<string>()
      .domain([min, max])
      .interpolator(interpolateRgb(COLORS.bad, COLORS.mid))
      .clamp(true);
  }
  // sequential-good: low → mid grey, high → green
  return scaleSequential<string>()
    .domain([min, max])
    .interpolator(interpolateRgb(COLORS.mid, COLORS.good))
    .clamp(true);
}

export function buildColormap(
  values: (number | null | undefined)[],
  kind: ColormapKind = "diverging",
): Colormap {
  const finite = values.filter((v): v is number => v != null && Number.isFinite(v));

  if (finite.length === 0) {
    return {
      fill: () => COLORS.empty,
      textColor: () => TEXT_DARK,
      domain: [0, 0],
      hasData: false,
    };
  }

  const scale = makeScale(finite, kind);
  const [d0, d1] = scale.domain() as [number, number];
  const domain: [number, number] = [d0, d1];

  const fill = (v: number | null | undefined): string => {
    if (v == null || !Number.isFinite(v)) return COLORS.empty;
    return scale(v);
  };
  const textColor = (v: number | null | undefined): string => {
    if (v == null || !Number.isFinite(v)) return TEXT_DARK;
    return pickTextColor(scale(v));
  };

  return { fill, textColor, domain, hasData: true };
}

// ---------------------------------------------------------------------------
// KPI metadata: format + which colormap kind to use
// ---------------------------------------------------------------------------

const PERCENT_KPIS = new Set([
  "cagr",
  "total_return",
  "annualized_return",
  "max_dd",
  "avg_dd",
  "win_rate",
]);
const INT_KPIS = new Set(["n_trades"]);
const DAYS_KPIS = new Set(["dd_duration_days"]);
const SEQUENTIAL_BAD_KPIS = new Set(["max_dd", "avg_dd"]);
const SEQUENTIAL_GOOD_KPIS = new Set(["dd_duration_days", "win_rate", "profit_factor", "n_trades"]);

export function colormapKindFor(kpi: string): ColormapKind {
  if (SEQUENTIAL_BAD_KPIS.has(kpi)) return "sequential-bad";
  if (SEQUENTIAL_GOOD_KPIS.has(kpi)) return "sequential-good";
  return "diverging";
}

export function formatKpiValue(kpi: string, v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return "";
  if (PERCENT_KPIS.has(kpi)) return `${(v * 100).toFixed(1)}%`;
  if (INT_KPIS.has(kpi) || DAYS_KPIS.has(kpi)) return String(Math.round(v));
  return v.toFixed(2);
}
