import json

from engine.optimizer.sse import SSEEvent, format_sse, parse_sse_payload


def test_format_sse_lines():
    e = SSEEvent(event="started", data={"total_combos": 100, "n_workers": 8})
    text = format_sse(e)
    assert text.startswith("event: started\n")
    assert "data: " in text
    assert text.endswith("\n\n")


def test_parse_sse_payload_roundtrip():
    payload = {"combo_id": 5, "params": {"fast": 5, "slow": 20}, "kpis": {"sharpe": 1.2}}
    text = format_sse(SSEEvent("cell", payload))
    body = text.split("data: ", 1)[1].rstrip("\n")
    assert json.loads(body) == payload


def test_parse_sse_payload_helper():
    e = SSEEvent("progress", {"done": 1, "total": 10})
    text = format_sse(e)
    assert parse_sse_payload(text) == ("progress", {"done": 1, "total": 10})
