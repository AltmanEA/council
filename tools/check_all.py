#!/usr/bin/env python3
"""Deterministic documentation compliance rule suite (Stage B, plan
sess-doc-reliability-algo). Full-scan over <root>/docs/en per the consensus
decision. stdlib + PyYAML only, Python 3.11+.

Controlled-file-deletion (DOC-A-16): detects git-tracked deletions of
manifest-registered documents — medium, never high. DOC-M-02 allows
subprocess.run on git here; tools/ itself is exempt from the skill's
no-git restriction (consensus sess-docs-rules-exemptions).
Audit-invariants (DOC-A-01/A-17/C-03/M-02): composite advisory check
covering sole audit engine, pre-commit hook wiring, classify_bump read-only,
and Documentation Worker skill no-git discipline — medium ceiling, never high.

Implements the deterministic subset of the compliance rules listed in
`docs/en/documenter-service/mvp-interfaces.md` §Compliance rules scanned:
per that list's closing sentence, "Rules 3 (glossary terms) and 5
(abstraction consistency) remain skill/AI-reserved judgments; rules 1, 2, 4,
6 and the naming/schema checks are deterministic". This module implements
ONLY the deterministic side:

  rule-1  line-count           high    content lines <= 200 per doc
                                          (formula: tests_helpers.content_line_count)
  rule-2  changelog-existence  delegated to docmeta.validate
                                          (changelog-path-missing / changelog-path-location)
  rule-4  cross-ref-anchors    file references: high when a referenced
                                          docs/en file is missing; LOW
                                          `exempt-reference` when the token sits
                                          in implementation territory (AGENTS.md
                                          §1.6: root *.md, fallback/, .agents/)
                                          anchors (#fragment): medium
                                          §Name refs: see resolver posture
                                          (high / medium / low by context)
  rule-6  manifest-parity      high "manifest-drift" (regenerate-and-diff via
                                          gen_manifest, byte-compare) + high
                                          "orphan" (docs/en file absent from
                                          generated entries, not covered by an
                                          allow_non_index_paths parent index)
  naming  documentation-rules §7.1       high    kebab-case folders under docs/en,
                                          index.md convention unless
                                          allow_non_index_paths
  schema  docmeta.validate     native   frontmatter schema, version-format,
                                          last-modified-deprecated, unknown-key,
                                          references-non-index
  link-integrity (CI guard, consensus sess-operator-surface-split O-3):
          docs→manifest        high    a docs/spec (or docs/guide) document references a
                                          docs/... path that does not exist or is
                                          not registered in docs-manifest.yaml
                                          (hard fail — ADR-003 precedent for a
                                          prose invariant enforced by CI)
          code→docs            warning comments/docstrings under scanned package
                                          dirs (LINK_INTEGRITY_CODE_DIRS; empty
                                          since the 2026-11-19 reconstruction)
                                          referencing a missing/unregistered docs/
                                          path: WARN-ONLY by contract (worktree
                                          drift must not block legitimate
                                          changesets); --strict-links promotes
                                          these to blocking for clean pre-merge
                                          runs

  core-root resolution (--core-root C): when a docs reference token fails to
                                          resolve within the audited host corpus,
                                          the tool falls back to <C>/docs/spec/
                                          (Spec+Guide) or <C>/docs/en/ (legacy)
                                          as a second, read-only resolution space.
                                          Core files are never merged into the
                                          host corpus (no parity/orphan checks
                                          on them).

NON-CLAIM (normative): rules 3 (glossary terms) and 5 (abstraction
consistency) are skill/AI-reserved and NOT implemented here. This tool NEVER
advertises coverage of "rules 1-6".

rule-4 resolver posture: pragmatic but tuned to keep the pre-commit gate
usable (alert fatigue drives operators to --no-verify). Relative paths
(`../x.md`, `x.md`) resolve against the containing FILE PATH first, then the
containing directory, then docs/en, then a corpus-unique basename; a
`<dir>/index.md`-style token also collapses to a flat `<dir>.md` sibling
(`error-management/index.md` -> `error-management.md`). §Name references
then resolve through a cascade: the *.md token immediately preceding the §
binds as the target file — hit against its headings/bold pseudo-headings
passes, miss is high "broken-anchor"; an implementation file
(AGENTS.md, fallback/, .agents/; AGENTS.md §1.6) is verified against that
real file and never exceeds LOW; otherwise the containing file and
canonical-id hints are checked, then a corpus-wide heading index — a unique
match passes, multiple matches yield LOW "ambiguous-section-reference"
(max 3 candidates), zero matches yield medium "unresolved-reference" (the
signal worth keeping); numeric §Names (§7.3, §2.2.3) are
implementation-style and never exceed LOW.

CLI:
  python3 tools/check_all.py [--root DIR] [--core-root DIR] [--json] [--severity low|medium|high|warning]
                             [--rule ID ...] [--strict] [--strict-links]

Exit codes:
  0  no reported findings (clean — silent when clean)
  1  reported findings present, none high-severity
  2  at least one high-severity reported (critical) — OR — internal error
     (crash, unreadable corpus), bad --rule token (fail loud, stderr has
     `check_all: INTERNAL ERROR` / `ERROR:` to distinguish from `🚨`).

--severity SEV sets the minimum severity that is REPORTED (default: low).
--strict is equivalent to --severity warning (report everything).

--json emits one JSON object per line (EventSink-shaped: flat, no document
text): {"rule", "severity", "file", "description"}.

The DEFAULT human-readable format obeys the token contract with
tools/hooks/pre-commit: one finding per line as
`rule=<rule-id> severity=<low|medium|high> file=<path> <description>`
(the hook greps the literal `severity=high` in block mode); no document
text appears on the line.
"""
from __future__ import annotations

