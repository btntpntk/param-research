from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass
from typing import TypedDict


class AxisSpec(TypedDict):
    start: float
    stop: float
    step: float


class GridTooLargeError(Exception):
    pass


@dataclass(frozen=True)
class GridSpec:
    axes: dict[str, AxisSpec]


def _values(axis: AxisSpec) -> list[float]:
    start, stop, step = axis["start"], axis["stop"], axis["step"]
    if step <= 0:
        raise ValueError("step must be > 0")
    out: list[float] = []
    cur = start
    eps = step * 1e-9
    while cur <= stop + eps:
        out.append(round(cur, 10))
        cur += step
    return out


def grid_size(spec: GridSpec, *, max_axes: int = 4) -> int:
    if len(spec.axes) > max_axes:
        raise ValueError(f"grid has > {max_axes} axes")
    total = 1
    for axis in spec.axes.values():
        total *= len(_values(axis))
    return total


def _maybe_int(v: float, axis: AxisSpec) -> int | float:
    if float(axis["step"]).is_integer() and float(axis["start"]).is_integer():
        return int(v)
    return v


def expand_grid(
    spec: GridSpec,
    *,
    max_combos: int = 1_000_000,
) -> Iterator[tuple[int, dict[str, int | float]]]:
    names = list(spec.axes.keys())
    value_lists = [_values(spec.axes[n]) for n in names]
    total = 1
    for v in value_lists:
        total *= len(v)
    if total > max_combos:
        raise GridTooLargeError(f"grid has {total} combos > limit {max_combos}")
    for idx, combo in enumerate(itertools.product(*value_lists)):
        yield idx, {n: _maybe_int(v, spec.axes[n]) for n, v in zip(names, combo, strict=True)}
