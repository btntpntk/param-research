import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from engine.strategy.model import (
    BuiltinExit,
    Comparison,
    Group,
    IndicatorCall,
    Strategy,
)

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "strategies"


def load(name: str) -> dict:
    return json.loads((FIX / f"{name}.json").read_text())


def test_buy_hold_parses():
    s = Strategy.model_validate(load("buy_hold"))
    assert s.name == "Buy and hold"
    assert isinstance(s.entry_rules, Group)
    assert s.parameters == []


def test_ma_cross_parses():
    s = Strategy.model_validate(load("ma_cross"))
    assert {p.name for p in s.parameters} == {"fast", "slow"}
    inner = s.entry_rules.conditions[0]
    assert isinstance(inner, Comparison)
    assert isinstance(inner.lhs, IndicatorCall)
    assert inner.lhs.fn == "SMA"
    assert inner.op == "crosses_above"
    exit_inner = s.exit_rules.conditions[1]
    assert isinstance(exit_inner, BuiltinExit)
    assert exit_inner.pct == -5


def test_unknown_op_rejected():
    bad = load("buy_hold")
    bad["entry_rules"]["conditions"][0]["op"] = "wibble"
    with pytest.raises(ValidationError):
        Strategy.model_validate(bad)


def test_sizing_value_must_be_positive():
    bad = load("buy_hold")
    bad["execution"]["sizing"]["value"] = -1
    with pytest.raises(ValidationError):
        Strategy.model_validate(bad)


def test_parameter_range_validates_triple():
    bad = load("ma_cross")
    bad["parameters"][0]["range"] = [5, 50]
    with pytest.raises(ValidationError):
        Strategy.model_validate(bad)