import os
import sys

_TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS_DIR)

# VA2 reverse pin delivery (2026-12-31): the document-home writer cluster
# (header_geometry, docmeta, gen_manifest) is delivered next to this facade —
# materialized from the dist/bundle.lock pin in the Council dev workspace
# (tools/sync_docshome.sh) or installed by the 15-docshome section on hosts.
# Fail closed with an actionable message when the pin is not materialized.
_MISSING_WRITERS = [n for n in ("header_geometry.py", "docmeta.py",
                                "gen_manifest.py")
                    if not os.path.isfile(os.path.join(_TOOLS_DIR, n))]
if _MISSING_WRITERS:
    sys.stderr.write(
        "check_all: INTERNAL ERROR — document-home writer cluster missing "
        "next to check_all.py (%s).\n"
        "remediation: run `bash tools/sync_docshome.sh` (pinned delivery "
        "from dist/bundle.lock); on a host reinstall the 15-docshome "
        "section.\n" % ", ".join(_MISSING_WRITERS))
    raise SystemExit(2)

import gen_manifest  # noqa: F401  (facade dependency; kept as module attribute)
import tests_helpers  # noqa: F401  (facade dependency; kept as module attribute)

from docmeta import DocMetaError, is_archived
import docmeta  # noqa: F401,E402  (facade dependency; kept as module attribute)

from check_all_lib.constants import LINE_LIMIT, LINK_INTEGRITY_CODE_DIRS
from check_all_lib.constants import RULE_GROUPS, _BOLD_LEAD_RE
from check_all_lib.constants import _LINK_DOC_PATH_RE, _PATH_REF_RE
from check_all_lib.constants import _SECTION_REF_RE

from check_all_lib.corpus import _visible_lines, _Corpus

from check_all_lib.rules_core import check_rule1_line_count
from check_all_lib.rules_core import check_rule2_changelog
from check_all_lib.rules_core import check_rule4_cross_refs
from check_all_lib.rules_core import check_rule6_manifest_parity
from check_all_lib.rules_core import check_naming, check_schema

from check_all_lib.link_integrity import check_link_integrity
from check_all_lib.link_integrity import _registered_doc_paths

from check_all_lib.backlog_schema import check_backlog_schema
from check_all_lib.backlog_schema import _ANNOTATION_DATE_FORMAT_ACTIVATED
from check_all_lib.glossary import parse_glossary
from check_all_lib.dates import _ISO_DATE_RE, _RU_DATE_RE
from check_all_lib.dates import _RU_MONTH_NAMES, _bad_iso_date_tokens
from check_all_lib.dates import _bad_ru_date_tokens

from check_all_lib.guide_stale import check_guide_stale
from check_all_lib.manifest_source_drift import check_manifest_source_drift
from check_all_lib.engine_links import check_engine_links
from check_all_lib.tools_inventory import check_tools_inventory

from check_all_lib.ca3_skipguard import check_ca3_skipguard
from check_all_lib.wal_vs_guard import check_wal_vs_guard
from check_all_lib.guarantee_marker import check_guarantee_marker
from check_all_lib.brief_header import check_brief_header
from check_all_lib.brief_header import _REASON_MARKERS

from check_all_lib.controlled_deletion import check_controlled_file_deletion
from check_all_lib.audit_invariants import check_audit_invariants
from check_all_lib.review_language import check_review_language_compliance
from check_all_lib.knowledge_parity import check_knowledge_parity
from check_all_lib.host_boundary import check_host_boundary
from check_all_lib.backlog_evidence import check_backlog_evidence_exists

from check_all_lib.dispatch import RULE_DISPATCH, scan
from check_all_lib.cli import EPILOG, main

__all__ = ["Finding", "scan", "main"]

if __name__ == "__main__":
    sys.exit(main())