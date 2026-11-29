#!/usr/bin/env python3
"""check_gate_preflight.py — blocking gate-workflow pre-flight link check.

Usage:
    python3 tools/check_gate_preflight.py [--engine-dir DIR] [--root DIR]

MANDATORY pre-flight before opening a dogfood gate window (rehearsal-plan.md
П.0/П.6; arbiter-gate-rules.md pre-flight rule; consensus sess-fix-gate-preflight-links,
BLG-sess-doc-4). Unlike the never-gating audit (tools/check_all.py engine-links
advisory) and the warn-only check_engine_sync.py, THIS tool is a gate instrument:
it exits non-zero when the engine the arbiter will consume carries broken links.

Scope (consensus sess-fix-gate-preflight-links, SUBJ-002): ONLY the materialized
pin engine tree passed via --engine-dir (what the arbiter actually reads). The
draft/ working copy is covered daily by the check_all.py engine-links advisory and
is intentionally NOT scanned here — the gate validates the frozen snapshot, not the
living copy (avoids stale cross-space noise / pin drift).

Two §7.9 link checks on the engine tree's .md sources (documentation-rules §7.9
is the sole owner of the patterns; the constants below are a conscious copy, not an
import — consensus 3:1 against a shared module):

  (a) forbidden forms — backticked `../docs/…md` / `draft/…md` tokens that resolve
      in neither the source dir nor the materialized engine tree;
  (b) unresolvable spec refs — backticked `docs/spec/…md` tokens that do not exist
      under the repository root.

Bare sibling references are NOT flagged: in the single-space (engine-only) model a
sibling name resolves within the scanned tree, so they are always valid (test case
"clean mixed content").

Output (single human-readable line, dominant verdict + one fix hint; no JSON,
no --verbose — consensus 4/4, a code-Moderator --json is a non-breaking follow-up):

    preflight-links: OK
    preflight-links: BROKEN <n> | <file: token; …> → fix: rewrite to sibling/spec form, regenerate via gen_engine.sh, re-run
    preflight-links: SKIPPED | v1 exempt (tag=<tag>)
    preflight-links: MISSING | no engine dir — run gen_engine.sh first

Exit codes (verdict table, consensus sess-fix-gate-preflight-links):
    0  OK  — pin engine clean
    0  SKIPPED — engine is v1/anchor-pinned (frozen operational history, exempt
       by policy: AGENTS.md §1.5 / operator decision Q3; intentional, not oversight)
    1  BROKEN — broken links found (gate must not open)
    1  MISSING — no engine dir supplied/absent (SKIPPED-as-clean would be a bypass:
       a forgotten gen_engine.sh must not read as green)

Reads only; never writes, never modifies, never raises on unreadable files.
"""
from __future__ import annotations

import argparse
import os
import re
import sys


#: DIST-SOURCE tags whose engine tree is frozen operational history — exempt from
#: the gate pre-flight (same set as check_all.py _engine_link_source_spaces and the
#: check_engine_sync v1-exempt pass; consensus sess-fix-engine-links Q3 / §1.5).
_V1_EXEMPT_TAGS = {"v1-latest", "v1-stable", "v2-pre-dev"}

#: Forbidden engine-source markdown link token (documentation-rules §7.9): a
#: backticked .md path carrying a ../docs/ or draft/ prefix — resolves in NEITHER
#: the source dir nor the materialized engine tree. Conscious copy of the §7.9
#: pattern (sole owner is the rule text; see module docstring).
_ENGINE_FORBIDDEN_LINK_RE = re.compile(
    r"`((?:\.\./docs/|draft/)[A-Za-z0-9._/-]+\.md)`"
)

#: Repo-root-absolute spec reference (canonical §7.9 form): broken when the path
#: does not exist under the repo root. Conscious copy of the §7.9 pattern.
_SPEC_REF_RE = re.compile(r"`(docs/spec/[A-Za-z0-9._/-]+\.md)`")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Blocking gate-workflow pre-flight link check (exit 0/1).",
    )
    parser.add_argument(
        "--engine-dir", default=None,
        help="Materialized engine directory containing DIST-SOURCE (the pin the "
             "arbiter consumes). Required for a real gate run; absent → MISSING.",
    )
    parser.add_argument(
        "--root", default=None,
        help="Git repository root for resolving docs/spec/ refs (default: cwd).",
    )
    return parser.parse_args()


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
        path = os.path.join(engine_dir, name)
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        rel = os.path.relpath(path, root)
        for m in _ENGINE_FORBIDDEN_LINK_RE.finditer(text):
            broken.append(f"{rel}: {m.group(1)}")
        for m in _SPEC_REF_RE.finditer(text):
            if not os.path.isfile(os.path.join(root, *m.group(1).split("/"))):
                broken.append(f"{rel}: {m.group(1)} (missing under repo root)")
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


def main():
    args = parse_args()
    verdict, detail, code = check_gate_preflight(args.engine_dir, args.root)
    if verdict == "OK":
        print("preflight-links: OK", flush=True)
    elif verdict == "SKIPPED":
        print(f"preflight-links: SKIPPED | {detail}", flush=True)
    elif verdict == "MISSING":
        print(f"preflight-links: MISSING | {detail}", flush=True)
    else:  # BROKEN
        print(
            f"preflight-links: BROKEN {detail} → fix: rewrite to sibling/spec "
            f"form, regenerate via gen_engine.sh, re-run",
            flush=True,
        )
    sys.exit(code)


if __name__ == "__main__":
    main()
