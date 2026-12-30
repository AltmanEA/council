#!/usr/bin/env python3
"""Shared helpers for deterministic compliance tooling (tools/check_all.py)
and its unit tests (tests/test_check_all.py).

Thin facade: the implementation lives under ``tools/tests_helpers_lib/``
(private layout; nothing there is a public contract — this file's ``__all__``
is). Import layout: the ``tools/`` directory on ``sys.path`` and a top-level
``import tests_helpers`` (as consumers do). Dependencies: stdlib (``re``) plus
the private package and the ``header_geometry`` facade — header geometry is
delegated through that facade (single source shared with ``docmeta`` and
``bump-version``); consumers ``check_all`` and ``classify_bump`` still import
only this facade. Kept dependency-light so both the checker and the unittest
suite import the SAME slugification / line-accounting rules — drift between
"what the tool checks" and "what the tests assert" is itself a defect.
"""
from tests_helpers_lib.headings import (
    ATX_RE,
    DOCASSIST_META_RE,
    SEVERITY_LEVELS,
    heading_texts,
    severity_rank,
    slugify,
)
from tests_helpers_lib.linecount import content_line_count, meta_block_span

__all__ = [
    "SEVERITY_LEVELS",
    "severity_rank",
    "ATX_RE",
    "heading_texts",
    "slugify",
    "meta_block_span",
    "content_line_count",
]