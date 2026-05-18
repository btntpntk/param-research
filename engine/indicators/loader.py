from __future__ import annotations

import importlib.util
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from engine.indicators.api import IndicatorRegistry, IndicatorSpec, RegistryError


class UserIndicatorError(Exception):
    pass


def load_user_indicator(
    path: Path,
    *,
    registry: IndicatorRegistry,
    smoke_input: npt.NDArray[np.floating[Any]],
) -> tuple[str, float]:
    """Import, validate, smoke-test a user indicator. Returns (name, elapsed_seconds)."""
    path = Path(path)
    before = set(s.name for s in registry.list())

    mod_name = f"_user_ind_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise UserIndicatorError(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module

    # The @indicator decorator must default to module-level _DEFAULT_REGISTRY
    # but we want it on *our* registry. Swap temporarily.
    import engine.indicators.api as api

    saved = api._DEFAULT_REGISTRY
    api._DEFAULT_REGISTRY = registry
    try:
        try:
            spec.loader.exec_module(module)
        except RegistryError as exc:
            raise UserIndicatorError(str(exc)) from exc
        except Exception as exc:
            raise UserIndicatorError(f"Error executing {path.name}: {exc}") from exc

        after = set(s.name for s in registry.list())
        new_names = after - before
        if len(new_names) == 0:
            raise UserIndicatorError(
                f"{path.name} did not register an indicator (missing @indicator decorator?)"
            )
        if len(new_names) > 1:
            for n in new_names:
                registry.unregister(n)
            raise UserIndicatorError(f"{path.name} must declare exactly one @indicator")

        name = next(iter(new_names))
        spec_obj: IndicatorSpec = registry.get(name)

        try:
            t0 = time.perf_counter()
            inputs = [smoke_input for _ in spec_obj.inputs]
            out = spec_obj.fn(*inputs)
            elapsed = time.perf_counter() - t0
        except Exception as exc:
            registry.unregister(name)
            raise UserIndicatorError(f"smoke test failed: {exc}") from exc

        out_arr = np.asarray(out)
        if out_arr.ndim == 2:
            length = out_arr.shape[0]
        else:
            length = out_arr.shape[0]
        if length != len(smoke_input):
            registry.unregister(name)
            raise UserIndicatorError(f"output length {length} != input length {len(smoke_input)}")
        if np.all(np.isnan(out_arr.astype(float, copy=False))):
            registry.unregister(name)
            raise UserIndicatorError("output is entirely NaN")

        return name, elapsed
    finally:
        api._DEFAULT_REGISTRY = saved
        sys.modules.pop(mod_name, None)
