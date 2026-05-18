from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd

from engine.indicators.api import IndicatorRegistry, RegistryError
from engine.strategy.errors import CompileError, Err, Ok, Result
from engine.strategy.model import (
    BuiltinExit,
    Comparison,
    Group,
    IndicatorCall,
    Strategy,
)

_VALID_FIELDS = {"open", "high", "low", "close", "volume"}


@dataclass(frozen=True)
class CompilerContext:
    df: pd.DataFrame
    params: dict[str, int | float]
    registry: IndicatorRegistry


def _resolve_arg(arg: Any, ctx: CompilerContext) -> Any:
    if isinstance(arg, str) and arg.startswith("$"):
        name = arg[1:]
        if name not in ctx.params:
            raise CompileError(
                code="UNKNOWN_PARAMETER",
                message=f"Parameter ${name} is not declared",
                details={"name": name},
            )
        return ctx.params[name]
    if isinstance(arg, str) and arg in _VALID_FIELDS:
        return ctx.df[arg].to_numpy()
    return arg


def evaluate_expression(expr: Any, ctx: CompilerContext) -> npt.NDArray[np.floating[Any]]:
    n = len(ctx.df)
    if isinstance(expr, IndicatorCall):
        try:
            spec = ctx.registry.get(expr.fn)
        except RegistryError as exc:
            raise CompileError(
                code="UNKNOWN_INDICATOR",
                message=f"Indicator {expr.fn!r} is not registered",
                details={"fn": expr.fn},
            ) from exc
        resolved = [_resolve_arg(a, ctx) for a in expr.args]
        positional = [a for a in resolved if isinstance(a, np.ndarray)]
        scalars = [a for a in resolved if not isinstance(a, np.ndarray)]
        if len(positional) != len(spec.inputs):
            raise CompileError(
                code="ARITY_MISMATCH",
                message=f"{expr.fn} expects {len(spec.inputs)} inputs",
                details={"fn": expr.fn},
            )
        kwargs = {p.name: s for p, s in zip(spec.params, scalars, strict=False)}
        try:
            out = spec.fn(*positional, **kwargs)
        except Exception as exc:
            raise CompileError(
                code="INDICATOR_EVAL_FAILED",
                message=f"{expr.fn} raised: {exc}",
                details={"fn": expr.fn},
            ) from exc
        arr = np.asarray(out, dtype=float)
        if arr.ndim == 2:
            arr = arr[:, 0]
        if arr.shape[0] != n:
            raise CompileError(
                code="LENGTH_MISMATCH",
                message=f"{expr.fn} output length {arr.shape[0]} != {n}",
                details={"fn": expr.fn},
            )
        return arr
    if isinstance(expr, str):
        if expr.startswith("$"):
            name = expr[1:]
            if name not in ctx.params:
                raise CompileError(
                    code="UNKNOWN_PARAMETER",
                    message=f"Parameter ${name} is not declared",
                    details={"name": name},
                )
            return np.full(n, float(ctx.params[name]))
        if expr not in _VALID_FIELDS:
            raise CompileError(
                code="UNKNOWN_FIELD",
                message=f"Unknown field {expr!r}",
                details={"name": expr},
            )
        return ctx.df[expr].to_numpy().astype(float, copy=False)
    if isinstance(expr, (int, float)):
        return np.full(n, float(expr))
    raise CompileError(
        code="UNSUPPORTED_EXPRESSION",
        message=f"Unsupported expression type: {type(expr).__name__}",
        details={},
    )


_OPS = {
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
}


def _crosses(
    prev_lhs: npt.NDArray[np.floating[Any]],
    prev_rhs: npt.NDArray[np.floating[Any]],
    lhs: npt.NDArray[np.floating[Any]],
    rhs: npt.NDArray[np.floating[Any]],
    *,
    above: bool,
) -> npt.NDArray[np.bool_]:
    n = len(lhs)
    out = np.zeros(n, dtype=bool)
    if above:
        out[1:] = (prev_lhs[1:] <= prev_rhs[1:]) & (lhs[1:] > rhs[1:])
    else:
        out[1:] = (prev_lhs[1:] >= prev_rhs[1:]) & (lhs[1:] < rhs[1:])
    return out


