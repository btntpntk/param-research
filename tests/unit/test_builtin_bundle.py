from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins

EXPECTED = {
    "SMA",
    "EMA",
    "WMA",
    "RSI",
    "MACD",
    "Stochastic",
    "ROC",
    "BollingerBands",
    "ATR",
    "Keltner",
    "OBV",
    "VWAP",
    "MFI",
}


def test_register_all_builtins_registers_full_set():
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    names = {s.name for s in reg.list()}
    assert names == EXPECTED


def test_register_all_builtins_is_idempotent_on_fresh_registry():
    reg1 = IndicatorRegistry()
    register_all_builtins(reg1)
    reg2 = IndicatorRegistry()
    register_all_builtins(reg2)
    assert {s.name for s in reg1.list()} == {s.name for s in reg2.list()}
