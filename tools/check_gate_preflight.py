#!/usr/bin/env python3
"""check_gate_preflight.py — blocking gate-workflow pre-flight link check.

Usage:
    python3 tools/check_gate_preflight.py [--engine-dir DIR] [--root DIR]

MANDATORY pre-flight before opening a dogfood gate window (rehearsal-plan.md
П.0/П.6; arbiter-gate-rules.md pre-flight rule; consensus sess-fix-gate-preflight-links,
BLG-sess-doc-4). Unlike the never-gating audit (tools/check_protocol.py engine-links
advisory) and the warn-only check_engine_sync.py, THIS tool is a gate instrument:
it exits non-zero when the engine the arbiter will consume carries broken links.

Scope (consensus sess-fix-gate-preflight-links, SUBJ-002): ONLY the materialized
pin engine tree passed via --engine-dir (what the arbiter actually reads). The
draft/ working copy is covered daily by the check_protocol.py engine-links advisory and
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

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_gate_preflight_lib.checks import check_engine_tree, check_gate_preflight, is_v1_exempt  # noqa: E402,F401
from check_gate_preflight_lib.cli import main, parse_args  # noqa: E402,F401  (slice B lands cli.py)

if __name__ == "__main__":
    main()