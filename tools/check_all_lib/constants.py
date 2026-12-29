"""Shared constants and reference regexes of the check-all module.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Values, wording and order are behavior — copied verbatim from
the pre-split monolith (``_parse_version`` lives in ``manifest_io``).
"""
import re

import docmeta

#: Maximum content lines per document (documentation-rules §7.3).
LINE_LIMIT = 200

#: Archive path prefixes: documents under these prefixes are silently
#: excluded from every check pass (documenter-service §Archive, §Audit tool).
#: Single source of truth moved to docmeta.ARCHIVE_PREFIXES (extended with
#: `docs/archive/`, the retired RU mirror tree) so direct validate() callers
#: get the same surgical has_translation tolerance (consensus sess-v3-debt-sel5).
_ARCHIVE_PREFIXES = docmeta.ARCHIVE_PREFIXES

#: Docs-tree roots, in canonical resolution order (spec first, then guide,
#: then the legacy en tree; docs/ru retired 2026-11-27, spec-guide migration).
_DOC_ROOTS = ("docs/spec/", "docs/guide/", "docs/en/")


#: Known pin aliases — forbidden prefixes for engine/arbiter fields.
#: These are convenience shortcuts that must never appear in a brief header
#: value; every real pin uses a semver tag or draft@sha form (_canonical_re).
_KNOWN_PIN_ALIASES = {
    "v2-latest",  # v2 engine pin shortcut (sess-v2-engine-pin)
    "v1-latest",  # v1 engine pin shortcut
    "latest",     # generic latest pointer
    "master",     # default branch name
}

#: --rule group tokens -> concrete finding-rule names they enable.
_RULES_BY_GROUP = {
    "line-count": {"line-count"},
    "changelog": {"changelog-path-missing", "changelog-path-location"},
    "cross-ref": {"missing-reference", "broken-anchor", "unresolved-reference",
                  "ambiguous-section-reference", "exempt-reference"},
    "manifest-parity": {"manifest-drift", "orphan", "parity-skipped"},
    "naming": {"naming"},
    "link-integrity": {"docs-manifest-link", "code-docs-link"},
    "schema": {
        "frontmatter", "required-field", "version-format",
        "last-modified-deprecated", "unknown-key", "references-non-index",
    },
    "backlog-schema": {"backlog-id-format","backlog-id-duplicate",
                       "backlog-missing-field","backlog-hash-format",
                       "backlog-status-enum","backlog-severity-enum",
                       "backlog-subjects","backlog-field-length",
                       # check-9 active (consensus sess-v3-debt-t7) + check-10
                       # registered-but-inert stub (see check_backlog_schema).
                       "backlog-superseded-by","backlog-annotation-date-format"},
    "guide-stale": {"guide-stale"},
    "manifest-source-drift": {"manifest-source-drift"},
    "engine-links": {"engine-link-forbidden-form"},
    "tools-inventory": {"tools-inventory-drift"},
    "ca3-skipguard": {"ca3-skipguard"},
    "wal-vs-guard": {"wal-vs-guard"},
    "brief-header": {"brief-header"},
    # Registered stub — see check_guarantee_marker (empty predicate). Consensus
    # sess-v3-sel-1-closure / BLG-sess-sel-1; activation gated by BLG-sess-sel-2.
    "guarantee-marker": {"guarantee-marker"},
    # DOC-A-16: manifest-tracked docs deleted on disk but still registered.
    "controlled-file-deletion": {"controlled-file-deletion"},
    # Composite advisory: sole audit engine, pre-commit hook wiring,
    # classify_bump read-only discipline, skill no-git policy.
    "audit-invariants": {"audit-invariants"},
    # Composite advisory: review-language-compliance (advisory low — presence-only regex scan of sessions/*/review-*.md for unexplained sess-/BLG identifiers and >3-char all-caps acronyms lacking a Russian same-line gloss; never high, never-gating; consensus sess-v3-moddogfood-oplang D4).
    "review-language-compliance": {"review-language-compliance"},
    # Advisory medium/low: knowledge facet↔manifest parity + web trail/queue
    # (consensus sess-v5-role-knowledge-acquisition T4 P1/P2/cross-role +
    # sess-v5-role-knowledge-web-acquisition §5 W1/W2; never-gating, never high;
    # hardcoded glob knowledge/* — role directory names frozen by approve A4).
    "knowledge-parity": {"knowledge-facet-orphan", "knowledge-manifest-dangling",
                         "knowledge-facet-crossrole", "knowledge-web-trail-missing",
                         "knowledge-webqueue-jam", "knowledge-webqueue-aged"},
    # Composite advisory (consensus sess-v4-docsep D7 / AI-4): host/container
    # boundary audit — five predicates, addressate = local host operator
    # (Q1=A); silent without <root>/.council/; never high, never-gating.
    "host-boundary": {"host-boundary"},
    # Advisory low (consensus sess-v5-d5-backlog-archaeology D5): backlog
    # evidence carriers — cited git shas + session paths/ids must exist;
    # presence/evidence-only, never-gating.
    "backlog-evidence-exists": {"backlog-evidence-exists"},
}

