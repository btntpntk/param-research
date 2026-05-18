from pathlib import Path

import pytest

from engine.storage.paths import Paths
from engine.strategy.store import StrategyNotFound, StrategyStore


@pytest.fixture
def store(tmp_path: Path) -> StrategyStore:
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    return StrategyStore(paths)


SAMPLE = {
    "name": "Sample",
    "universe": "SET100",
    "parameters": [],
    "entry_rules": {"op": "AND", "conditions": [{"lhs": "close", "op": ">", "rhs": 0}]},
    "exit_rules": {"op": "AND", "conditions": [{"lhs": "close", "op": "<", "rhs": -1}]},
    "execution": {
        "commission_pct": 0.15,
        "slippage_bps": 5,
        "fill": "next_open",
        "sizing": {"type": "pct_equity", "value": 10},
    },
}


def test_put_creates_file(store: StrategyStore, tmp_path: Path):
    id_ = store.put("sample", SAMPLE)
    assert id_ == "sample"
    assert (tmp_path / "strategies" / "sample.json").exists()


def test_get_round_trip(store: StrategyStore):
    store.put("sample", SAMPLE)
    got = store.get("sample")
    assert got["name"] == "Sample"


def test_list_alphabetical(store: StrategyStore):
    store.put("zeta", SAMPLE | {"name": "Zeta"})
    store.put("alpha", SAMPLE | {"name": "Alpha"})
    assert [s["id"] for s in store.list()] == ["alpha", "zeta"]


def test_delete_archives(store: StrategyStore, tmp_path: Path):
    store.put("x", SAMPLE)
    store.delete("x")
    assert not (tmp_path / "strategies" / "x.json").exists()
    archived = list((tmp_path / "strategies" / "_archive").glob("x.*.json"))
    assert len(archived) == 1


def test_get_missing_raises(store: StrategyStore):
    with pytest.raises(StrategyNotFound):
        store.get("nope")


def test_put_invalid_strategy_rejected(store: StrategyStore):
    bad_sizing = {"type": "pct_equity", "value": -1}
    bad_execution = SAMPLE["execution"] | {"sizing": bad_sizing}
    bad = SAMPLE | {"execution": bad_execution}
    with pytest.raises(ValueError):
        store.put("bad", bad)
