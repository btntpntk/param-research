import pytest

from engine.optimizer.grid import (
    GridSpec,
    GridTooLargeError,
    expand_grid,
    grid_size,
)


def test_single_param_grid():
    spec = GridSpec(axes={"fast": {"start": 5, "stop": 10, "step": 1}})
    combos = list(expand_grid(spec))
    assert len(combos) == 6
    assert combos[0] == (0, {"fast": 5})
    assert combos[-1] == (5, {"fast": 10})


def test_two_param_grid_row_major():
    spec = GridSpec(
        axes={
            "fast": {"start": 5, "stop": 6, "step": 1},
            "slow": {"start": 20, "stop": 22, "step": 1},
        }
    )
    combos = list(expand_grid(spec))
    assert len(combos) == 6  # 2 x 3
    assert combos[0][1] == {"fast": 5, "slow": 20}


def test_three_param_grid():
    spec = GridSpec(
        axes={
            "a": {"start": 1, "stop": 2, "step": 1},
            "b": {"start": 1, "stop": 2, "step": 1},
            "c": {"start": 1, "stop": 2, "step": 1},
        }
    )
    combos = list(expand_grid(spec))
    assert len(combos) == 8


def test_float_step():
    spec = GridSpec(axes={"x": {"start": 0.0, "stop": 1.0, "step": 0.5}})
    combos = list(expand_grid(spec))
    assert [c[1]["x"] for c in combos] == [0.0, 0.5, 1.0]


def test_grid_size_matches_iter():
    spec = GridSpec(
        axes={
            "fast": {"start": 5, "stop": 10, "step": 1},
            "slow": {"start": 20, "stop": 25, "step": 1},
        }
    )
    assert grid_size(spec) == sum(1 for _ in expand_grid(spec))


def test_oversize_grid_raises():
    spec = GridSpec(
        axes={
            "a": {"start": 0, "stop": 100, "step": 1},
            "b": {"start": 0, "stop": 100, "step": 1},
            "c": {"start": 0, "stop": 100, "step": 1},
            "d": {"start": 0, "stop": 100, "step": 1},
        }
    )
    with pytest.raises(GridTooLargeError):
        list(expand_grid(spec, max_combos=50_000))


def test_too_many_axes_raises():
    spec = GridSpec(axes={f"p{i}": {"start": 0, "stop": 1, "step": 1} for i in range(5)})
    with pytest.raises(ValueError, match="4"):
        grid_size(spec, max_axes=4)
