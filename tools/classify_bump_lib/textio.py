"""Repository root and newline-preserving text IO behind the ``classify-bump``
facade."""
from __future__ import annotations

import os


def _repo_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _read_text(path: str) -> str:
    """Read a file preserving line endings verbatim (universal newlines off)."""
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()