# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## v2 Implementation Tasks

- [x] Implementation of Pre-Council Grill (Hybrid A+) (consensus sess-pre-council-grill-impl):
    - [x] `protocol-core`: CA-3 contract detail (ca3-clarify.jsonl records, brief_snapshot_hash, ACCEPT/ABORT failure gate, framing).
    - [x] `service-contract`: Ca3ClarifyRecord; manifest `pre_phase_0`, `clari_pass_skipped`, `skip_reason`, brief archive layout.
    - [x] `execution-runtime`: pre-1 clarification gate, artifact assembly order, crash-resume rules.
    - [x] `draft/index.md` + `draft/session-task-brief-template.md`: fallback Hybrid Grill procedure + `enable_clarification_pass` field.
    - [x] `planned-architecture/layer-1.md` CA-3 propagation; glossary term `Role Signal` (0.28.0).
    - BLOCKER: none; deferred — `preceding_consensus_sha256` session-lineage binding (candidate dedicated session).

- [x] Implementation of Post-Council Clarifications (Clarification Round, consensus sess-post-council-questionnaire-v2; supersedes v1 B-hybrid):
    - [x] `protocol-core`: Clarification Round as Phase 5 extension (materiality, flow steps 1–6, contradiction rule, DISMISS).
    - [x] `service-contract`: `material_questions` (RoleReview); `post_consensus_questions` + `consensus_hash` (ConsensusVerdict); `supplement_rounds_used/max` (≤2), `learning_complete`, `questionnaire_version` (SessionManifest); codes `VAL.supplement_scope_widened`, `VAL.amendment_contradiction`, `notice.contradiction_unresolved`.
    - [x] `operator-ingress`: clarification delivery/resolution path (non-escalation).
    - [x] `draft/` templates: fallback layout (task-brief-amended.md, answers.md, learning-round-<role>.md), checklist format, status lines, delta one-pager, exhaustion note copy.
    - [x] Glossary term `Clarification Round` added (v0.27.0, operator-approved 2026-11-26), distinguished from Task Clarifier (CA-3).


- [x] Implementation of Out-of-Scope Findings Channel (consensus sess-out-of-scope-findings-channel):
    - [x] `service-contract` 0.9.0: Action Item `scope: enum(task,project)` (default task) + provenance fields (`origin_session`, `origin_role`, `origin_review_id`, `justification_hash`); `Consensus Document Structure` (two-zone + footer backlog-mention line). NO Finding schema change.
    - [x] `protocol-core` 0.12.0: Phase 5 promotion gate `[draft]` — prose marking convention, ≤3/session severity-first cap, APPROVE/DISMISS/DEFER batch verbs, dismissed-excess footer logging, one-line visibility mention.
    - [x] `draft/index.md` + consolidation prompt + task-brief template: fallback procedure (two-zone layout, verb block example, orchestrator write path steps 1–5, backlog governance note, `backlog_id:` header field for raised briefs).
    - [x] `tools/extract_project_findings.py` (new): parse → validate → dedup → patch per C-7/C-8; exit 0 clean patch, 1 candidates awaiting operator. Tests: `tests/test_extract_project_findings.py` (23).
    - [x] `tools/check_all.py`: advisory `backlog-schema` rule group (ID format/uniqueness, required fields, hash format, status/severity enums, subjects, field lengths). Tests: `tests/test_check_all_backlog_schema.py` (23).
    - [x] `backlog/project-backlog.md` seed file (git-tracked, manifest-excluded, sole-writer rule in header).
    - BLOCKER: none; deferred — deviation log: `BLG-<first-8-of-session-id>` taken literally (8 chars incl. `sess-` prefix), validator regex `[a-z0-9-]{8}`; origin-vs-dir check replaced by review-format check (candidate glossary/ADR clarification if operator wants strict sid match).

## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
2026-11-25: Prose-contract: check_drift --validate-glossary flag missing (closed as obsolete by sess-document-state-check — `--validate-glossary` is implemented, contract matches CLI)
2026-11-25: Batch: operator-ingress reconciliation (sess-operator-ingress-reconciliation, EN 1.4.0, RU mirror sync deferred)
2026-11-25: Batch: cross-ref and audit hygiene (consensus sess-document-state-check)
2026-11-26: Batch: metadata normalization — `id:` policy resolved (required per §7.2), `project-reference` 0.5.1-draft → 0.5.1, RU offenders normalized
2026-11-26: Vendor patch provenance — `translate-sh-deviation` recorded via a87641c precedent (SHA256SUMS + lock annotation)
2026-11-26: AGENTS.md §1.7 stale `check_parity.py` listing removed (3.4.0→3.4.1, WIP batch 5)
