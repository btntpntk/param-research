from pathlib import Path

from engine.storage.paths import Paths
from engine.storage.runs import RunIndex, RunRecord


def test_append_creates_index(tmp_path: Path):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    idx = RunIndex(paths)
    rec = RunRecord(
        id="bt_2026-05-18_001",
        type="backtest",
        created_at="2026-05-18T10:00:00+07:00",
        strategy_id="ma-cross",
        status="completed",
    )
    idx.append(rec)
    assert paths.runs_index.exists()
    assert [r.id for r in idx.list()] == ["bt_2026-05-18_001"]


def test_list_returns_records_sorted_newest_first(tmp_path: Path):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    idx = RunIndex(paths)
    idx.append(RunRecord("a", "backtest", "2026-05-18T10:00:00+07:00", "s", "completed"))
    idx.append(RunRecord("b", "optimization", "2026-05-19T10:00:00+07:00", "s", "completed"))
    ids = [r.id for r in idx.list()]
    assert ids == ["b", "a"]


def test_rebuild_scans_existing_run_dirs(tmp_path: Path):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    rd = paths.run_dir("opt_2026-05-18_001")
    rd.mkdir()
    (rd / "metadata.json").write_text(
        '{"id":"opt_2026-05-18_001","type":"optimization",'
        '"created_at":"2026-05-18T10:00:00+07:00",'
        '"status":"completed","strategy_snapshot":{"name":"x"}}'
    )
    idx = RunIndex(paths)
    idx.rebuild()
    recs = idx.list()
    assert len(recs) == 1
    assert recs[0].id == "opt_2026-05-18_001"
    assert recs[0].strategy_id == "x"
