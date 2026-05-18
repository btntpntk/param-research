from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SSEEvent:
    event: str
    data: dict[str, Any]


def format_sse(event: SSEEvent) -> str:
    return f"event: {event.event}\ndata: {json.dumps(event.data, default=str)}\n\n"


def parse_sse_payload(text: str) -> tuple[str, dict[str, Any]]:
    lines = text.strip().split("\n")
    name = lines[0].split(": ", 1)[1]
    body = lines[1].split(": ", 1)[1]
    return name, json.loads(body)
