"""Engine-link scanning for the check-engine-sync module.

Behaviour-preserving split of the pre-split monolith's ``_scan_link_file`` and
``check_engine_links`` into cohesive helpers (each ≤30 code lines): exact
token rules, message strings and finding order unchanged. Read-only; never
raises for unreadable files.
"""
from __future__ import annotations

import os

from check_engine_sync_lib.constants import (
    _BARE_LINK_RE,
    _ENGINE_LINK_RE,
    _SPEC_REF_RE,
)


def _scan_link_file(path, root, siblings, engine_names):
    """Broken-link tokens in one engine file (documentation-rules §7.9).

    A backticked `draft/…md` or `../docs/…md` token is always forbidden.
    A `docs/spec/…md` token is broken when it does not exist under the repo
    root.  A bare sibling token is broken only when it names an engine file
    (known engine-name set) absent from this space — session-artifact names
    (task-brief.md, consensus-doc.md, …) are runtime files, not engine links.
    Returns list of "file: token" strings."""
    findings = []
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError):
        return findings
    rel = os.path.relpath(path, root)
    for m in _ENGINE_LINK_RE.finditer(text):
        findings.append(f"{rel}: {m.group(1)}")
    for m in _SPEC_REF_RE.finditer(text):
        if not os.path.isfile(os.path.join(root, *m.group(1).split("/"))):
            findings.append(f"{rel}: {m.group(1)} (missing under repo root)")
    for m in _BARE_LINK_RE.finditer(text):
        name = m.group(1)
        if name in engine_names and name not in siblings:
            findings.append(f"{rel}: {name} (engine sibling missing here)")
    return findings


def _scan_spaces(engine_dir, root):
    """Link-check spaces: the existing engine dir, then <root>/draft."""
    spaces = []
    if engine_dir and os.path.isdir(engine_dir):
        spaces.append(engine_dir)
    draft = os.path.join(root, "draft")
    if os.path.isdir(draft):
        spaces.append(draft)
    return spaces


def _space_names(spaces):
    """Per-space ``.md`` name sets and their union (known engine names)."""
    space_names = {}
    engine_names = set()
    for space in spaces:
        try:
            names = {n for n in os.listdir(space) if n.endswith(".md")}
        except OSError:
            names = set()
        space_names[space] = names
        engine_names |= names
    return space_names, engine_names


def _scan_spaces_broken(spaces, space_names, engine_names, root):
    """Findings across all spaces (sorted filenames per space)."""
    broken = []
    for space in spaces:
        for n in sorted(space_names.get(space, ())):
            broken.extend(_scan_link_file(os.path.join(space, n), root,
                                          space_names[space], engine_names))
    return broken


def _dedup_preserve_order(items):
    """Deduplicated items, first-occurrence order preserved."""
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def check_engine_links(engine_dir, root):
    """Advisory two-pass engine-link check (consensus sess-fix-engine-links C-4).

    Pass 1: materialized engine tree (if dir given/present); pass 2: the draft/
    working copy (if present). Both spaces share the sibling-resolution model of
    gen_engine.sh (source prefix stripped, files materialize as siblings), so
    forbidden prefix forms, unresolvable repo-root spec references and missing
    engine siblings surface identically in either. Returns a list of
    human-readable "file: token" broken-link strings; empty when all engine
    links resolve. Never raises, never writes, never gates."""
    spaces = _scan_spaces(engine_dir, root)
    space_names, engine_names = _space_names(spaces)
    broken = _scan_spaces_broken(spaces, space_names, engine_names, root)
    return _dedup_preserve_order(broken)