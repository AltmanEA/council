"""Shared constants of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  The document-domain constants and reference regexes live in the
document audit engine (``boundary:document-audit-engine``, council-docs).
"""

#: Known pin aliases — forbidden prefixes for engine/arbiter fields.
#: These are convenience shortcuts that must never appear in a brief header
#: value; every real pin uses a semver tag or draft@sha form (_canonical_re).
_KNOWN_PIN_ALIASES = {
    "v2-latest",  # v2 engine pin shortcut (sess-v2-engine-pin)
    "v1-latest",  # v1 engine pin shortcut
    "latest",     # generic latest pointer
    "master",     # default branch name
}

#: --rule group tokens -> concrete finding-rule names they enable
#: (Council-workspace/protocol groups of the protocol audit engine).
_RULES_BY_GROUP = {
    "backlog-schema": {"backlog-id-format", "backlog-id-duplicate",
                       "backlog-missing-field", "backlog-hash-format",
                       "backlog-status-enum", "backlog-severity-enum",
                       "backlog-subjects", "backlog-field-length",
                       # check-9 active (consensus sess-v3-debt-t7) + check-10
                       # registered-but-inert stub (see check_backlog_schema).
                       "backlog-superseded-by", "backlog-annotation-date-format"},
    "engine-links": {"engine-link-forbidden-form"},
    "tools-inventory": {"tools-inventory-drift"},
    "ca3-skipguard": {"ca3-skipguard"},
    "wal-vs-guard": {"wal-vs-guard"},
    # Registered stub — see check_guarantee_marker (empty predicate). Consensus
    # sess-v3-sel-1-closure / BLG-sess-sel-1; activation gated by BLG-sess-sel-2.
    "guarantee-marker": {"guarantee-marker"},
    "brief-header": {"brief-header"},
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
