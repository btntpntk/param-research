import { scaleLinear } from "d3-scale";
import { extent } from "d3-array";

export type ColormapKind = "diverging" | "sequential";

export function buildColormap(
  values: (number | null | undefined)[],
  kind: ColormapKind = "diverging",
) {
  const finite = values.filter((v): v is number => v != null && Number.isFinite(v));
  const [min, max] = extent(finite);
  if (min == null || max == null) return (_v: number | null | undefined) => "var(--color-heat-mid)";
  if (kind === "sequential") {
    const scale = scaleLinear<string>()
      .domain([min, max])
      .range(["var(--color-heat-mid)", "var(--color-heat-pos)"]);
    return (v: number | null | undefined) =>
      v == null || !Number.isFinite(v) ? "var(--color-surface-3)" : scale(v);
  }
  const absMax = Math.max(Math.abs(min), Math.abs(max));
  const scale = scaleLinear<string>()
    .domain([-absMax, 0, absMax])
    .range(["var(--color-heat-neg)", "var(--color-heat-mid)", "var(--color-heat-pos)"]);
  return (v: number | null | undefined) =>
    v == null || !Number.isFinite(v) ? "var(--color-surface-3)" : scale(v);
}
