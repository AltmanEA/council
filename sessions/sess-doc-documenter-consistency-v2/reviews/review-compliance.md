# Compliance & Audit Analyst Review (v2)

## Summary Position
Contour substantially consistent with the v2 concept post-migration, but three concrete issues: dangling live-path refs inside historical content, a retired-tool contract path in tools/README.md, and a ru-legacy index masquerading as navigation aid without Q2 markers.

## Key Findings
- [medium] Archive docs carry stale `has_translation: docs/ru/archive/…` frontmatter (docs/spec/archive/documenter-service/spec-v0.md L8, configuration-guide.md L7) pointing to old docs/ru/ tree; inside archive so Q2 requires explicit history annotation — Status: archive alone insufficient. SUBJ-002
- [low] tools/README.md L23 record_vendor_patch.py contract reads `defaults/translation.lock` (moved to defaults/archive/) → prose divergence = defect per §1.7. SUBJ-004
- [medium] docs/archive/ru-legacy/index.md has no Q2 markers: 30-line mapping table with broken ../en/ links, no Status frontmatter, no history annotation; path is arguably a recognized archive prefix but marker (b) missing. SUBJ-002
- [medium] SKILL.md L61 "retired-legacy docs/en/archive/, docs/ru/archive/" — fails Q2: no date/consensus alongside. SUBJ-002 [Project-Wide]
- [low] Archive guard L17 "authoritative … under docs/en/" should be docs/spec/ (Status: archive correctly set, internal citation stale). SUBJ-006
- [low] impl-guide L105 still shows Translations:/translation card fields; note says "never render" — confirm not accidental copy-paste residue. SUBJ-001

## Recommendations
1. Dual-mark or prune docs/archive/ru-legacy/index.md.
2. Fix tools/README.md L23 lock path or state dynamic resolution.
3. Correct archive guard L17 to docs/spec/.
4. Annotate/remove SKILL.md L61 paths with date+consensus.

## Open Questions
- MATERIAL: ru-legacy index purpose — keep (mark) or prune entirely? SUBJ-002
- MATERIAL: is Translations:/translation card removal finalized everywhere; should tests/test_card_contract.py be audited to confirm it enforces "never render"? SUBJ-001
- CA-3 Q5 unanswered — workflow face-value caveat.

## Status
concerns — clear DANGLING LIVE RESIDUE per Q2, none blocking; fixes are mechanical prose corrections.
