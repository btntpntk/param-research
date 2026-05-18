import numpy as np
import pytest

from engine.indicators.api import (
    IndicatorRegistry,
    IndicatorSpec,
    RegistryError,
    indicator,
)


def test_decorator_registers_metadata():
    reg = IndicatorRegistry()

    @indicator(
        name="DBL",
        category="custom",
        inputs=[("series", "price")],
        params=[("k", "int", 2, (1, 10))],
        outputs=["value"],
        registry=reg,
    )
    def dbl(series: np.ndarray, k: int = 2) -> np.ndarray:
        return series * k

    spec = reg.get("DBL")
    assert isinstance(spec, IndicatorSpec)
    assert spec.name == "DBL"
    assert spec.category == "custom"
    assert spec.params[0].name == "k"
    assert spec.params[0].default == 2
    assert spec.params[0].range == (1, 10)


def test_indicator_callable_via_spec():
    reg = IndicatorRegistry()

    @indicator(
        name="DBL2",
        category="custom",
        inputs=[("series", "price")],
        params=[("k", "int", 3, (1, 10))],
        outputs=["value"],
        registry=reg,
    )
    def dbl2(series, k=3):
        return series * k

    spec = reg.get("DBL2")
    out = spec.fn(np.array([1.0, 2.0, 3.0]), k=4)
    assert list(out) == [4.0, 8.0, 12.0]


def test_duplicate_registration_raises():
    reg = IndicatorRegistry()

    @indicator(
        name="X", category="c", inputs=[("series", "price")], params=[], outputs=["o"], registry=reg
    )
    def a(series):
        return series

    with pytest.raises(RegistryError, match="already registered"):

        @indicator(
            name="X",
            category="c",
            inputs=[("series", "price")],
            params=[],
            outputs=["o"],
            registry=reg,
        )
        def b(series):
            return series


def test_get_unknown_raises():
    reg = IndicatorRegistry()
    with pytest.raises(RegistryError, match="not registered"):
        reg.get("MISSING")


def test_list_returns_alphabetical():
    reg = IndicatorRegistry()
    for n in ("B", "A", "C"):

        @indicator(
            name=n,
            category="c",
            inputs=[("series", "price")],
            params=[],
            outputs=["o"],
            registry=reg,
        )
        def f(series):
            return series

    assert [s.name for s in reg.list()] == ["A", "B", "C"]
