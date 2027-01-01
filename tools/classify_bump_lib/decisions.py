"""JSONL decision-log append behind the ``classify-bump`` facade."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone


def _append_log(log_path: str, result: dict) -> None:
    """Append one JSONL decision line (ISO UTC seconds); no other writes.

    Log-write OSError propagates fail-loud (parked observation, preserved).
    """
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "id": result["id"],
        "verdict": result["verdict"],
        "ambiguous": result["ambiguous"],
        "escalated": result["escalated"],
        "rules_triggered": result["rules_triggered"],
    }
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")