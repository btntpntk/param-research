import { parquetReadObjects } from "hyparquet";
import { fetchHeatmapBytes } from "./jobs";

export type HeatmapRow = {
  combo_id: number;
  window: string;
  [k: `param_${string}`]: number;
  [k: `kpi_${string}`]: number | null;
};

export async function fetchHeatmap(jobId: string): Promise<HeatmapRow[]> {
  const buf = await fetchHeatmapBytes(jobId);
  const rows = await parquetReadObjects({ file: buf });
  return rows as HeatmapRow[];
}
