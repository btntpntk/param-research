import type { ComparisonOp } from "@/lib/api/types";

export type ParamType = "int" | "float";
export type SizingType = "fixed_cash" | "pct_equity" | "vol_target";
export type FieldName = "open" | "high" | "low" | "close" | "volume";

export type ExprNode =
  | { kind: "const"; value: number }
  | { kind: "field"; field: FieldName }
  | { kind: "param"; name: string }
  | {
      kind: "indicator";
      fn: string;
      args: (
        | ExprNode
        | { kind: "param"; name: string }
        | { kind: "field"; field: FieldName }
        | { kind: "const"; value: number }
      )[];
    };

export type ConditionNode =
  | { kind: "cmp"; id: string; lhs: ExprNode; op: ComparisonOp; rhs: ExprNode }
  | { kind: "exit"; id: string; type: "stop_loss" | "take_profit"; pct: number }
  | { kind: "group"; id: string; op: "AND" | "OR"; conditions: ConditionNode[] };

export type BuilderParam = {
  name: string;
  type: ParamType;
  default: number;
  range: [number, number, number];
};

export type BuilderExecution = {
  commission_pct: number;
  slippage_bps: number;
  sizing: { type: SizingType; value: number };
};

export type BuilderState = {
  name: string;
  description: string;
  universe: "SET100" | string[];
  parameters: BuilderParam[];
  entry: ConditionNode;
  exit: ConditionNode;
  execution: BuilderExecution;
};

export const newId = () => Math.random().toString(36).slice(2, 10);

export const emptyState: BuilderState = {
  name: "Untitled strategy",
  description: "",
  universe: "SET100",
  parameters: [],
  entry: { kind: "group", id: newId(), op: "AND", conditions: [] },
  exit: { kind: "group", id: newId(), op: "OR", conditions: [] },
  execution: {
    commission_pct: 0.15,
    slippage_bps: 5,
    sizing: { type: "pct_equity", value: 10 },
  },
};
