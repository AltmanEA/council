# Architect Review (v2)

## Summary Position
concerns — six defects across four subjects: archive guard uses deprecated EN/RU paths, tools missing from AGENTS.md §1.7 inventory, impl-guide References cites an ephemeral session file, SKILL.md keeps migration-residue paths; approve-grammar conflict carried unresolved (Q5: noted, not resolved).

## Key Findings
- [high] Archive guard stale layout — `docs/spec/archive/index.md` L22–23 prescribe `docs/en/archive/<id>/`, `docs/ru/archive/<id>/` as canonical; retired 2026-11-27. Reads prescriptive, not retrospective → fails Q2. SUBJ-002
- [high] `gen_engine.sh`, `check_engine_sync.py` operational in tools/README.md, absent from AGENTS.md §1.7 and index.md §Surviving tooling — possibly intentional scoping (dev-mode tooling, §1.8) but no published boundary rule. SUBJ-003 [Project-Wide: boundary of "surviving Documenter tooling" vs "general dev-tooling" undefined]
- [high] `record_vendor_patch.py`, `extract_project_findings.py`, `install-hooks.sh`, `collect_telemetry.sh` operational in README, absent from §1.7 → Q4 violation. SUBJ-003
- [medium] impl-guide.md L202 references ephemeral `sessions/sess-documenter-impl-design/consensus-doc.md` from a normative doc (fragile per documentation-rules §2.4). SUBJ-004
- [medium] SKILL.md L61 `docs/en/archive/`, `docs/ru/archive/` — neither in archive tree nor dated+consensus-annotated → dangling live residue per Q2. SUBJ-002
- [medium] Approve grammar: five docs agree on surface grammar but edge cases contested (Q5 baseline) — treated as settled law across all files. SUBJ-001

## Recommendations
1. Rewrite archive guard L22–23 to current convention + history annotation.
2. Publish scope-boundary rule for §1.7/index.md lists OR add all tools; operator decision first (semantic).
3. Replace fragile session-file reference in impl-guide L202.
4. Remove/annotate SKILL.md L61 residue (Q2 form).
5. Carry approve-grammar edge-case question to Phase 5 questionnaire.

## Open Questions
- MATERIAL: authoritative boundary "Documenter-core tools" vs "project operational tools"?
- MATERIAL: is `hooks/pre-commit` really warn-only? README L114–124 BLOCK-mode logic suggests it can block.
- non-material: glossary "Write-Gate" under Historical terms — OK as is.

## Status
concerns
