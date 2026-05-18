from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from dateutil.relativedelta import relativedelta


@dataclass(frozen=True)
class WalkForwardSpec:
    enabled: bool = False
    train_years: int = 3
    test_years: int = 1
    step_months: int = 6


@dataclass(frozen=True)
class Window:
    label: str
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp


def build_windows(index: pd.DatetimeIndex, spec: WalkForwardSpec) -> list[Window]:
    if not spec.enabled:
        return [Window("full", index[0], index[-1], index[0], index[-1])]
    train = relativedelta(years=spec.train_years)
    test = relativedelta(years=spec.test_years)
    step = relativedelta(months=spec.step_months)
    out: list[Window] = []
    train_start = index[0]
    i = 0
    while True:
        train_end = train_start + train
        test_start = train_end
        test_end = test_start + test
        if test_end > index[-1]:
            break
        out.append(
            Window(
                label=f"test_{i}",
                train_start=pd.Timestamp(train_start),
                train_end=pd.Timestamp(train_end),
                test_start=pd.Timestamp(test_start),
                test_end=pd.Timestamp(test_end),
            )
        )
        train_start = train_start + step
        i += 1
    return out
