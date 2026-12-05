"""Escalation file I/O helpers — pure file operations, no SessionStore logic.

Pattern: each function works on raw filesystem paths under *directory*.
All writes are atomic (via ``atomic_write``).  Reads are best-effort.
"""

import json
import os
import glob as _glob_mod

from .atomic import atomic_write as _atomic_write


ESC_PREFIX = "escalation-"

__all__ = [
    "escalation_path",
    "write_escalation_file",
    "read_escalation_file",
    "update_escalation_file",
    "read_open_escalation_file",
]


def escalation_path(directory: str, escalation_id: str) -> str:
    """Return the filesystem path for *escalation_id* under *directory*."""
    return os.path.join(directory, f"{ESC_PREFIX}{escalation_id}.json")


def write_escalation_file(directory: str, record: dict) -> dict:
    """Atomically write *record* as ``escalation-<id>.json``.

    Returns a copy of *record*.
    """
    path = escalation_path(directory, record["escalation_id"])
    _atomic_write(path, json.dumps(record, sort_keys=True))
    return dict(record)


def read_escalation_file(directory: str, escalation_id: str) -> dict | None:
    """Read an escalation file; return ``None`` if absent or corrupt."""
    try:
        path = escalation_path(directory, escalation_id)
        with open(path, "r", encoding="utf-8") as fh:
            return json.loads(fh.read())
    except (OSError, json.JSONDecodeError):
        return None


def update_escalation_file(directory: str, record: dict) -> dict:
    """Overwrite an existing escalation file atomically.

    Same semantics as :func:`write_escalation_file` (overwrite).
    Returns a copy of *record*.
    """
    return write_escalation_file(directory, record)


def read_open_escalation_file(directory: str) -> dict | None:
    """Find the first pending escalation file in *directory*.

    Walks ``escalation-*.json`` sorted by name (deterministic), reads each,
    and returns the first one whose ``resolution.state == "pending"``.
    Returns ``None`` for an empty directory, any OS error, or when all are
    already resolved.
    """
    pattern = os.path.join(directory, f"{ESC_PREFIX}*.json")
    try:
        paths = sorted(_glob_mod.glob(pattern))
    except OSError:
        return None
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                rec = json.loads(fh.read())
            if isinstance(rec, dict) and rec.get("resolution", {}).get("state") == "pending":
                return rec
        except (OSError, json.JSONDecodeError):
            continue
    return None
