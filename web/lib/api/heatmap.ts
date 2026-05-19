import { parquetReadObjects } from "hyparquet";
import { fetchHeatmapBytes } from "./jobs";

export type HeatmapRow = {
  combo_id: number;
  window: string;
  [k: `param_${string}`]: number;
  [k: `kpi_${string}`]: number | null;
};

/** Parquet INT64 columns decode as BigInt in hyparquet. The downstream heatmap
 * code does `(a, b) => a - b` in Array.sort, which throws for BigInt. SET100
 * combo IDs and parameter values fit comfortably in Number, so coerce here in
 * one spot rather than scattering Number(x) calls across components.
 */
function coerceBigInts(row: Record<string, unknown>): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(row)) {
    out[k] = typeof v === "bigint" ? Number(v) : v;
  }
  return out;
}

export async function fetchHeatmap(jobId: string): Promise<HeatmapRow[]> {
  const buf = await fetchHeatmapBytes(jobId);
  const rows = (await parquetReadObjects({ file: buf })) as Record<string, unknown>[];
  return rows.map(coerceBigInts) as HeatmapRow[];
}
