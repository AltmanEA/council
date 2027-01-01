"""Dispatch table and scan of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  RULE_DISPATCH keeps the exact 11 Council-workspace/protocol entries
in the exact original order; scan keeps the ``ValueError`` message list,
``all`` handling, ``_``→``-`` normalization and sort key from the
pre-split monolith.
"""
import tests_helpers

from .constants import RULE_GROUPS
from .backlog_schema import check_backlog_schema
from .engine_links import check_engine_links
from .tools_inventory import check_tools_inventory
from .ca3_skipguard import check_ca3_skipguard
from .wal_vs_guard import check_wal_vs_guard
from .guarantee_marker import check_guarantee_marker
from .brief_header import check_brief_header
from .review_language import check_review_language_compliance
from .knowledge_parity import check_knowledge_parity
from .host_boundary import check_host_boundary
from .backlog_evidence import check_backlog_evidence_exists

RULE_DISPATCH = [
    ("backlog-schema", check_backlog_schema),
    ("engine-links", check_engine_links),
    ("tools-inventory", check_tools_inventory),
    ("ca3-skipguard", check_ca3_skipguard),
    ("wal-vs-guard", check_wal_vs_guard),
    ("guarantee-marker", check_guarantee_marker),
    ("brief-header", check_brief_header),
    ("review-language-compliance", check_review_language_compliance),
    ("knowledge-parity", check_knowledge_parity),
    ("host-boundary", check_host_boundary),
    ("backlog-evidence-exists", check_backlog_evidence_exists),
]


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


def scan(root: str, rules=None) -> list:
    """Run enabled protocol rule groups over the workspace; return findings.

    `rules` is an iterable of --rule group tokens or None for all.  Every
    protocol group operates on disk under ``root`` (no documentation corpus);
    unreadable artifacts are skipped silently inside the individual checks
    (never crash the scan)."""
    enabled = _resolve_enabled(rules)
    findings = []
    for name, fn in RULE_DISPATCH:
        if name in enabled:
            findings.extend(fn(root))
    findings.sort(key=lambda f: (-tests_helpers.severity_rank(f["severity"]),
                                 f["file"], f["rule"], f["description"]))
    return findings
