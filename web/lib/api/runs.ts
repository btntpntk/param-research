import { apiFetch } from "./client";
import { z } from "zod";

export const RunRecord = z.object({
  id: z.string(),
  type: z.enum(["backtest", "optimization"]),
  created_at: z.string(),
  strategy_id: z.string(),
  status: z.string(),
});
export type RunRecord = z.infer<typeof RunRecord>;

export const listRuns = () =>
  apiFetch<unknown>("/runs").then((d) => z.object({ runs: z.array(RunRecord) }).parse(d).runs);

export const getRun = (id: string) =>
  apiFetch<Record<string, unknown>>(`/runs/${encodeURIComponent(id)}`);
