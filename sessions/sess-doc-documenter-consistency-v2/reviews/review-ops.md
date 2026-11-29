# Operations Engineer Review (v2)

## Summary Position
Three of four operational-tool listings materially incomplete vs filesystem (≥7 of 14 omitted); two Contract-column anchors resolve to retired/non-current paths lacking Q2 dual markers; two live docs cite moved paths.

## Key Findings
- [high] Inventory omissions: filesystem has 14 operational tools; AGENTS.md §1.7 + index.md list 7; impl-guide table lists 5 (no hooks row; missing install-hooks.sh, check_engine_sync.py, check_forward_port.py, collect_telemetry.sh, extract_project_findings.py, record_vendor_patch.py). Q4 violation. SUBJ-003
- [medium] docmeta.py Contract anchor = docs/spec/archive/translation-project/index.md — archived path, no history/date/consensus annotation → fails Q2. SUBJ-004
- [medium] record_vendor_patch.py Contract anchor describes the rule it works around, not the tool's own behavior (§1.7 prose-contract sync). SUBJ-004
- [medium] tools/state/classify_log.jsonl documented as runtime artifact (classify_bump.py L76, README L18) but tools/state/ absent — lazy-created, but never listed as operational artifact (Q4). SUBJ-003
- [medium] Archive guard L17/L22 stale canonical-path citations, no retirement annotation (Q2). SUBJ-002
- [low] check_all.py docstring L7 cites docs/en/documenter-service/mvp-interfaces.md (moved). SUBJ-004
- [info] install-hooks.sh absent from §1.7/index/impl-guide listings. SUBJ-003 [Project-Wide: infra vs core loop]

## Recommendations
1. Populate all four listings from tools/README.md master (Q4; semantic).
2. Fix docmeta.py Contract (live anchor or dual-marked historical).
3. Create tools/state/ or drop the state-log claim; consider listing state artifacts.

## Open Questions
- MATERIAL: is impl-guide component table a full-inventory listing under Q4, or a decomposition subset (Part→Form→Owner)? Changes Q4 applicability. SUBJ-003
- Preserve SKILL.md L62 card_contract test reference verbatim or replace? SUBJ-004
- Does record_vendor_patch.py need its own Contract anchor? SUBJ-004

## Status
concerns
