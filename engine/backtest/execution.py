from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from engine.strategy.model import Execution

SizeKind = Literal["value", "target_volatility_pct"]


@dataclass(frozen=True)
class ResolvedExecution:
    fees: float
    slippage: float
    price_field: str
    size_type: SizeKind
    size_value: float


def resolve_execution(execution: Execution, *, equity: float) -> ResolvedExecution:
    fees = execution.commission_pct / 100.0
    slippage = execution.slippage_bps / 10_000.0
    s = execution.sizing
    if s.type == "pct_equity":
        if s.value > 100:
            raise ValueError("sizing.value must be <= 100 for pct_equity")
        value = equity * (s.value / 100.0)
        return ResolvedExecution(fees, slippage, "open", "value", value)
    if s.type == "fixed_cash":
        return ResolvedExecution(fees, slippage, "open", "value", float(s.value))
    if s.type == "vol_target":
        return ResolvedExecution(fees, slippage, "open", "target_volatility_pct", s.value / 100.0)
    raise ValueError(f"Unknown sizing type {s.type!r}")
