#!/usr/bin/env python3
"""Deterministic Council protocol compliance audit engine (protocol domain).

Owned by Council (``boundary:audit-engine``).  The documentation-domain rules
(line-count, changelog, cross-ref, manifest-parity, naming, schema,
link-integrity, guide-stale, manifest-source-drift, controlled-file-deletion,
audit-invariants) belong to the separate document audit engine
(``boundary:document-audit-engine``, council-docs ``tools/check_docs.py``);
this engine runs the Council-workspace/protocol rule groups only.  stdlib only,
Python 3.11+.

Deterministic protocol checks (advisory, never gating):

  backlog-schema               advisory validation of backlog/project-backlog.md
  engine-links                 forbidden ../docs/ and draft/ link forms in
                               draft/ + draft-pinned .engine/ sources
  tools-inventory              tools/README.md canonical table vs disk listing
  ca3-skipguard                task brief declaring enable_clarification_pass
                               without a CA-3 trace or skip marker
  wal-vs-guard                 session brief / wal.jsonl starter-ritual and
                               guard-anchor checks
  guarantee-marker             presence-only class-token scanner
  brief-header                 Provenance-header sanity check of session briefs
  review-language-compliance   presence-only review-language scan
  knowledge-parity             knowledge facet↔manifest parity and web trail
  host-boundary                host/container boundary audit (<root>/.council/)
  backlog-evidence-exists      backlog evidence carriers exist

CLI:
  python3 tools/check_protocol.py [--root DIR] [--json]
                                  [--severity low|medium|high|warning]
                                  [--rule ID ...] [--strict]

Exit codes:
  0  no reported findings (clean — silent when clean)
  1  reported findings present, none high-severity
  2  at least one high-severity reported (critical) — OR — internal error
     (crash), bad --rule token (fail loud, stderr has
     `check_protocol: INTERNAL ERROR` / `ERROR:` to distinguish from `🚨`).

--severity SEV sets the minimum severity that is REPORTED (default: low).
--strict is equivalent to --severity warning (report everything).

--json emits one JSON object per line (EventSink-shaped: flat, no document
text): {"rule", "severity", "file", "description"}.

The DEFAULT human-readable format obeys the token contract with the
pre-commit hook: one finding per line as
`rule=<rule-id> severity=<severity> file=<path> <description>`
(the hook greps the literal `severity=high` in block mode); no document
text appears on the line.
"""
from __future__ import annotations

import os
import sys

_TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS_DIR)

# Reverse pin delivery (VA2 + step 2 boundary refactor): the shared text
# helpers are owned by council-docs and materialized next to this facade by
# `tools/sync_docshome.sh` (dev workspace) or the 15-docshome section (hosts).
# Fail closed with an actionable message when the pin is not materialized.
_MISSING_HELPERS = [n for n in ("tests_helpers.py",)
                    if not os.path.isfile(os.path.join(_TOOLS_DIR, n))]
if _MISSING_HELPERS:
    sys.stderr.write(
        "check_protocol: INTERNAL ERROR — document-home helper module "
        "missing next to check_protocol.py (%s).\n"
        "remediation: run `bash tools/sync_docshome.sh` (pinned delivery "
        "from dist/bundle.lock); on a host reinstall the 15-docshome "
        "section.\n" % ", ".join(_MISSING_HELPERS))
    raise SystemExit(2)

import tests_helpers  # noqa: F401,E402  (facade dependency; kept as module attribute)

from check_protocol_lib.constants import RULE_GROUPS  # noqa: E402
from check_protocol_lib.constants import _KNOWN_PIN_ALIASES  # noqa: F401,E402

from check_protocol_lib.backlog_schema import check_backlog_schema
from check_protocol_lib.backlog_schema import _ANNOTATION_DATE_FORMAT_ACTIVATED
from check_protocol_lib.dates import _ISO_DATE_RE, _RU_DATE_RE  # noqa: F401
from check_protocol_lib.dates import _RU_MONTH_NAMES  # noqa: F401
from check_protocol_lib.dates import _bad_iso_date_tokens, _bad_ru_date_tokens  # noqa: F401
from check_protocol_lib.engine_links import check_engine_links
from check_protocol_lib.tools_inventory import check_tools_inventory
from check_protocol_lib.ca3_skipguard import check_ca3_skipguard
from check_protocol_lib.wal_vs_guard import check_wal_vs_guard
from check_protocol_lib.guarantee_marker import check_guarantee_marker
from check_protocol_lib.brief_header import check_brief_header
from check_protocol_lib.brief_header import _REASON_MARKERS
from check_protocol_lib.review_language import check_review_language_compliance
from check_protocol_lib.knowledge_parity import check_knowledge_parity
from check_protocol_lib.host_boundary import check_host_boundary
from check_protocol_lib.backlog_evidence import check_backlog_evidence_exists

from check_protocol_lib.dispatch import RULE_DISPATCH, scan  # noqa: E402
from check_protocol_lib.cli import EPILOG, main  # noqa: E402

__all__ = ["scan", "main"]

if __name__ == "__main__":
    sys.exit(main())
