from pathlib import Path

from engine.storage.paths import Paths


def test_paths_relative_to_workspace(tmp_path: Path):
    p = Paths(workspace=tmp_path)
    assert p.workspace == tmp_path
    assert p.strategies_dir == tmp_path / "strategies"
    assert p.indicators_dir == tmp_path / "indicators"
    assert p.runs_dir == tmp_path / "runs"
    assert p.data_dir == tmp_path / "data"
    assert p.yfinance_cache == tmp_path / "data" / "_yfinance_cache" / "cache.sqlite"
    assert p.runs_index == tmp_path / "runs" / "_index.json"
    assert p.universe_file == tmp_path / "set100.py"


def test_run_dir_returns_subfolder(tmp_path: Path):
    p = Paths(workspace=tmp_path)
    assert p.run_dir("opt_2026-05-18_001") == tmp_path / "runs" / "opt_2026-05-18_001"


def test_ensure_creates_top_level_dirs(tmp_path: Path):
    p = Paths(workspace=tmp_path)
    p.ensure()
    for sub in ("strategies", "indicators", "runs", "data"):
        assert (tmp_path / sub).is_dir()
    assert (tmp_path / "data" / "_yfinance_cache").is_dir()
