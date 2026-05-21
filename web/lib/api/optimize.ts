import { apiFetch } from "./client";
import { Strategy } from "./types";
import { z } from "zod";

export type AxisSpec = { start: number; stop: number; step: number };
export type ParamGrid = Record<string, AxisSpec>;
export type WalkForward = {
  enabled: boolean;
  train_years?: number;
  test_years?: number;
  step_months?: number;
};

const SubmitResponse = z.object({ job_id: z.string() });

export const submitOptimize = (body: {
  strategy: Strategy;
  mode: "per_symbol" | "portfolio";
  param_grid: ParamGrid;
  walk_forward: WalkForward;
  metric_for_selection: string;
  /** Subset of loaded tickers. Omit / empty → full universe. */
  tickers?: string[];
}) => apiFetch<unknown>("/optimize", { method: "POST", json: body }).then(SubmitResponse.parse);
