# Reliability & Security Specialist Review (v2)

## Summary Position
Three silent-failure vectors from the 2026-11-27 migration present retired machinery as live.

## Key Findings
- [high] `record_vendor_patch.py` "operational" in tools/README.md L23 (anchor AGENTS.md §1.7); `defaults/translation.lock` moved to defaults/archive/ → every invocation exits 2. SUBJ-002
- [medium] AGENTS.md §1.7 undercount: 6 listed vs 13+ live (gen_engine.sh, check_engine_sync.py, check_forward_port.py, extract_project_findings.py, record_vendor_patch.py, install-hooks.sh, collect_telemetry.sh absent); onboarding entry-point. SUBJ-003 [Project-Wide: agent onboarding relies on §1.7]
- [medium] check_all.py L131 `_ARCHIVE_PREFIXES` has `docs/en/archive/`,`docs/ru/archive/`; L135 `_DOC_ROOTS` has `docs/en/` — inert now, latent misclassification vector. SUBJ-002 [Project-Wide: dormant dead paths in critical predicates]
- [medium] `check_vendor_integrity()` fully implemented (L1289–1393) + RULE_DISPATCH L1712 while lock absent; docstring/README present vendor system as active. SUBJ-002
- [low] Archive guard stale layout (docs/en|ru) → wrong-path search by agents. SUBJ-006

## Recommendations
1. Archive record_vendor_patch.py; remove-or-mark-inert vendor-integrity; update prose contracts (SUBJ-002/004).
2. §1.7: all tools or pointer-to-README with curated-summary statement (SUBJ-003).
3. Purge docs/en|ru from _ARCHIVE_PREFIXES/_DOC_ROOTS + docstring (SUBJ-002).
4. Fix archive guard layout (SUBJ-006).
5. Add hooks/pre-commit to §1.7 (SUBJ-003).

## Open Questions
- MATERIAL: is vendor-integrity intended operational post-2026-11-27? `vendor/techdoc-translator/` still exists in git/worktree; patch `translate-sh-deviation.patch` recorded 2026-11-26 (AFTER retirement, via sess-document-state-check). How reconcile implementation vs missing lock? SUBJ-002/004
- MATERIAL: does archive guard L22 fail Q2 (needs date+consensus annotation) → defect? SUBJ-006
- MATERIAL: `_ARCHIVE_PREFIXES` legacy acceptance intentional conservatism or doc↔impl drift to audit? SUBJ-002

## Status
concerns
