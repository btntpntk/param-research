import type { Strategy } from "@/lib/api/types";
import type { BuilderState, ConditionNode, ExprNode } from "./builder-state";

function exprToJson(e: ExprNode): unknown {
  switch (e.kind) {
    case "const":
      return e.value;
    case "field":
      return e.field;
    case "param":
      return `$${e.name}`;
    case "indicator":
      return { fn: e.fn, args: e.args.map(exprToJson) };
  }
}

function condToJson(c: ConditionNode): unknown {
  switch (c.kind) {
    case "cmp":
      return { lhs: exprToJson(c.lhs), op: c.op, rhs: exprToJson(c.rhs) };
    case "exit":
      return { type: c.type, pct: c.pct };
    case "group":
      return { op: c.op, conditions: c.conditions.map(condToJson) };
  }
}

export function compileToJson(s: BuilderState): Strategy {
  return {
    name: s.name,
    description: s.description,
    universe: s.universe,
    parameters: s.parameters,
    entry_rules: condToJson(s.entry) as Strategy["entry_rules"],
    exit_rules: condToJson(s.exit) as Strategy["exit_rules"],
    execution: {
      commission_pct: s.execution.commission_pct,
      slippage_bps: s.execution.slippage_bps,
      fill: "next_open",
      sizing: s.execution.sizing,
    },
  };
}
