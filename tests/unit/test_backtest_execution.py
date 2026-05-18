import pytest

from engine.backtest.execution import ResolvedExecution, resolve_execution
from engine.strategy.model import Execution, Sizing


def test_pct_equity_resolved():
    exe = Execution(
        commission_pct=0.15,
        slippage_bps=5,
        fill="next_open",
        sizing=Sizing(type="pct_equity", value=10),
    )
    r = resolve_execution(exe, equity=1_000_000)
    assert isinstance(r, ResolvedExecution)
    assert r.fees == 0.0015
    assert r.slippage == 0.0005
    assert r.size_value == 100_000
    assert r.size_type == "value"
    assert r.price_field == "open"


def test_fixed_cash_resolved():
    exe = Execution(
        commission_pct=0,
        slippage_bps=0,
        fill="next_open",
        sizing=Sizing(type="fixed_cash", value=50_000),
    )
    r = resolve_execution(exe, equity=1_000_000)
    assert r.size_value == 50_000
    assert r.size_type == "value"


def test_vol_target_resolved_returns_target_pct():
    exe = Execution(
        commission_pct=0,
        slippage_bps=0,
        fill="next_open",
        sizing=Sizing(type="vol_target", value=20),
    )
    r = resolve_execution(exe, equity=1_000_000)
    assert r.size_type == "target_volatility_pct"
    assert r.size_value == 0.20


def test_pct_equity_value_clamped_to_100():
    exe = Execution(
        commission_pct=0,
        slippage_bps=0,
        fill="next_open",
        sizing=Sizing(type="pct_equity", value=200),
    )
    with pytest.raises(ValueError, match="<= 100"):
        resolve_execution(exe, equity=1_000_000)
