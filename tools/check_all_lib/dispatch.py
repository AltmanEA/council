"""Dispatch table and whole-corpus scan of the check-all module.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  RULE_DISPATCH keeps the exact 22 entries in the exact original
order (None callables for the special-cased on-disk advisories); scan
keeps the exact ``ValueError`` message list, ``all`` handling, ``_``→``-``
normalization, corpus-exclusion set and sort key from the pre-split
monolith.
"""
import tests_helpers

from .corpus import _Corpus
from .constants import RULE_GROUPS
from .rules_core import (check_rule1_line_count, check_rule2_changelog,
                         check_rule4_cross_refs, check_rule6_manifest_parity,
                         check_naming, check_schema)
from .link_integrity import check_link_integrity
from .backlog_schema import check_backlog_schema
from .guide_stale import check_guide_stale
from .manifest_source_drift import check_manifest_source_drift
from .engine_links import check_engine_links
from .tools_inventory import check_tools_inventory
from .ca3_skipguard import check_ca3_skipguard
from .wal_vs_guard import check_wal_vs_guard
from .guarantee_marker import check_guarantee_marker
from .brief_header import check_brief_header
from .controlled_deletion import check_controlled_file_deletion
from .audit_invariants import check_audit_invariants
from .review_language import check_review_language_compliance
from .knowledge_parity import check_knowledge_parity
from .host_boundary import check_host_boundary
from .backlog_evidence import check_backlog_evidence_exists

RULE_DISPATCH = [
    ("line-count", check_rule1_line_count),
    ("changelog", check_rule2_changelog),
    ("cross-ref", check_rule4_cross_refs),
    ("manifest-parity", check_rule6_manifest_parity),
    ("naming", check_naming),
    ("schema", check_schema),
    ("link-integrity", check_link_integrity),
    ("backlog-schema", None),  # special-cased in scan() — takes root, not corpus
    ("guide-stale", None),     # special-cased in scan() — operates on on-disk manifest
    ("manifest-source-drift", None),  # special-cased in scan() — on-disk manifest + sources
    ("engine-links", None),    # special-cased in scan() — draft/ + draft-pinned engines, no corpus
    ("tools-inventory", None), # special-cased in scan() — tools/README.md vs disk, no corpus
    ("ca3-skipguard", None),   # special-cased in scan() — sessions/*/task-brief.md, no corpus
    ("wal-vs-guard", None),    # special-cased in scan() — sessions/*/task-brief.md + wal.jsonl, no corpus
    ("guarantee-marker", None),  # special-cased in scan() — draft/fallback protocol + sessions/*/selector-*.md, no corpus (presence-only, activated consensus sess-v3-sel-2-markers)
    ("brief-header", None),    # special-cased — sessions/*/task-brief*.md, no corpus
    ("controlled-file-deletion", None),  # special-cased — git ls-files --deleted + manifest overlay
    ("audit-invariants", None),         # special-cased — composite advisory (sole-engine, hook, classify_bump, skill-no-git)
    ("review-language-compliance", None),  # special-cased in scan() — sessions/*/review-*.md, no corpus (D4 consensus sess-v3-moddogfood-oplang)
    ("knowledge-parity", None),  # special-cased in scan() — knowledge/* role dirs + web-queue.md, no corpus (consensus sess-v5-role-knowledge-acquisition T4 / -web-acquisition §5)
    ("host-boundary", None),  # special-cased in scan() — <root>/.council boundary audit, no corpus (consensus sess-v4-docsep D7 / AI-4)
    ("backlog-evidence-exists", None),  # special-cased in scan() — backlog/project-backlog.md evidence carriers, no corpus (consensus sess-v5-d5-backlog-archaeology D5)
]

#: Groups that need no _Corpus (on-disk advisories; split helper for scan).
_CORPUS_EXEMPT_GROUPS = frozenset({
    "backlog-schema", "manifest-source-drift", "engine-links",
    "tools-inventory", "ca3-skipguard", "wal-vs-guard", "guarantee-marker",
    "brief-header", "controlled-file-deletion", "audit-invariants",
    "review-language-compliance", "knowledge-parity", "host-boundary",
    "backlog-evidence-exists"})


def _normalize_rule(r: str) -> str:
    """Trim, lowercase and normalize ``_``→``-`` a --rule token."""
    return r.strip().lower().replace("_", "-")