def evaluate_comparison(cmp: Comparison, ctx: CompilerContext) -> npt.NDArray[np.bool_]:
    lhs = evaluate_expression(cmp.lhs, ctx)
    rhs = evaluate_expression(cmp.rhs, ctx)
    if cmp.op in _OPS:
        return np.asarray(_OPS[cmp.op](lhs, rhs), dtype=bool)
    if cmp.op == "crosses_above":
        return _crosses(np.roll(lhs, 1), np.roll(rhs, 1), lhs, rhs, above=True)
    if cmp.op == "crosses_below":
        return _crosses(np.roll(lhs, 1), np.roll(rhs, 1), lhs, rhs, above=False)
    raise CompileError(
        code="UNKNOWN_OPERATOR",
        message=f"Operator {cmp.op!r} is not supported",
        details={"op": cmp.op},
    )


def evaluate_group(group: Group, ctx: CompilerContext) -> npt.NDArray[np.bool_]:
    n = len(ctx.df)
    results: list[npt.NDArray[np.bool_]] = []
    for cond in group.conditions:
        if isinstance(cond, Group):
            results.append(evaluate_group(cond, ctx))
        elif isinstance(cond, BuiltinExit):
            results.append(np.zeros(n, dtype=bool))
        else:
            results.append(evaluate_comparison(cond, ctx))
    if not results:
        return np.ones(n, dtype=bool) if group.op == "AND" else np.zeros(n, dtype=bool)
    stacked = np.stack(results)
    result = np.all(stacked, axis=0) if group.op == "AND" else np.any(stacked, axis=0)
    return np.asarray(result, dtype=bool)


@dataclass(frozen=True)
class CompiledStrategy:
    entries: npt.NDArray[np.bool_]
    exits: npt.NDArray[np.bool_]
    stop_loss_pct: float | None
    take_profit_pct: float | None


def _extract_exit_levels(group: Group) -> tuple[float | None, float | None]:
    sl = tp = None
    for cond in group.conditions:
        if isinstance(cond, Group):
            inner_sl, inner_tp = _extract_exit_levels(cond)
            sl = inner_sl if sl is None else sl
            tp = inner_tp if tp is None else tp
        elif isinstance(cond, BuiltinExit):
            if cond.type == "stop_loss":
                sl = cond.pct
            elif cond.type == "take_profit":
                tp = cond.pct
    return sl, tp


def compile_strategy(
    strategy: Strategy,
    *,
    df: pd.DataFrame,
    params: dict[str, int | float],
    registry: IndicatorRegistry,
) -> CompiledStrategy:
    declared = strategy.parameter_names()
    extra = set(params) - declared
    if extra:
        raise CompileError(
            code="UNKNOWN_PARAMETER",
            message=f"Params not declared: {sorted(extra)}",
            details={"extra": sorted(extra)},
        )
    for p in strategy.parameters:
        params.setdefault(p.name, p.default)
    ctx = CompilerContext(df=df, params=dict(params), registry=registry)
    entries = evaluate_group(strategy.entry_rules, ctx)
    exits = evaluate_group(strategy.exit_rules, ctx)
    sl, tp = _extract_exit_levels(strategy.exit_rules)
    return CompiledStrategy(
        entries=entries.astype(bool, copy=False),
        exits=exits.astype(bool, copy=False),
        stop_loss_pct=sl,
        take_profit_pct=tp,
    )


def compile_safe(
    strategy: Strategy,
    *,
    df: pd.DataFrame,
    params: dict[str, int | float],
    registry: IndicatorRegistry,
) -> Result[CompiledStrategy, list[CompileError]]:
    try:
        result = compile_strategy(strategy, df=df, params=params, registry=registry)
    except CompileError as e:
        return Err([e])
    return Ok(result)
