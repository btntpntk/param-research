from pathlib import Path

import numpy as np
import pytest

from engine.indicators.api import IndicatorRegistry
from engine.indicators.loader import (
    UserIndicatorError,
    load_user_indicator,
)


def write(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")


def test_load_valid_user_indicator(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "dbl.py"
    write(
        f,
        """
import numpy as np
from engine.indicators.api import indicator

@indicator(name="DBL_user", category="custom",
           inputs=[("series", "price")],
           params=[("k", "int", 2, (1, 10))],
           outputs=["value"])
def fn(series, k=2):
    return series * k
""",
    )
    smoke_input = np.arange(50, dtype=float)
    name, took = load_user_indicator(f, registry=reg, smoke_input=smoke_input)
    assert name == "DBL_user"
    assert took >= 0
    assert reg.has("DBL_user")


def test_module_with_no_decorator_raises(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "x.py"
    write(f, "def fn(series): return series\n")
    with pytest.raises(UserIndicatorError, match="did not register"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))


def test_two_decorators_in_one_file_raises(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "y.py"
    write(
        f,
        """
import numpy as np
from engine.indicators.api import indicator

@indicator(name="A", category="custom",
           inputs=[("series", "price")], params=[],
           outputs=["o"])
def a(series): return series

@indicator(name="B", category="custom",
           inputs=[("series", "price")], params=[],
           outputs=["o"])
def b(series): return series
""",
    )
    with pytest.raises(UserIndicatorError, match="exactly one"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))


def test_smoke_failure_unregisters(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "z.py"
    write(
        f,
        """
import numpy as np
from engine.indicators.api import indicator

@indicator(name="BAD", category="custom",
           inputs=[("series", "price")],
           params=[], outputs=["o"])
def fn(series):
    raise ZeroDivisionError("nope")
""",
    )
    with pytest.raises(UserIndicatorError, match="smoke"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))
    assert not reg.has("BAD")


def test_returns_wrong_length_unregisters(tmp_path: Path):
    reg = IndicatorRegistry()
    f = tmp_path / "w.py"
    write(
        f,
        """
import numpy as np
from engine.indicators.api import indicator

@indicator(name="SHRT", category="custom",
           inputs=[("series", "price")],
           params=[], outputs=["o"])
def fn(series):
    return series[:10]
""",
    )
    with pytest.raises(UserIndicatorError, match="length"):
        load_user_indicator(f, registry=reg, smoke_input=np.arange(50, dtype=float))
    assert not reg.has("SHRT")
