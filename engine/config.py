from pydantic import BaseModel, Field


class Settings(BaseModel):
    commission_pct: float = Field(0.15, ge=0, le=5)
    slippage_bps: float = Field(5, ge=0, le=1000)
    initial_capital: float = Field(1_000_000, gt=0)
    risk_free_rate: float = Field(0.0, ge=0, le=1)
    annualization_days: int = Field(252, gt=0)
    max_grid_combos: int = Field(50_000, gt=0)
    max_strategy_parameters: int = Field(4, ge=1, le=10)
