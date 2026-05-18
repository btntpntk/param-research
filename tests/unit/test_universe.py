import sys
from pathlib import Path

import pytest

from engine.universe import UniverseLoader, UniverseLoadError


def write_universe(path: Path, tickers: list[str]) -> None:
    path.write_text(
        f"TICKERS = {tickers!r}\nSECTORS = None\n",
        encoding="utf-8",
    )


def test_load_returns_tickers(tmp_path: Path):
    p = tmp_path / "set100.py"
    write_universe(p, ["X.BK", "Y.BK"])
    loader = UniverseLoader(p)
    u = loader.load()
    assert u.tickers == ["X.BK", "Y.BK"]
    assert u.sectors is None


def test_reload_picks_up_changes(tmp_path: Path):
    p = tmp_path / "set100.py"
    write_universe(p, ["A.BK"])
    loader = UniverseLoader(p)
    assert loader.load().tickers == ["A.BK"]
    write_universe(p, ["A.BK", "B.BK"])
    assert loader.reload().tickers == ["A.BK", "B.BK"]


def test_missing_tickers_attribute_raises(tmp_path: Path):
    p = tmp_path / "set100.py"
    p.write_text("SECTORS = None\n", encoding="utf-8")
    with pytest.raises(UniverseLoadError, match="TICKERS"):
        UniverseLoader(p).load()


def test_tickers_must_be_list_of_strings(tmp_path: Path):
    p = tmp_path / "set100.py"
    p.write_text("TICKERS = [1, 2, 3]\nSECTORS = None\n", encoding="utf-8")
    with pytest.raises(UniverseLoadError, match="strings"):
        UniverseLoader(p).load()


@pytest.fixture(autouse=True)
def _clean_modules():
    yield
    for k in list(sys.modules):
        if k.startswith("_universe_test_"):
            sys.modules.pop(k, None)
