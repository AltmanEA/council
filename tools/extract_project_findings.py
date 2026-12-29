#!/usr/bin/env python3
"""Parse → validate → dedup → patch project-wide Action Items from consensus.

Reads a session's ``consensus-doc.md``, finds project-scope Action Items,
validates their metadata (including the mandatory ``profile:`` tail —
host name or ``universal``, A3/B1 fail-by-construction), deduplicates
against an existing backlog, and appends fresh entries atomically.

Exit codes:
  0  clean (all appended or exact-skipped; no-op if no project items)
  1  at least one DEDUP-CANDIDATE emitted (near-duplicate)
  2  usage error (missing arg, missing file) or validation failure
"""
from __future__ import annotations

__all__ = ["main", "parse_action_items", "normalize", "overlap_coefficient",
           "validate_item"]

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extract_project_findings_lib.parsing import parse_action_items  # noqa: E402,F401
from extract_project_findings_lib.textops import normalize, overlap_coefficient  # noqa: E402,F401
from extract_project_findings_lib.validation import validate_item  # noqa: E402,F401
from extract_project_findings_lib.cli import main  # noqa: E402,F401

if __name__ == "__main__":
    raise SystemExit(main()[0])