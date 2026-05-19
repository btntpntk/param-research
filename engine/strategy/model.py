from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ComparisonOp = Literal[">", "<", ">=", "<=", "==", "crosses_above", "crosses_below"]
GroupOp = Literal["AND", "OR"]
FieldName = Literal["open", "high", "low", "close", "volume"]
ParamType = Literal["int", "float"]
SizingType = Literal["fixed_cash", "pct_equity", "vol_target"]
FillMode = Literal["next_open"]


class IndicatorCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fn: str
    args: list[FieldName | str | int | float]


Expression = float | int | FieldName | IndicatorCall


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lhs: Expression
    op: ComparisonOp
    rhs: Expression


class BuiltinExit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["stop_loss", "take_profit"]
    pct: float = Field(..., description="Negative for loss, positive for profit")


class Group(BaseModel):
    model_config = ConfigDict(extra="forbid")
    op: GroupOp
    conditions: list[Condition]


Condition = Annotated[
    Comparison | BuiltinExit | Group,
    Field(discriminator=None),
]
Group.model_rebuild()


class Parameter(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    type: ParamType
    default: float
    range: tuple[float, float, float] = Field(..., description="(start, stop_inclusive, step)")

    @field_validator("range")
    @classmethod
    def _validate_range(cls, v: tuple[float, float, float]) -> tuple[float, float, float]:
        start, stop, step = v
        if step <= 0:
            raise ValueError("step must be > 0")
        if stop < start:
            raise ValueError("stop must be >= start")
        return v


class Sizing(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: SizingType
    value: float = Field(..., gt=0)


class Execution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    commission_pct: float = Field(..., ge=0)
    slippage_bps: float = Field(..., ge=0)
    fill: FillMode = "next_open"
    sizing: Sizing


class Strategy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Optional id round-trips from StrategyStore.put which writes {id, **body}.
    # Accepted here but ignored by the engine — the canonical id is the filename.
    id: str | None = None
    name: str
    description: str = ""
    universe: list[str] | Literal["SET100"]
    parameters: list[Parameter] = []
    entry_rules: Group
    exit_rules: Group
    execution: Execution

    def parameter_names(self) -> set[str]:
        return {p.name for p in self.parameters}

    def as_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
