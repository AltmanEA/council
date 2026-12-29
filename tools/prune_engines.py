#!/usr/bin/env python3
"""prune_engines.py — deterministic dev-prune of stale materialized engines.

Advisory never-gating cleanup of engine directories under ``ROOT/.engine/``
(gen_engine.sh materializations, identified by a DIST-SOURCE record): dry-run
by default, ``--apply`` deletes stale dirs after appending one journal line
each to ``ROOT/.engine/.prune.log`` (append-only evidence of what was removed
and why). Consensus sess-v4-docsep D6/AI-5: cleanup removes the
materialized catalog only — the pin itself stays reproducible, so evidence
must survive via the journal. Foreign dirs (no DIST-SOURCE) are never
touched; dirs protected by --keep-name, the --keep newest floor, or an
existing local git tag are kept. Missing ``.engine/`` is a silent exit 0."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from prune_engines_lib.sources import find_dist_source, parse_generated_ts, has_git_tag, utc_now_iso  # noqa: E402,F401
from prune_engines_lib.cli import parse_args, main  # noqa: E402,F401

if __name__ == "__main__":
    main()