def _resolve_enabled(rules) -> set:
    """Enabled group set from the --rule iterable (None → all); unknown
    token raises ValueError with the exact original message list."""
    if rules is None:
        return {name for name, _ in RULE_DISPATCH}
    enabled = set()
    for r in rules:
        key = _normalize_rule(r)
        if key in ("all",):
            enabled = {name for name, _ in RULE_DISPATCH}
        elif key in RULE_GROUPS:
            enabled.add(key)
        else:
            raise ValueError(f"unknown --rule {r!r}; valid: "
                             + ", ".join(sorted(RULE_GROUPS)) + ", all")
    return enabled


def _dispatch_corpus_rule(name: str, fn, corpus, strict_links: bool) -> list:
    """Findings of one corpus-backed group (split helper; link-integrity
    carries strict_links, the others take the corpus only)."""
    if name == "link-integrity":
        return fn(corpus, strict_links=strict_links)
    return fn(corpus)


def _dispatch_root_rule_a(name: str, root: str):
    """First half of the special-cased dispatch (split helper; returns the
    findings list or None when the group is not in this half)."""
    if name == "backlog-schema":
        return check_backlog_schema(root)
    if name == "guide-stale":
        return check_guide_stale(root)
    if name == "manifest-source-drift":
        return check_manifest_source_drift(root)
    if name == "engine-links":
        return check_engine_links(root)
    if name == "tools-inventory":
        return check_tools_inventory(root)
    if name == "ca3-skipguard":
        return check_ca3_skipguard(root)
    if name == "wal-vs-guard":
        return check_wal_vs_guard(root)
    if name == "guarantee-marker":
        return check_guarantee_marker(root)
    return None


def _dispatch_root_rule_b(name: str, root: str):
    """Second half of the special-cased dispatch (split helper; returns the
    findings list or None when the group is not in this half)."""
    if name == "brief-header":
        return check_brief_header(root)
    if name == "controlled-file-deletion":
        return check_controlled_file_deletion(root)
    if name == "audit-invariants":
        return check_audit_invariants(root)
    if name == "review-language-compliance":
        return check_review_language_compliance(root)
    if name == "knowledge-parity":
        return check_knowledge_parity(root)
    if name == "host-boundary":
        return check_host_boundary(root)
    if name == "backlog-evidence-exists":
        return check_backlog_evidence_exists(root)
    return None


def _dispatch_root_rule(name: str, root: str) -> list:
    """Findings of one special-cased on-disk group (split helper; exact
    original special-cased dispatch behavior)."""
    findings = _dispatch_root_rule_a(name, root)
    if findings is not None:
        return findings
    findings = _dispatch_root_rule_b(name, root)
    if findings is not None:
        return findings
    return []


def _run_dispatch(root: str, enabled: set, corpus, strict_links: bool) -> list:
    """Run every enabled group in RULE_DISPATCH order (split helper)."""
    findings = []
    for name, fn in RULE_DISPATCH:
        if fn is None:
            if name in enabled:
                findings.extend(_dispatch_root_rule(name, root))
        elif name in enabled:
            findings.extend(_dispatch_corpus_rule(name, fn, corpus,
                                                  strict_links))
    return findings


def scan(root: str, rules=None, strict_links: bool = False, core_root: str = None) -> list:
    """Run enabled rule groups over the whole corpus; return findings (dicts).

    `rules` is an iterable of --rule group tokens or None for all. Unreadable
    files and missing docs/en raise OSError (mapped to exit 2 by main()).
    `strict_links` promotes link-integrity code→docs warnings to blocking
    (consensus sess-operator-surface-split O-3, clean pre-merge mode).
    `core_root` is an optional second read-only resolution space; when set,
    reference tokens that fail within the host corpus fall back to
    ``<core_root>/docs/spec/`` (Spec+Guide) or ``<core_root>/docs/en/``
    (legacy) — dual-root cross-resolution."""
    enabled = _resolve_enabled(rules)
    # backlog-schema doesn't need a corpus — it operates on <root>/backlog/
    has_backlog = "backlog-schema" in enabled
    # Only build _Corpus if there's a group that needs it
    docs_needing_corps = enabled - _CORPUS_EXEMPT_GROUPS
    corpus = None
    if docs_needing_corps:
        corpus = _Corpus(root, core_root=core_root)
    findings = _run_dispatch(root, enabled, corpus, strict_links)
    findings.sort(key=lambda f: (-tests_helpers.severity_rank(f["severity"]),
                                 f["file"], f["rule"], f["description"]))
    return findings