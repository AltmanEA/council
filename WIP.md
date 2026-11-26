# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## v2 Implementation Tasks

- [ ] Implementation of Pre-Council Grill (Hybrid A+):
    - [ ] Define CA-3 Task Clarifier contract (prompt, trace, constraints) in `protocol-core`.
    - [ ] Design v2 Moderator orchestration flow for `CA-2` $\to$ `Role Signal` $\to$ `CA-3` $\to$ `Human`.
    - [ ] Define brief versioning mechanism for the manifest (`v1` $\to$ `v2`).
    - [ ] Update `fallback/index.md` to include the Hybrid Grill procedure.

- [ ] Implementation of Post-Council Operator Questionnaire (B-hybrid, consensus sess-post-council-questionnaire):
    - [ ] Add `post_consensus_questions: QuestionItem[]` to §ConsensusVerdict in `service-contract` (maxItems 5, `why` required ≤100).
    - [ ] Add `QuestionnaireRecord`, `post_council_supplement_ref`, `questionnaire_version` to §SessionManifest; `VAL.supplement_scope_breach` / `VAL.supplement_contradiction` codes.
    - [ ] Document Phase 5 questionnaire artifact (non-blocking, advisory-default) in `protocol-core`; confirm non-escalation rendering path + `council.amend_consensus` verb in `operator-ingress`.
    - [ ] Add "Remaining Questions for Operator" section to `draft/index.md` §Phase 5 and `draft/session-consolidation-prompt.md` (fixed template, cap 3 operational / 5 hard, role-tagged, one-line why).


## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
2026-11-25: Prose-contract: check_drift --validate-glossary flag missing (closed as obsolete by sess-document-state-check — `--validate-glossary` is implemented, contract matches CLI)
2026-11-25: Batch: operator-ingress reconciliation (sess-operator-ingress-reconciliation, EN 1.4.0, RU mirror sync deferred)
2026-11-25: Batch: cross-ref and audit hygiene (consensus sess-document-state-check)
2026-11-26: Batch: metadata normalization — `id:` policy resolved (required per §7.2), `project-reference` 0.5.1-draft → 0.5.1, RU offenders normalized
2026-11-26: Vendor patch provenance — `translate-sh-deviation` recorded via a87641c precedent (SHA256SUMS + lock annotation)
2026-11-26: AGENTS.md §1.7 stale `check_parity.py` listing removed (3.4.0→3.4.1, WIP batch 5)
