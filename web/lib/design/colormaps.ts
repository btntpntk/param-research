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
  min: number,
  max: number,
  kind: ColormapKind,
): ScaleLinear<string, string> | ScaleSequential<string> {
  // Degenerate range — single-value heatmap. scaleLinear collapses; nudge the
  // domain so callers still get a valid color (the mid neutral).
  if (min === max) {
    const epsilon = Math.abs(min) > 0 ? Math.abs(min) * 1e-9 : 1e-9;
    return scaleLinear<string>()
      .domain([min - epsilon, min + epsilon])
      .range([COLORS.mid, COLORS.mid]);
  }

  if (kind === "sequential-bad") {
    // Lower (more negative) = worse. e.g. max_dd in [-0.5, -0.05] → red→mid.
    return scaleSequential<string>()
      .domain([min, max])
      .interpolator(interpolateRgb(COLORS.bad, COLORS.mid))
      .clamp(true);
  }
  if (kind === "sequential-good") {
    // Higher = better. e.g. win_rate, n_trades → mid→green.
    return scaleSequential<string>()
      .domain([min, max])
      .interpolator(interpolateRgb(COLORS.mid, COLORS.good))
      .clamp(true);
  }

  // diverging — normalize to the actual data range, not a symmetric range
  // around zero. Three cases:
  //  1. All positive    → degrade to mid→green, full spectrum on the good side
  //  2. All negative    → degrade to red→mid, full spectrum on the bad side
  //  3. Crosses zero    → 3-stop red→mid(at 0)→green, asymmetric but with 0
  //                       still pinned as the neutral midpoint
  if (min >= 0) {
    return scaleSequential<string>()
      .domain([min, max])
      .interpolator(interpolateRgb(COLORS.mid, COLORS.good))
      .clamp(true);
  }
  if (max <= 0) {
    return scaleSequential<string>()
      .domain([min, max])
      .interpolator(interpolateRgb(COLORS.bad, COLORS.mid))
      .clamp(true);
  }
  return scaleLinear<string>()
    .domain([min, 0, max])
    .range([COLORS.bad, COLORS.mid, COLORS.good])
    .interpolate(interpolateRgb)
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

  const [min, max] = extent(finite) as [number, number];
  const scale = makeScale(min, max, kind);
  const domain: [number, number] = [min, max];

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

/** Strip _mean / _median suffix so per-symbol-aggregated KPIs get the same
 * treatment as the canonical name (e.g. cagr_median formats as a percent). */
function baseKpi(kpi: string): string {
  if (kpi.endsWith("_mean")) return kpi.slice(0, -"_mean".length);
  if (kpi.endsWith("_median")) return kpi.slice(0, -"_median".length);
  return kpi;
}

export function colormapKindFor(kpi: string): ColormapKind {
  const base = baseKpi(kpi);
  if (SEQUENTIAL_BAD_KPIS.has(base)) return "sequential-bad";
  if (SEQUENTIAL_GOOD_KPIS.has(base)) return "sequential-good";
  return "diverging";
}

export function formatKpiValue(kpi: string, v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return "";
  const base = baseKpi(kpi);
  if (PERCENT_KPIS.has(base)) return `${(v * 100).toFixed(1)}%`;
  if (INT_KPIS.has(base) || DAYS_KPIS.has(base)) return String(Math.round(v));
  return v.toFixed(2);
}
