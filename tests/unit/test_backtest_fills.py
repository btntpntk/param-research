import numpy as np
import pandas as pd

from engine.backtest.fills import next_bar_fill_price


def _series(values: list[float]) -> pd.Series:
    return pd.Series(values, index=pd.bdate_range("2020-01-02", periods=len(values)), dtype=float)


def test_clean_input_produces_next_bar_open_with_close_fallback_on_last_bar():
    open_ = _series([10, 11, 12, 13, 14])
    close = _series([10.5, 11.5, 12.5, 13.5, 14.5])
    out = next_bar_fill_price(open_, close)
    # rows 0..3: next-bar open
    assert list(out.iloc[:-1]) == [11, 12, 13, 14]
    # last row: no next-bar, falls back to today's close
    assert out.iloc[-1] == 14.5
    # always positive, no NaN
    assert (out > 0).all()
    assert out.notna().all()


def test_zero_in_open_falls_back_to_close():
    open_ = _series([10, 0, 12, 13, 14])
    close = _series([10.5, 11.5, 12.5, 13.5, 14.5])
    out = next_bar_fill_price(open_, close)
    # next-open at row 0 is open[1] = 0 → invalid → use close[0] = 10.5
    assert out.iloc[0] == 10.5
    assert (out > 0).all()


def test_nan_in_open_falls_back_to_close():
    open_ = _series([10, np.nan, 12, 13, 14])
    close = _series([10.5, 11.5, 12.5, 13.5, 14.5])
    out = next_bar_fill_price(open_, close)
    assert out.iloc[0] == 10.5
    assert (out > 0).all()


def test_dataframe_input_broadcasts_correctly():
    idx = pd.bdate_range("2020-01-02", periods=4)
    open_ = pd.DataFrame({"A": [10, 11, 0, 13], "B": [20, 21, 22, 23]}, index=idx, dtype=float)
    close = pd.DataFrame(
        {"A": [10.5, 11.5, 12.5, 13.5], "B": [20.5, 21.5, 22.5, 23.5]}, index=idx, dtype=float
    )
    out = next_bar_fill_price(open_, close)
    # A: row 1 next-open is 0 → use close[1]=11.5
    assert out.loc[idx[1], "A"] == 11.5
    # last row of A: no next-open → close[3]=13.5
    assert out.loc[idx[3], "A"] == 13.5
    # B is clean: standard shift
    assert out.loc[idx[0], "B"] == 21
    assert (out.to_numpy() > 0).all()
