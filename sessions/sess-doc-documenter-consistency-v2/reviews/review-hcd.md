# Human-Centric Designer Review (v2)

## Summary Position
Structurally coherent but multiple residuals of retired machinery create cognitive load and misleading signals for a fresh operator.

## Key Findings
- [high] Approval Card template/bullet gap in impl-guide: code block L99–107 shows 8 fields incl. Archive:, bullets L113–115 describe only Classification/Audit/Translations/State — omit Archive:. §2.7 tier4 makes impl-guide authoritative on mechanics → operator following it alone gets incomplete card picture. SUBJ-001 [Project-Wide: Card identity split across 3 docs, no canonical location; concept spec never renders full template]
- [low] `translation` orphaned in Category enum (SKILL.md L51, impl-guide L100) — retiree note covers only Translations: line; operator may force-fit changes or hunt a nonexistent translation path. SUBJ-007
- [medium] AGENTS.md L53 §1.6 ghost reference: `documenter-service/` deleted 2026-11-19; working tree has `documenter/` (different name); fails Q2 both markers. SUBJ-002
- [medium] Archive guard dead paths (L17 "authoritative … under docs/en/", L22 docs/en|ru archive layout) inside archive folder but no history annotation. SUBJ-002
- [low] Glossary "Write-Gate" defined in Tooling & Services (not Historical block) — retired mechanism presented current. SUBJ-002 [Project-Wide: glossary terms ambiguous between current/historical]
- [low] RU guide L28 "анализатор ролей (CA-2)" vs glossary canonical "Анализатор задач" (Role Analyzer alias only) — §4.1 non-compliance. SUBJ-005
- [low] index.md L22 OP-1/OP-2/OP-3 acronym in live spec body vs §7.7 prohibition (exemption covers archive/sessions/changelogs; live historical note debatable). SUBJ-001

## Recommendations
1. One canonical Approval Card rendering (impl-guide canonical per tier4, fill bullets; or rendered example in index.md); cross-reference consistently.
2. Remove/annotate `translation` enum value in both templates.
3. Fix AGENTS.md L53 ghost `documenter-service/` → correct identifier; clarify documenter/ vs archive distinction.
4. Archive guard: docs/spec|guide paths + dated consensus annotation.

## Open Questions
- MATERIAL OQ1: canonical Approval Card source-of-truth location?
- MATERIAL OQ2: acceptable historical-annotation pattern for live docs (does §7.7 exemption cover in-body historical notes)?
- MATERIAL OQ3: glossary current-vs-historical boundary rule (suppress vs historical sub-header)?

## Status
concerns
