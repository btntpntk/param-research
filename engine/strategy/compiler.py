from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd

from engine.indicators.api import IndicatorRegistry, RegistryError
from engine.strategy.errors import CompileError
from engine.strategy.model import IndicatorCall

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
