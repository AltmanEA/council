"""Verdict logic for the check-gate-preflight module.

Behaviour is verbatim from the pre-split monolith ``tools/check_gate_preflight.py``
(behaviour-preserving re-layout; ``check_engine_tree`` splits its per-file scan
into ``_scan_file`` to stay within the code-line bound, keeping the exact
strings and order).
"""
from __future__ import annotations

import os

from check_gate_preflight_lib.constants import (
    _ENGINE_FORBIDDEN_LINK_RE,
    _SPEC_REF_RE,
    _V1_EXEMPT_TAGS,
)


def _engine_tag(engine_dir):
    """DIST-SOURCE ``tag=`` value, or None when DIST-SOURCE is absent."""
    ds_path = os.path.join(engine_dir, "DIST-SOURCE")
    if not os.path.isfile(ds_path):
        return None
    try:
        with open(ds_path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("tag="):
                    return line.split("=", 1)[1].strip()
    except (OSError, UnicodeDecodeError):
        return None
    return None


def is_v1_exempt(tag):
    """True when a DIST-SOURCE tag denotes a frozen v1/anchor engine (exempt)."""
    if not tag:
        return False
    if tag.startswith("origin/"):
        return True
    return tag in _V1_EXEMPT_TAGS


def _scan_file(path, root):
    """Broken-link findings inside one engine .md file (unreadable → [])."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError):
        return []
    findings = []
    rel = os.path.relpath(path, root)
    for m in _ENGINE_FORBIDDEN_LINK_RE.finditer(text):
        findings.append(f"{rel}: {m.group(1)}")
    for m in _SPEC_REF_RE.finditer(text):
        if not os.path.isfile(os.path.join(root, *m.group(1).split("/"))):
            findings.append(f"{rel}: {m.group(1)} (missing under repo root)")
    return findings


def check_engine_tree(engine_dir, root):
    """Broken §7.9 links in one materialized engine tree.

    Returns a list of human-readable "file: token" strings; empty when clean.
    Scans every .md file directly under engine_dir (flat materialized layout —
    gen_engine.sh strips source prefixes, sources become siblings). Forbidden-form
    tokens are always broken; docs/spec/… refs are broken when they do not exist
    under ``root``. Unreadable files are skipped (never crash the scan)."""
    broken = []
    try:
        names = sorted(n for n in os.listdir(engine_dir) if n.endswith(".md"))
    except OSError:
        return broken
    for name in names:
        broken.extend(_scan_file(os.path.join(engine_dir, name), root))
    # dedup, preserve order
    seen = set()
    out = []
    for b in broken:
        if b not in seen:
            seen.add(b)
            out.append(b)
    return out


def check_gate_preflight(engine_dir, root):
    """Returns (verdict, detail, exit_code). Never raises.

    verdict ∈ OK | BROKEN | SKIPPED | MISSING; exit_code 0 (OK/SKIPPED) or 1
    (BROKEN/MISSING)."""
    root = root or os.getcwd()
    if not engine_dir or not os.path.isdir(engine_dir):
        return ("MISSING", "no engine dir — run gen_engine.sh first", 1)

    tag = _engine_tag(engine_dir)
    if is_v1_exempt(tag):
        return ("SKIPPED", f"v1 exempt (tag={tag})", 0)

    broken = check_engine_tree(engine_dir, root)
    if broken:
        return ("BROKEN", f"{len(broken)} | " + "; ".join(broken[:5]), 1)
    return ("OK", "", 0)