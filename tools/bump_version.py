#!/usr/bin/env python3
"""Deterministic version-change writer (facade; internals under ``bump_version_lib/``).

Model: "AI proposes, algorithm records". The caller supplies the bump kind;
this tool never decides it, never interprets text, never runs git. One version
change is applied across exactly three artifacts in normative order:
(1) document frontmatter `Version:` line, (2) changelog entry prepended
(newest-first) at frontmatter changelog-path, (3) docs-manifest.yaml,
regenerated last via tools/gen_manifest.py.

Import-time side effect (preserved contract): the ``tools/`` directory is
inserted at the front of ``sys.path`` and the ``docmeta`` and ``gen_manifest``
facades imported, so they stay module attributes (``bump_version.docmeta``)
and the module works from any working directory.

Exit codes (also printed by --help):
    0  success (or --dry-run: plan printed, zero filesystem changes)
    2  usage / validation / precondition failure, or rollback after a failed
       write or failed post-write self-check (all files restored)
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import docmeta  # noqa: E402,F401  (module attribute by fact of import)
import gen_manifest  # noqa: E402,F401

from bump_version_lib.cli import main  # noqa: E402,F401  (slice C lands cli.py)
from bump_version_lib.errors import BumpError  # noqa: E402
from bump_version_lib.versioning import bump_version  # noqa: E402

__all__ = ["BumpError", "bump_version", "main"]

if __name__ == "__main__":
    sys.exit(main())