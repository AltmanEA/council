#!/usr/bin/env python3
"""check_engine_sync.py — advisory engine-pin consistency check.

Usage:
    python3 tools/check_engine_sync.py [--engine-dir DIR] [--ref REF] [--root DIR]

Reads DIST-SOURCE from the engine directory, resolves the expected commit from
the git ref, and emits a single-line verdict:

    engine-sync: OK|MISMATCH|STALE|MISSING | dir=... pin=... current=...

Verdicts:
    OK       pin commit == resolved ref commit
    MISMATCH DIST-SOURCE commit differs from resolved ref commit
    STALE    same as MISMATCH but generated timestamp > 14 days old
             (STALE replaces MISMATCH when age > 14 days)
    MISSING  no DIST-SOURCE found / engine dir absent

Exit codes:
    0  verdict emitted (always, warn-only per OP-1)
    2  usage error (bad flags)

Output: engine-sync line first; then an advisory engine-links line
(OK | BROKEN <n> | <files…> | SKIPPED <reason>) — second-pass link check of
the materialized engine tree and the draft/ working copy per
documentation-rules §7.9 (consensus sess-fix-engine-links). Exit code is
never affected (never-gating). Never writes, never modifies.

Ref resolution:
    --ref  default v1-latest (falls back to v1-stable if v1-latest missing).
    Resolution:  git rev-parse <ref>^{commit}
    Tolerates missing refs / detached HEAD → MISSING or ERROR line, exit 0.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_engine_sync_lib.cli import main, parse_args  # noqa: E402,F401
from check_engine_sync_lib.dist_source import engine_dir_v1_exempt, find_dist_source  # noqa: E402,F401
from check_engine_sync_lib.gitops import resolve_ref_commit  # noqa: E402,F401
from check_engine_sync_lib.links import check_engine_links  # noqa: E402,F401  (slice B lands links.py)
from check_engine_sync_lib.sync import check_engine_sync  # noqa: E402,F401

if __name__ == "__main__":
    main()