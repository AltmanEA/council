"""SessionPaths — helpers for building session root / sub-path."""

import re
import os


__all__ = [
    "session_dir",
    "manifest",
    "events",
    "phase",
    "lock",
    "task",
    "_tmp_suffix",
    "_TMP_SUFFIX",
]

_SESSION_ID_RE = re.compile(r"^sess-[a-z0-9][a-z0-9-]{2,63}$")
_TMP_SUFFIX = ".tmp"


def _tmp_suffix() -> str:
    """Return the .tmp suffix string used by atomic_write."""
    return _TMP_SUFFIX


def _validate_session_id(session_id: str) -> None:
    if not _SESSION_ID_RE.match(session_id):
        raise ValueError(f"Invalid session ID: {session_id!r}")


class SessionPaths:
    """Build paths under a session root."""

    def __init__(self, root: str, session_id: str):
        _validate_session_id(session_id)
        self.root = root
        self.session_id = session_id
        self._dirpath = os.path.join(root, session_id)

    @property
    def session_dir(self) -> str:
        return self._dirpath

    def manifest(self) -> str:
        return os.path.join(self._dirpath, "manifest.json")

    def events(self) -> str:
        return os.path.join(self._dirpath, "events.jsonl")

    def phase(self, n: int) -> str:
        return os.path.join(self._dirpath, f"phase-{n}.json")

    def lock(self) -> str:
        return os.path.join(self._dirpath, ".lock")

    def task(self) -> str:
        return os.path.join(self._dirpath, "task.md")


# Toplevel convenience functions
def session_dir(root: str, session_id: str) -> str:
    """Return ``os.path.join(root, session_id)``, validating *session_id*."""
    _validate_session_id(session_id)
    return os.path.join(root, session_id)


def manifest(directory: str) -> str:
    """Path to ``manifest.json`` under *directory*."""
    return os.path.join(directory, "manifest.json")


def events(directory: str) -> str:
    """Path to ``events.jsonl`` under *directory*."""
    return os.path.join(directory, "events.jsonl")


def phase(directory: str, phase_id: int) -> str:
    """Path to ``phase-N.json`` under *directory*."""
    return os.path.join(directory, f"phase-{phase_id}.json")


def lock(directory: str) -> str:
    """Path to ``.lock`` under *directory*."""
    return os.path.join(directory, ".lock")


def task(directory: str) -> str:
    """Default path to the task markdown under *directory*."""
    return os.path.join(directory, "task.md")
