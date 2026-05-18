from datetime import datetime, timezone

from engine.data.fetch import TickerStatus
from engine.data.status import StatusSummary, summarize


def test_summarize_counts_loaded_and_errored():
    statuses = {
        "A.BK": TickerStatus(datetime(2026, 5, 18, tzinfo=timezone.utc), 100, None),
        "B.BK": TickerStatus(datetime(2026, 5, 18, tzinfo=timezone.utc), 100, None),
        "C.BK": TickerStatus(datetime(2026, 5, 18, tzinfo=timezone.utc), 0, "boom"),
    }
    s: StatusSummary = summarize(statuses, configured=["A.BK", "B.BK", "C.BK", "D.BK"])
    assert s.configured == 4
    assert s.loaded == 2
    assert s.errored == 1
    assert s.unloaded == 1
    assert s.tickers["C.BK"].error == "boom"


def test_summarize_handles_empty():
    s = summarize({}, configured=[])
    assert s.configured == s.loaded == s.errored == s.unloaded == 0
