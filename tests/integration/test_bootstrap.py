from pathlib import Path

from fastapi.testclient import TestClient

from engine.bootstrap import build_app_for_workspace


def _write_universe(p: Path) -> None:
    p.write_text('TICKERS = ["AAA.BK"]\nSECTORS = None\n')


def test_build_app_for_workspace_health(tmp_path: Path, sample_prices):
    _write_universe(tmp_path / "set100.py")
    app = build_app_for_workspace(
        workspace=tmp_path,
        fetch_override=lambda t: sample_prices.get(t, sample_prices["AAA.BK"]),
        max_workers=1,
    )
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/universe").json()["tickers"] == ["AAA.BK"]
