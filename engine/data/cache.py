from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import requests_cache


def build_cached_session(
    db_path: Path,
    expire_after_hours: int = 24,
) -> requests_cache.CachedSession:
    """Build a requests-cache session backed by a SQLite file."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return requests_cache.CachedSession(
        cache_name=str(db_path.with_suffix("")),
        backend="sqlite",
        expire_after=timedelta(hours=expire_after_hours),
        allowable_methods=("GET", "POST"),
        stale_if_error=True,
    )
