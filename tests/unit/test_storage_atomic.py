import json
import threading
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from engine.storage.atomic import (
    atomic_write_bytes,
    atomic_write_json,
    atomic_write_parquet,
)


def test_atomic_write_bytes_creates_file(tmp_path: Path):
    p = tmp_path / "x.bin"
    atomic_write_bytes(p, b"hello")
    assert p.read_bytes() == b"hello"


def test_atomic_write_bytes_does_not_leave_tmp(tmp_path: Path):
    p = tmp_path / "x.bin"
    atomic_write_bytes(p, b"hello")
    assert not list(tmp_path.glob("*.tmp*"))


def test_atomic_write_bytes_failure_preserves_existing(tmp_path: Path, monkeypatch):
    p = tmp_path / "x.bin"
    atomic_write_bytes(p, b"first")

    def boom(*_a, **_kw):
        raise OSError("disk full")

    monkeypatch.setattr("os.replace", boom)
    with pytest.raises(OSError):
        atomic_write_bytes(p, b"second")
    assert p.read_bytes() == b"first"
    assert not list(tmp_path.glob("*.tmp*"))


def test_atomic_write_json_roundtrip(tmp_path: Path):
    p = tmp_path / "meta.json"
    atomic_write_json(p, {"a": 1, "b": [2, 3]})
    assert json.loads(p.read_text()) == {"a": 1, "b": [2, 3]}


def test_atomic_write_parquet_roundtrip(tmp_path: Path):
    p = tmp_path / "df.parquet"
    df = pd.DataFrame({"x": [1, 2, 3], "y": ["a", "b", "c"]})
    atomic_write_parquet(p, pa.Table.from_pandas(df))
    out = pq.read_table(p).to_pandas()
    pd.testing.assert_frame_equal(out, df, check_dtype=False)


def test_atomic_write_is_thread_safe_on_distinct_paths(tmp_path: Path):
    errors: list[Exception] = []

    def worker(i: int) -> None:
        try:
            atomic_write_bytes(tmp_path / f"f{i}.bin", str(i).encode())
        except Exception as e:  # pragma: no cover
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert sum(1 for _ in tmp_path.glob("f*.bin")) == 20
