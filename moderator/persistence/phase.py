"""PhaseFile — phase JSON file I/O and contiguity check."""

import json
import os

from .atomic import atomic_write as _atomic_write
from .paths import phase as _phase_path_func


__all__ = [
    "PhaseFile",
    "write_phase",
    "read_phase",
    "highest_complete_phase",
]


class PhaseFile:
    """Minimal container for a phase JSON record."""

    __slots__ = (
        "schema_version",
        "phase_id",
        "status",
        "artifacts",
        "updated_at",
    )

    def __init__(
        self,
        schema_version: int = 1,
        phase_id: int = 0,
        status: str = "",
        artifacts: list | None = None,
        updated_at: str = "",
    ):
        self.schema_version = schema_version
        self.phase_id = phase_id
        self.status = status
        self.artifacts = artifacts or []
        self.updated_at = updated_at

    @classmethod
    def from_dict(cls, d: dict) -> "PhaseFile":
        """Create a PhaseFile from a plain dict."""
        return cls(
            schema_version=d.get("schema_version", 1),
            phase_id=d["phase_id"],
            status=d.get("status", ""),
            artifacts=d.get("artifacts") or [],
            updated_at=d.get("updated_at", ""),
        )

    def to_dict(self) -> dict:
        """Return a plain dict suitable for JSON serialisation."""
        return {
            "schema_version": self.schema_version,
            "phase_id": self.phase_id,
            "status": self.status,
            "artifacts": self.artifacts,
            "updated_at": self.updated_at,
        }


def write_phase(directory: str, data: dict) -> None:
    """Atomically write *data* as ``phase-{phase_id}.json``."""
    pf = PhaseFile.from_dict(data) if isinstance(data, dict) else data
    path = _phase_path_func(directory, pf.phase_id)
    _atomic_write(path, json.dumps(pf.to_dict(), sort_keys=True, indent=2))


def read_phase(directory: str, phase_id: int) -> dict | None:
    """Read ``phase-N.json``; return None if absent or unreadable."""
    path = _phase_path_func(directory, phase_id)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.loads(fh.read())
    except (OSError, json.JSONDecodeError):
        return None


def highest_complete_phase(directory: str) -> int:
    """Return the highest phase-id that is contiguous starting from 1.

    Only phases with ``status == "complete"`` count; partial / missing
    break contiguity.  Returns 0 when no complete phases exist.
    """
    # First discover all phase files
    try:
        entries = os.listdir(directory)
    except OSError:
        return 0

    found_pids: set[int] = set()
    for name in entries:
        if not name.startswith("phase-") or not name.endswith(".json"):
            continue
        suffix = name[len("phase-"):-5]
        try:
            pid = int(suffix)
            if pid > 0:
                found_pids.add(pid)
        except ValueError:
            continue

    if not found_pids:
        return 0

    # Walk from 1 upwards, stop at first gap/missing/partial
    highest = 0
    while True:
        next_pid = highest + 1
        if next_pid not in found_pids:
            break
        data = read_phase(directory, next_pid)
        if data is None or data.get("status") != "complete":
            break
        highest = next_pid

    return highest
