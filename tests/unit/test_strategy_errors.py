import pytest

from engine.strategy.errors import CompileError, Err, Ok, Result


def test_ok_value_access():
    r: Result[int, str] = Ok(42)
    assert r.is_ok and r.unwrap() == 42


def test_err_unwrap_raises():
    r: Result[int, str] = Err("boom")
    with pytest.raises(RuntimeError, match="boom"):
        r.unwrap()


def test_err_holds_compile_errors():
    e = CompileError(code="UNKNOWN_INDICATOR", message="x", details={"node": "..."})
    r: Result[int, list[CompileError]] = Err([e])
    assert not r.is_ok
    assert r.error[0].code == "UNKNOWN_INDICATOR"
