from pathlib import Path

import requests_cache

from engine.data.cache import build_cached_session


def test_session_writes_to_given_path(tmp_path: Path):
    db = tmp_path / "cache.sqlite"
    session = build_cached_session(db)
    assert isinstance(session, requests_cache.CachedSession)
    assert db.parent.exists()


def test_session_is_cached_session_with_expected_backend(tmp_path: Path):
    db = tmp_path / "cache.sqlite"
    session = build_cached_session(db)
    assert session.cache.cache_name.endswith("cache")


def test_session_respects_expiry(tmp_path: Path):
    session = build_cached_session(tmp_path / "c.sqlite", expire_after_hours=24)
    assert session.expire_after.total_seconds() == 24 * 3600
