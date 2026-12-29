"""Repository-root resolution for the validator internals."""
from __future__ import annotations

import os


def _repo_root() -> str:
    """Repository root = parent of ``tools/``.

    This file lives at ``<root>/tools/check_documenter_audit_contract_inventory_lib/paths.py``,
    so the root is three dirname levels up from this file's location — the
    same root the pre-refactor monolith derived from its own directory.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    tools_dir = os.path.dirname(here)
    return os.path.dirname(tools_dir)