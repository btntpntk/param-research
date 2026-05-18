from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

InputKind = Literal["price", "volume", "any"]
ParamType = Literal["int", "float"]
NDArray = np.ndarray[Any, np.dtype[Any]]


class RegistryError(Exception):
    pass


@dataclass(frozen=True)
class IndicatorInput:
    name: str
    kind: InputKind


@dataclass(frozen=True)
class IndicatorParam:
    name: str
    type: ParamType
    default: int | float
    range: tuple[int | float, int | float]


@dataclass(frozen=True)
class IndicatorSpec:
    name: str
    category: str
    inputs: list[IndicatorInput]
    params: list[IndicatorParam]
    outputs: list[str]
    fn: Callable[..., NDArray]


class IndicatorRegistry:
    def __init__(self) -> None:
        self._specs: dict[str, IndicatorSpec] = {}

    def register(self, spec: IndicatorSpec) -> None:
        if spec.name in self._specs:
            raise RegistryError(f"Indicator {spec.name!r} already registered")
        self._specs[spec.name] = spec

    def unregister(self, name: str) -> None:
        self._specs.pop(name, None)

    def get(self, name: str) -> IndicatorSpec:
        if name not in self._specs:
            raise RegistryError(f"Indicator {name!r} not registered")
        return self._specs[name]

    def list(self) -> list[IndicatorSpec]:
        return [self._specs[k] for k in sorted(self._specs)]

    def has(self, name: str) -> bool:
        return name in self._specs


_DEFAULT_REGISTRY = IndicatorRegistry()


def default_registry() -> IndicatorRegistry:
    return _DEFAULT_REGISTRY


def indicator(
    *,
    name: str,
    category: str,
    inputs: list[tuple[str, str]],
    params: list[tuple[str, str, int | float, tuple[int | float, int | float]]],
    outputs: list[str],
    registry: IndicatorRegistry | None = None,
) -> Callable[[Callable[..., NDArray]], Callable[..., NDArray]]:
    """Decorator that registers `fn` as an indicator on `registry` (or the default)."""
    reg = registry or _DEFAULT_REGISTRY

    def wrap(fn: Callable[..., NDArray]) -> Callable[..., NDArray]:
        spec = IndicatorSpec(
            name=name,
            category=category,
            inputs=[IndicatorInput(n, k) for n, k in inputs],  # type: ignore[arg-type]
            params=[IndicatorParam(n, t, d, r) for n, t, d, r in params],  # type: ignore[arg-type]
            outputs=list(outputs),
            fn=fn,
        )
        reg.register(spec)
        return fn

    return wrap
