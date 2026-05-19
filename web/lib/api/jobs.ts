import { apiFetch } from "./client";
import { z } from "zod";

export const JobMeta = z.object({
  id: z.string(),
  type: z.string(),
  created_at: z.string(),
  status: z.enum(["queued", "running", "completed", "cancelled", "interrupted", "error"]),
  duration_seconds: z.number(),
  strategy_snapshot: z.record(z.string(), z.unknown()),
  param_grid: z.record(
    z.string(),
    z.object({ start: z.number(), stop: z.number(), step: z.number() }),
  ),
  walk_forward: z.record(z.string(), z.unknown()),
  universe_snapshot: z.array(z.string()),
  data_snapshot_hash: z.string(),
  engine_version: z.string(),
  totals: z.object({ combos: z.number(), completed: z.number(), failed: z.number() }),
  summary: z.unknown().nullable(),
});
export type JobMeta = z.infer<typeof JobMeta>;

export const listJobs = () =>
  apiFetch<unknown>("/jobs").then((d) => z.object({ jobs: z.array(JobMeta) }).parse(d).jobs);

export const getJob = (id: string) =>
  apiFetch<unknown>(`/jobs/${encodeURIComponent(id)}`).then(JobMeta.parse);

export const cancelJob = (id: string) =>
  apiFetch<{ ok: boolean }>(`/jobs/${encodeURIComponent(id)}`, { method: "DELETE" });

export const fetchHeatmapBytes = (id: string) =>
  apiFetch<ArrayBuffer>(`/jobs/${encodeURIComponent(id)}/heatmap`);
