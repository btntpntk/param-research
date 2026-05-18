from fastapi.testclient import TestClient

from engine.api.app import build_app
from engine.api.deps import AppState
from engine.data.fetch import PriceStore
from engine.data.service import DataService
from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import register_all_builtins
from engine.optimizer.job import JobManager
from engine.storage.paths import Paths


def _client(tmp_path, sample_prices):
    paths = Paths(workspace=tmp_path)
    paths.ensure()
    store = PriceStore(fetch=lambda t: sample_prices[t])
    svc = DataService(paths=paths, store=store, tickers=list(sample_prices))
    reg = IndicatorRegistry()
    register_all_builtins(reg)
    mgr = JobManager(paths=paths, max_workers=2)
    state = AppState(paths=paths, data=svc, indicators=reg, jobs=mgr)
    return TestClient(build_app(state_factory=lambda: state)), paths


def test_list_indicators_includes_builtins(tmp_path, sample_prices):
    client, _ = _client(tmp_path, sample_prices)
    r = client.get("/indicators")
    names = {i["name"] for i in r.json()["indicators"]}
    assert {"SMA", "EMA", "RSI", "MACD"}.issubset(names)


def test_get_unknown_indicator_404(tmp_path, sample_prices):
    client, _ = _client(tmp_path, sample_prices)
    r = client.get("/indicators/NOPE")
    assert r.status_code == 404


def test_put_valid_custom_indicator(tmp_path, sample_prices):
    client, paths = _client(tmp_path, sample_prices)
    body = {
        "source": (
            "import numpy as np\n"
            "from engine.indicators.api import indicator\n"
            "@indicator(name='DBL', category='custom',\n"
            "           inputs=[('series','price')], params=[],\n"
            "           outputs=['o'])\n"
            "def f(series): return series * 2\n"
        )
    }
    r = client.put("/indicators/DBL", json=body)
    assert r.status_code == 200, r.text
    assert (paths.indicators_dir / "DBL.py").exists()


def test_put_invalid_custom_indicator_rejected(tmp_path, sample_prices):
    client, _ = _client(tmp_path, sample_prices)
    body = {"source": "def f(): pass\n"}  # missing decorator
    r = client.put("/indicators/BAD", json=body)
    assert r.status_code == 400


def test_delete_custom_indicator(tmp_path, sample_prices):
    client, paths = _client(tmp_path, sample_prices)
    body = {
        "source": (
            "import numpy as np\n"
            "from engine.indicators.api import indicator\n"
            "@indicator(name='TMP', category='custom',\n"
            "           inputs=[('series','price')], params=[],\n"
            "           outputs=['o'])\n"
            "def f(series): return series\n"
        )
    }
    client.put("/indicators/TMP", json=body)
    r = client.delete("/indicators/TMP")
    assert r.status_code == 200
    assert not (paths.indicators_dir / "TMP.py").exists()
