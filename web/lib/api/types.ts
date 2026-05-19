import { z } from "zod";

export const TickerStatus = z.object({
  last_fetched: z.string().nullable(),
  rows: z.number().int().nonnegative(),
  error: z.string().nullable(),
});
export type TickerStatus = z.infer<typeof TickerStatus>;

export const DataStatus = z.object({
  configured: z.number().int(),
  loaded: z.number().int(),
  errored: z.number().int(),
  unloaded: z.number().int(),
  tickers: z.record(z.string(), TickerStatus),
});
export type DataStatus = z.infer<typeof DataStatus>;

export const Universe = z.object({ tickers: z.array(z.string()) });
export type Universe = z.infer<typeof Universe>;

export const IndicatorSpec = z.object({
  name: z.string(),
  category: z.string(),
  inputs: z.array(z.object({ name: z.string(), kind: z.string() })),
  params: z.array(
    z.object({
      name: z.string(),
      type: z.enum(["int", "float"]),
      default: z.number(),
      range: z.tuple([z.number(), z.number()]),
    }),
  ),
  outputs: z.array(z.string()),
});
export type IndicatorSpec = z.infer<typeof IndicatorSpec>;

export const ComparisonOp = z.enum([">", "<", ">=", "<=", "==", "crosses_above", "crosses_below"]);
export type ComparisonOp = z.infer<typeof ComparisonOp>;

export const FieldName = z.enum(["open", "high", "low", "close", "volume"]);

export const IndicatorCall = z.object({
  fn: z.string(),
  args: z.array(z.union([z.number(), z.string()])),
});

export const Expression = z.union([z.number(), z.string(), IndicatorCall]);

export const Comparison = z.object({
  lhs: Expression,
  op: ComparisonOp,
  rhs: Expression,
});

export const BuiltinExit = z.object({
  type: z.enum(["stop_loss", "take_profit"]),
  pct: z.number(),
});

export const Group: z.ZodType<{
  op: "AND" | "OR";
  conditions: Condition[];
}> = z.lazy(() =>
  z.object({
    op: z.enum(["AND", "OR"]),
    conditions: z.array(Condition),
  }),
);
export const Condition = z.union([Comparison, BuiltinExit, Group]);
export type Condition =
  | z.infer<typeof Comparison>
  | z.infer<typeof BuiltinExit>
  | { op: "AND" | "OR"; conditions: Condition[] };

export const Parameter = z.object({
  name: z.string(),
  type: z.enum(["int", "float"]),
  default: z.number(),
  range: z.tuple([z.number(), z.number(), z.number()]),
});

export const Sizing = z.object({
  type: z.enum(["fixed_cash", "pct_equity", "vol_target"]),
  value: z.number().positive(),
});

export const Execution = z.object({
  commission_pct: z.number().nonnegative(),
  slippage_bps: z.number().nonnegative(),
  fill: z.literal("next_open"),
  sizing: Sizing,
});

export const Strategy = z.object({
  name: z.string(),
  description: z.string().optional().default(""),
  universe: z.union([z.array(z.string()), z.literal("SET100")]),
  parameters: z.array(Parameter).default([]),
  entry_rules: Group,
  exit_rules: Group,
  execution: Execution,
});
export type Strategy = z.infer<typeof Strategy>;

export const StoredStrategy = Strategy.extend({ id: z.string() });
export type StoredStrategy = z.infer<typeof StoredStrategy>;

export const Kpis = z
  .object({
    cagr: z.number().nullable(),
    total_return: z.number().nullable(),
    annualized_return: z.number().nullable(),
    sharpe: z.number().nullable(),
    sortino: z.number().nullable(),
    calmar: z.number().nullable(),
    max_dd: z.number().nullable(),
    avg_dd: z.number().nullable(),
    dd_duration_days: z.number().nullable(),
    win_rate: z.number().nullable(),
    profit_factor: z.number().nullable(),
    avg_win: z.number().nullable(),
    avg_loss: z.number().nullable(),
    expectancy: z.number().nullable(),
    n_trades: z.number().int().nonnegative(),
  })
  .partial();
export type Kpis = z.infer<typeof Kpis>;
