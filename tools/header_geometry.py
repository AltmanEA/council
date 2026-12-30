"""Shared document header geometry (contract-change C9, 2026-12-30).

Thin public facade: re-exports the header-geometry primitives from the
private package ``tools/header_geometry_lib/`` (everything under it is
private implementation and may change without a ``contract-change``).
Single source for H1 detection, complete single-line HTML comment
recognition, and metadata-block span, consumed by ``docmeta``,
``tests_helpers.py`` and ``bump_version.py`` through this facade only.
Stdlib-only: no YAML parsing, no IO, no CLI; pure and repeatable.
"""
from __future__ import annotations

from header_geometry_lib.geometry import is_complete_comment, locate_header

__all__ = ["is_complete_comment", "locate_header"]