#: Backwards-compatible alias for existing callers that reference RULE_GROUPS.
RULE_GROUPS = _RULES_BY_GROUP

_KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# Reference patterns (rule-4). Names are self-descriptive.
_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_PATH_REF_RE = re.compile(
    r"(?<![\w/.-])(docs/(?:spec|guide|en|ru)/[\w./-]+\.md)(?![\w-])")
# §Name references: leading uppercase/digit token, then further Capitalized or
# dotted-numeric tokens; stops at lowercase prose, punctuation, brackets.
_SECTION_TOK_RE = re.compile(r"[A-Z0-9][\w&'’/.-]*(?:[ \t]+[A-Z0-9][\w&'’/.-]*)*")
_SECTION_REF_RE = re.compile(r"§[ \t]*")
_BACKTICK_REF_RE = re.compile(r"`([^`\s]+\.md)`")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->")

#: Same-line file detection for §Name context (rule-4 resolver): bare
#: backticked tokens (including the markdown-link form) and paths with or
#: without backticks — `docs/en/<...>.md`, `<dir>/<file>.md`, bare
#: `<file>.md`. Trailing punctuation is stripped before resolution;
#: http/mailto schemes and generic names (index.md) are rejected downstream.
_BACKTICK_TOKEN_RE = re.compile(r"`([^`\s]+)`")
_SAMELINE_PATH_RE = re.compile(
    r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.md)(?![\w-])")

#: Bold pseudo-heading lead-ins `**Name:**` (the colon typically sits INSIDE
#: the closing asterisks in this corpus). Documents reference these in prose
#: (§Failure semantics, §Pre-audit gate, §Authority rule) but they are not
#: ATX headings. Captured text may contain a trailing colon; strip it.
_BOLD_LEAD_RE = re.compile(r"\*\*([^*\n:：]+?)\s*[:：]?\s*\*\*")

#: Bare file basenames that carry no targeting information on a reference
#: line (`index.md` alone says nothing about which document is meant).
_GENERIC_MD_NAMES = {"index.md", "readme.md"}

# ---------------------------------------------------------------------------
# link-integrity (consensus sess-operator-surface-split, O-3)
# ---------------------------------------------------------------------------

#: docs/... path token, anchored left on a non-path character so that prose
#: like `mvp-interfaces.md` is not mistaken for a path and `docs/en` inside
#: longer words is not partially matched. Shared by the docs side (markdown
#: body) and the code side (comments/docstrings).
_LINK_DOC_PATH_RE = re.compile(
    r"(?<![\w/.-])(docs/(?:spec|guide|en|ru)/[\w./-]+\.md)(?![\w-])")

#: Package directories whose Python comments/docstrings are scanned for
#: code→docs references. The Council service packages were deleted in the
#: 2026-11-19 reconstruction (sess-documenter-concept-revision); the list is
#: empty, so the code→docs pass is inert. Kept as an extension point.
LINK_INTEGRITY_CODE_DIRS = ()