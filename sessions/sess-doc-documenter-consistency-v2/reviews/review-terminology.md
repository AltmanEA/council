# Terminology & Documentation Governance Lead Review (v2)

## Summary Position
Consistency strong (spec_refs fresh, Spec+Guide cleanly enforced, Operator Ingress terminology correct) — but structural legacy references stale and two Approval Card ↔ impl-guide/skill inconsistencies will break automation if acted upon.

## Key Findings
- [medium] Archive guard L17/L22 use old docs/en/ , docs/ru/ prefixes as authoritative — non-existent paths cited as "authoritative specification" locations; violates references-never-restates. SUBJ-002
- [medium] SKILL.md L51 Category: still lists `translation` while impl-guide L113–115 + index.md say translation category retired — card rendered from template carries category audit does not expect. SUBJ-007
- [medium] tools/README.md marks tests/ "removed/empty after ADR-014" while tests/test_card_contract.py + tests/card_contract.py exist on disk → Q4 ambiguity (should tests be listed?). SUBJ-003
- [low] archive guard L19 cites "OP-1" — §7.7 prohibits acronym form even in specs; historical nature limits impact but §7.7 applies regardless of status. SUBJ-001 [Project-Wide: §7.7 should apply to all documents regardless of status]
- [medium] SKILL.md card has Archive: line absent from impl-guide fixed template (SKILL 8 lines vs impl-guide 6+State); tier4 says impl-guide outranks skill on mechanics → skill may render fields beyond concept-spec reference. SUBJ-007
- [low] operator-workflow L95–96 approve example mixes RU/EN; glossary lacks canonical term for "approve:" syntax — guidance drift. SUBJ-001
- [low] docs/archive/ru-legacy/index.md: archive-path satisfies Q2 marker (a) but lacks marker (b) explicit history annotation (README next door has full provenance; index has none) → ambiguous live-vs-historical. SUBJ-006

## Recommendations
1. Update archive guard L17/L22 to docs/spec//docs/guide/ + history annotation.
2. Consolidate Approval Card to one authoritative form (tier4 implies impl-guide; add Archive: there or remove from skill).
3. Add explicit history annotation (or Status: archive) to ru-legacy/index.md.
4. Fix tests/ inventory status in tools/README.md.

## Open Questions
- MATERIAL Q6: should Archive: line be in the canonical Approval Card template (concept-spec single-source vs skill's operational addition)? Operator decision; Maximum Simplicity vs archive-blind-spot defense.

## Status
concerns
