"""Escalation-rate report gate behind the ``classify-bump`` facade (exact
pre-split behaviour: missing log = empty, malformed-line stderr warning,
strict ``>`` gate, sorted-key JSON output, human lines, exit 3/0)."""
from __future__ import annotations

import json
import os
import sys

from classify_bump_lib.constants import ESCALATION_RATE_MAX


def _scan_log(log_path: str):
    """(total, escalated) over the JSONL decision log; missing file = empty,
    blank lines skipped, malformed lines ignored with a stderr warning."""
    total = escalated = 0
    if not os.path.exists(log_path):
        return total, escalated
    with open(log_path, encoding="utf-8") as fh:
        for n, raw in enumerate(fh, 1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                rec = json.loads(raw)
                flag = bool(rec["escalated"])
                total += 1
                escalated += 1 if flag else 0
            except (ValueError, KeyError, TypeError):
                print(f"WARNING: {log_path}:{n}: malformed log line ignored",
                      file=sys.stderr)
    return total, escalated


def _print_json(total: int, escalated: int, rate: float, requires: bool) -> None:
    """One JSON object on stdout with fixed keys, sorted."""
    print(json.dumps({"total": total, "escalated": escalated,
                      "escalation_rate": rate, "requires_redesign": requires},
                     sort_keys=True))


def _print_human(total: int, escalated: int, rate: float, requires: bool) -> None:
    """Human summary; gate-failure line only when the rate exceeds the cap."""
    print(f"total: {total}")
    print(f"escalated: {escalated}")
    print(f"rate: {rate * 100:.1f}%")
    if requires:
        print(f"classifier requires redesign (escalation rate "
              f"{rate * 100:.1f}% > {ESCALATION_RATE_MAX * 100:.0f}%)")


def report(log_path: str, json_mode: bool = False) -> int:
    """Escalation-rate gate over the JSONL decision log.

    Reads the log (missing file = empty), ignores malformed lines with a
    stderr warning. Exit 0 within the gate, 3 when the escalation rate
    exceeds ESCALATION_RATE_MAX (HCD metric, adopted; see
    sessions/sess-doc-reliability-algo/consensus-doc.md).
    """
    total, escalated = _scan_log(log_path)
    rate = (escalated / total) if total else 0.0
    requires = rate > ESCALATION_RATE_MAX
    if json_mode:
        _print_json(total, escalated, rate, requires)
    else:
        _print_human(total, escalated, rate, requires)
    return 3 if requires else 0