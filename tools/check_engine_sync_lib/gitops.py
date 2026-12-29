"""Subprocess helper and git ref resolution for the check-engine-sync module.

Verbatim behaviour from the pre-split monolith ``tools/check_engine_sync.py``:
``resolve_ref_commit`` only catches ``CalledProcessError`` and
``FileNotFoundError``; git failures are tolerated (returns None).
"""
from __future__ import annotations

import os
import subprocess


def _run(cmd, cwd=None, check=False):
    """Run a command; return CompletedProcess."""
    return subprocess.run(
        cmd, capture_output=True, text=True, cwd=cwd, check=check,
    )


def resolve_ref_commit(ref, root, pin_tag=None):
    """Resolve a git ref to its commit SHA. Returns sha8 string or None.

    Falls back to pin_tag (from DIST-SOURCE) if the primary ref fails.
    """
    if not root:
        root = os.getcwd()
    for candidate in [ref] + ([pin_tag] if pin_tag else []):
        try:
            out = _run(
                ["git", "rev-parse", candidate + "^{commit}"],
                cwd=root, check=True,
            )
            sha = out.stdout.strip()
            return sha[:8]
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    return None