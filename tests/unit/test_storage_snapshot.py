import pandas as pd

from engine.storage.snapshot import freeze_strategy, hash_prices


def test_hash_prices_is_deterministic(sample_prices: dict[str, pd.DataFrame]):
    h1 = hash_prices(sample_prices)
    h2 = hash_prices(sample_prices)
    assert h1 == h2
    assert h1.startswith("sha256:")


def test_hash_prices_changes_when_data_changes(sample_prices: dict[str, pd.DataFrame]):
    h1 = hash_prices(sample_prices)
    mutated = {k: v.copy() for k, v in sample_prices.items()}
    mutated["AAA.BK"].iloc[0, mutated["AAA.BK"].columns.get_loc("close")] += 0.01
    h2 = hash_prices(mutated)
    assert h1 != h2


def test_hash_prices_is_ticker_order_insensitive(sample_prices: dict[str, pd.DataFrame]):
    h1 = hash_prices(sample_prices)
    reordered = {k: sample_prices[k] for k in reversed(list(sample_prices))}
    h2 = hash_prices(reordered)
    assert h1 == h2


def test_freeze_strategy_returns_deep_copy_with_sorted_keys():
    s = {"name": "x", "entry_rules": {"op": "AND", "conditions": []}}
    frozen = freeze_strategy(s)
    s["name"] = "mutated"
    assert frozen["name"] == "x"
    assert list(frozen.keys()) == sorted(frozen.keys())
