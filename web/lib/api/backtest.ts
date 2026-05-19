import { apiFetch } from "./client";
import { Kpis, Strategy } from "./types";
import { z } from "zod";

export type BacktestMode = "per_symbol" | "portfolio";

export const BacktestResponse = z.object({
  mode: z.enum(["per_symbol", "portfolio"]),
  kpis: Kpis,
  per_symbol: z.record(z.string(), Kpis).nullable(),
  equity_curve: z.array(z.object({ date: z.string(), value: z.number() })),
});
export type BacktestResponse = z.infer<typeof BacktestResponse>;

export const runBacktest = (body: {
  strategy: Strategy;
  params: Record<string, number>;
  mode: BacktestMode;
}) => apiFetch<unknown>("/backtest", { method: "POST", json: body }).then(BacktestResponse.parse);
