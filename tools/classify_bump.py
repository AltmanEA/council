#!/usr/bin/env python3
"""Version-bump classifier (Stage C, plan sess-doc-reliability-algo).

Model: "AI proposes, algorithm records". This tool only PROPOSES a bump kind
for a candidate document; it never writes document content, changelogs, or the
manifest. Pipeline: the Documentation Worker skill prepares a candidate (the
FULL new text of the document, frontmatter included) -> classify_bump.py
classifies the disk->candidate diff -> operator Approves -> the skill calls
bump_version.py --kind <approved> --note <verbatim>. The only file this tool
ever writes is its own JSONL decision log under tools/state/ (suppressed with
--no-log; never written in --report mode).

Classifier per consensus sess-doc-reliability-algo (SUBJ-003): first rule
match wins, top-down: major (external-heading-removed / required-key-removed /
abstraction-changed) -> patch (token-overlap-patch) -> minor
(structural-minor) -> ambiguous-default-minor. Ambiguous defaults to minor
with an explicit warning citing documentation-rules §7.5 ("never silent patch").
Escalated outcomes (major or ambiguous) are printed in the documentation-rules §6
format (options + recommendation). The --report gate enforces the HCD metric:
escalation rate > ESCALATION_RATE_MAX => "classifier requires redesign".

Dual-tree awareness (M1): documents with type=guide in the manifest are
classified as "skipped-guide" (kind None), exit 0, NO log entry (guide docs are
not subject to version-bump classification). Spec/legacy-en behave as before.

The §-reference resolver is REUSED from check_docs._Corpus as-is (never
forked); document paths are resolved ONLY via gen_manifest.build_entries
(no blind filesystem scans). stdlib + PyYAML (via docmeta) only, Python 3.11+.

Thin facade: the classification logic lives in the private package
``tools/classify_bump_lib/`` (nothing there is a public contract — this file's
``__all__`` is). Import-time side effect (preserved contract): the ``tools/``
directory is inserted at the front of ``sys.path`` and the ``check_docs``,
``docmeta``, ``gen_manifest`` and ``tests_helpers`` facades imported, so they
stay module attributes and the module works from any working directory.

CLI:
    python3 tools/classify_bump.py --id <doc-id> --candidate <file|->
        [--root DIR] [--json] [--log <path>] [--no-log]
    python3 tools/classify_bump.py --report [--root DIR] [--json] [--log <path>]

Exit codes (also printed by --help):
    0  classification succeeded, identical candidate, guide-skip, or --report within gate
    2  usage/refusal: unknown id (not in build_entries), unreadable candidate,
       candidate fails docmeta.parse_header (identical is checked first), or a
       corpus read error
    3  only --report: escalation rate exceeds ESCALATION_RATE_MAX
"""
from __future__ import annotations

import os
import sys

_TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS_DIR)

# VA2 reverse pin delivery: the document-home writers must be materialized
# next to this facade (dist/bundle.lock pin via tools/sync_docshome.sh, or the
# 15-docshome section on hosts).  Fail closed when the pin is not present.
_MISSING_WRITERS = [n for n in ("header_geometry.py", "docmeta.py",
                                "gen_manifest.py", "tests_helpers.py",
                                "check_docs.py")
                    if not os.path.isfile(os.path.join(_TOOLS_DIR, n))]
if _MISSING_WRITERS:
    sys.stderr.write(
        "classify_bump: ERROR — document-home support modules missing "
        "next to classify_bump.py (%s).\n"
        "remediation: run `bash tools/sync_docshome.sh` (pinned delivery "
        "from dist/bundle.lock); on a host reinstall the 15-docshome "
        "section.\n" % ", ".join(_MISSING_WRITERS))
    raise SystemExit(2)

import check_docs  # noqa: F401,E402  (module attribute by fact of import)
import docmeta  # noqa: F401,E402  (module attribute by fact of import)
import gen_manifest  # noqa: F401,E402  (module attribute by fact of import)
import tests_helpers  # noqa: F401,E402  (module attribute by fact of import)
from docmeta import DocMetaError  # noqa: F401,E402

from classify_bump_lib.classifier import classify  # noqa: E402
from classify_bump_lib.cli import main  # noqa: E402
from classify_bump_lib.constants import ESCALATION_RATE_MAX, LOG_REL, TOKEN_OVERLAP_MIN
from classify_bump_lib.errors import ClassifyError  # noqa: E402
from classify_bump_lib.reporting import report  # noqa: E402,F401

__all__ = ["ClassifyError", "classify", "report", "main"]

if __name__ == "__main__":
    sys.exit(main())
