from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

TRACE_PATH = Path("logs") / "traces.jsonl"


def new_trace_id() -> str:
    return str(uuid.uuid4())


def now_ms() -> float:
    return time.perf_counter() * 1000


def record_trace(event: dict[str, Any]) -> None:
    TRACE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with TRACE_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")
