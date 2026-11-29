# Consensus Document — sess-gate-2

## Session header
- worktree-path: /home/pn/projects/council-dev
- mode: dev-dogfood
- engine: draft@9662fb7
- pin: draft-freeze-1
- arbiter: v0.6.1@3d29792
- classification: Complex
- roster: Architect, Reliability & Security Specialist, Human-Centric Designer (locked Core) + Operations Engineer (Extended, analyzer-recommended, operator-approved)
- analyzer: enabled (review-analyzer.json / .md; operator ACCEPTED 2026-11-29)
- ca3: ran (service-agents/ca3-clarify.jsonl; 8 signals, 5 questions, 5 answers merged, 0 dismissed; brief v2)
- Status: completed

## Summary Position
All four activated roles returned **stance: support**; statuses agree×3 (R&S agree-with-revisions), concerns×1 (Operations). The role-selection mechanism (Pre-Phase 0 analyzer contract + C1–C3 rubric + brief template) is structurally sound and executable in fallback mode by an experienced operator, with no gate-blocking defect. Findings concentrate on audit-trail observability at the classification→analyzer boundary, terminology drift, and meta-task exemption underspecification — all advisory, routed to the post-window fix plan per Operator Answer Q5=A.

## Consolidation Progress
- Step 0 Inventory: ✓ expected 4 from brief, received 4
- Step 1 Normalize: ✓ 24 rows from 4 roles
- Step 2 Dedup: ✓ 15 merged rows, 0 conflicting pairs, 4 convergence clusters
- Step 3 Consensus: ✓ conditionally resolved
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: ✓ (main body under 300 lines; matrix → Appendix A)

--- CONSOLIDATION CHECKPOINT --- Step 1 Normalize — 24 rows from 4 roles
--- CONSOLIDATION CHECKPOINT --- Step 2 Dedup — 15 merged rows, 0 conflicts flagged, 4 HEURISTIC convergence clusters
--- CONSOLIDATION CHECKPOINT --- Step 3 Consensus — conditional
--- CONSOLIDATION CHECKPOINT --- Step 4a Analysis — 15 rows placed
--- CONSOLIDATION CHECKPOINT --- Step 4b Determination — sections filled
--- CONSOLIDATION CHECKPOINT --- Step 4c Draft — main body under 300 lines

## Decision
**Conditionally resolved.** The v2 role-selection mechanism (analyzer contract, complexity rubric, brief template coupling) passes gate window G session #2: chain classification → analyzer activation → roster is free of circular blockers and executable by hand in fallback mode; no critical finding survives calibration; no session-integrity rule breached (pin immutable, no draft/docs/tools/backlog edits). All concerns route as high/medium/low action items to the post-series fix plan (Operator Q5=A channel).

## Rationale
- **Convergent (R&S + Architect, calibrated):** the classification→analyzer boundary has no cross-check: a misclassified Complex→Simple silently skips Extended expertise, and the protocol-core Pre-Phase 0 invariant guards roster composition but not scoping correctness. With Operator Q2=A (mechanical verification deferred to code-Moderator) severity calibrated critical→high; the surviving defect is the missing contract-level assertion `self_assessed_complexity` vs brief classification (a documentation gap independent of tooling). [SUBJ-002, SUBJ-003, SUBJ-004]
- **Convergent (Ops + R&S):** analyzer lifecycle states are indistinguishable post-hoc (`ran-empty` vs `skipped` vs `failed`); failure→Core-only fallback leaves no artifact, undermining Commit audit. Agreed remedy: `analyzer_state` enum as top-level field inside `review-analyzer.json` (Q2=A compatible, ~20 bytes manual fill). [SUBJ-001]
- **Convergent (HCD + Ops + R&S):** terminology drift — "Medium" (brief template) vs "Moderate" (rubric) vs lowercase `moderate` (JSON schema). Agreed two-register norm: lowercase = machine enum, title-case = human label; `Medium`→`Moderate` everywhere in human text. [SUBJ-002, SUBJ-003, SUBJ-004]
- **Convergent (HCD + R&S + Architect, promoted medium→high):** Meta-task Exemption is undecidable as written — "concrete protocol-level changes" undefined; every gate session is de-facto meta. R&S count-filter rejected (category error, conflicts with `sess-fix-complexity-criteria` no-counting mandate); adopted HCD inline-definition-by-examples + Architect tie-breaker "complexity assessment governs over meta-task exemption". [SUBJ-002, SUBJ-003]
- **Architect (high, resolved in targeted round):** dual authority for core-lock (analyzer `core_locked: true` invariant vs manifest `excluded_core_roles`+`operator_approval`). Targeted resolution: no spec contradiction — draft must state precedence order; fix is draft-only, sole-owner `draft/index.md` §Pre-Phase 0. [SUBJ-001, SUBJ-004]
- Positive: chain threshold→index→template has no circular blocker; Default Decision Rule sole-owner (threshold.md) with guarded pointer in template held under scrutiny; L33 omission-semantics fix confirmed coherent; meta-task boundary case (this session) resolved per the "concrete protocol-level changes" clause.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 draft/index.md §Pre-Phase 0 (analyzer contract, schema, Base/Extended tables) | Conditionally Agreed | analyzer_state enum + core-lock reconciliation clause + Ops tier conformance → fix plan |
| SUBJ-002 draft/session-complexity-threshold.md (C1–C3, examples, meta exemption, DDR) | Conditionally Agreed | Meta-task inline definition + tie-breaker + 2+Moderate worked example; rubric itself decidable without counting (confirmed) |
| SUBJ-003 draft/session-task-brief-template.md (Provenance, tri-state, ca3 fields) | Conditionally Agreed | Medium→Moderate; omission-as-standard guidance; assessment-block unification; ca3_skip_reason exhaustiveness |
| SUBJ-004 docs/spec/protocol-core §Role Activation | Conditionally Agreed | Spec remains canon (Q1=A); draft conforms; no spec amendment required for any finding |

## Conflicts & Disagreements
— None — (no opposing stances on any shared subject). Doctrinal tensions were resolved in-round, not left as conflicts: R&S REC-1 gating language WITHDRAWN per never-gating/OP-1 (precedent sess-rehearsal-1) and replaced by advisory `classify_variance`; R&S count-filter for meta-detection rejected 3-role consensus in favour of HCD qualitative inline definition.

## Reservations
- **Reliability & Security:** agree-with-revisions — verdict stands only with R&S-recalibrated severities and withdrawn gating formulation taken into aggregation (recorded above); classification-drift data sink absent across gate windows (F6, medium).
- **Operations Engineer:** concerns — `analyzer_state` trace gap (high) must enter the fix plan at high priority; subcommand-TBD recategorized to code-Moderator backlog (no pre-Moderator action, per Q2=A).
- **Architect:** circular cross-reference template↔threshold remains a structural gap for casual-operator usability (medium).
- **Human-Centric:** override-reason enforcement for `analyzer_enabled: false` left prose-contract-only in fallback (friction vs discipline trade-off, open question).

## Open Questions
- Should advisory predicate sets (classify_variance) be hardcoded in fallback prose or remain operator-discretionary until code-Moderator heuristics? (R&S)
- Minimum viable data sink for classification-drift calibration in a human-operator world (one-line append log vs none)? (R&S)
- Is override-reason annotation for `analyzer_enabled: false` enforced (schema) or prose-only in fallback? (HCD)

## Material Questions (per role)
— None — Architect OQ1/OQ2 and HCD Material Q1 (core-lock authority locus) were the only material items; both answered by the targeted resolution round (draft-only, sole-owner draft/index.md). No residual question would flip any role's position; no Post-Council questionnaire required.

## Action Items
| # | Action | Role hint | Priority | Scope |
|---|--------|-----------|----------|-------|
| A1 | Add `analyzer_state` top-level enum (`ran-empty\|skipped-simple\|skipped-meta\|skipped-operator\|failed-validation`) to `review-analyzer.json` contract in draft/index.md §Pre-Phase 0 + template §Analyzer Artifacts; failure becomes a first-class recorded state | Operations + Reliability | high | task |
| A2 | Terminology two-register norm: `Medium`→`Moderate` in all human text; lowercase enums for machine values; state norm in prose contracts of index/threshold/template | Human-Centric + Operations | high | task |
| A3 | Meta-task Exemption: inline definition by examples ("concrete protocol-level changes" vs "procedural critique") in threshold.md + brief template, + one-line tie-breaker "complexity assessment governs over meta-task exemption"; no count filters | Human-Centric + Architect + Reliability | high | task |
| A4 | Contract-level assertion text: Pre-Phase 0 compares `self_assessed_complexity` vs brief classification; divergence emits non-blocking `classify_variance` advisory (verify-and-signal, never-gating); fix-item text seeded for post-Moderator automation | Reliability | high | task |
| A5 | Core-lock reconciliation clause in draft/index.md §Pre-Phase 0 (sole-owner, per targeted resolution): manifest `excluded_core_roles`+`operator_approval` takes precedence over analyzer invariant, recorded as `core_lock_override`, never blocks | Architect + Human-Centric | high | task |
| A6 | Conform draft/index.md Base Roles table to protocol-core tiers: Operations Engineer listed as Extended, not Core (spec canon, Q1=A) | Operations + Architect | medium | task |
| A7 | Brief template: document omission as standard practice for `analyzer_enabled` ("leave blank to follow classification; set only to override"), one-line inline reason when overriding to `false` on Moderate/Complex | Human-Centric + Architect + Operations | medium | task |
| A8 | Unify Manual Assessment Template (threshold.md) and Task Complexity Assessment (template) into one canonical block in the brief template with cross-reference from rubric (kill double entry + circular cite) | Human-Centric + Architect | medium | task |
| A9 | Extend `ca3_skip_reason` with operator-classifier-override values (`classifier_override` moderate/complex) to make enum jointly exhaustive with threshold skip paths | Reliability | medium | task |
| A10 | Add worked example demonstrating "2+ Moderate stays Moderate" anti-pattern to threshold.md | Human-Centric | low | task |
| A11 | Recategorize `check_all.py` analyzer-schema "subcommand TBD" to code-Moderator backlog; register classification-drift data sink as BLG candidate (no pre-Moderator obligation) | Operations + Reliability | low | task |

## Task Findings
1. [high] Misclassified Complex→Simple silently suppresses Extended expertise; no presence-based check covers classification correctness; orchestrator gate checks presence only (Reliability, calibrated from critical per Q2=A; Architect concurred). SUBJ-002, SUBJ-003, SUBJ-004
2. [high] No classification↔roster consistency invariant: protocol-core Pre-Phase 0 pre-check validates composition, assumes analyzer ran (Reliability). SUBJ-003, SUBJ-004
3. [high] Analyzer failure/skip/empty states indistinguishable post-hoc; failure path writes nothing, breaking Commit-audit error control (Operations; R&S converged — REC-1/A1). SUBJ-001
4. [high] Terminology drift "Medium"/"Moderate"/lowercase `moderate` across template↔rubric↔schema; future automation guaranteed-bug (Human-Centric + Operations convergent; two-register norm agreed). SUBJ-002, SUBJ-003, SUBJ-004
5. [high] Meta-task Exemption undecidable: "concrete protocol-level changes" undefined; auto-applies to all gate sessions; count-filter remedy rejected per no-counting mandate (Human-Centric high; Reliability F5 + Architect tie-break cluster). SUBJ-002, SUBJ-003
6. [high] Dual authority core-lock: analyzer `core_locked` invariant vs manifest `excluded_core_roles`+`operator_approval`; resolution order/log undefined (Architect; resolved targeted round → A5, draft-only). SUBJ-001, SUBJ-004
7. [medium] Operations Engineer dual tier representation: Core row in draft Base Roles vs Extended in protocol-core (Operations; fix direction: conform draft, A6). SUBJ-001, SUBJ-004
8. [medium] Tri-state `analyzer_enabled` operationally binary for Moderate/Complex; third state carries no distinct intent-signal (Human-Centric + Architect + Ops convergence → A7). SUBJ-003
9. [medium] Manual Assessment Template duplicates Task Complexity Assessment block; double entry + template↔threshold circular pointer pair (Human-Centric + Architect → A8). SUBJ-002, SUBJ-003
10. [medium] `ca3_skip_reason` enum not jointly exhaustive with threshold skip paths (operator override of Moderate/Complex unmapped); scope clarified: enum completeness, not gate-#1 tri-state semantics (Reliability → A9). SUBJ-003
11. [medium] Classification drift across gate windows unobservable: Calibration clause has no data sink/collector (Reliability → A11 BLG candidate). SUBJ-002
12. [medium] `subcommand TBD` schema-validation dependency sits in operator's hands; no consumer exists — recategorize to code-Moderator backlog per Q2=A (Operations → A11). SUBJ-003
13. [medium] Analyzer schema cannot express rejection of an unrecognized role name; rejection is implicit absence (Architect; observation for Moderator-era). SUBJ-001
14. [medium→informational] ca3_skipped tri-state cross-document tension noted and held out of scope per Q4=B; boundary note for gate-#1 series (Operations). SUBJ-003
15. [low] Worked examples omit the "2+ Moderate stays Moderate" anchor (Human-Centric → A10); rubric qualitative-by-design confirmed correct per L32 mandate (Operations low, HCD low). SUBJ-002

## Project-Wide Findings
— None — (4 prose marks received in round 1: terminology drift, case normalization, dual-authority debt, classification drift. Per Operator Answer Q5=A the session channel is Task Findings/consensus-doc; marks consolidated into Task Findings #4/#5/#6/#11 rather than promoted. Gate log: 4 marks received, 0 retained.)

## Post-Council Clarifications
— None — (no material questions outstanding; all resolved in-session by Operator Answers and targeted resolution. Consensus Document effective version: v1. Status label: `Resolved` (clarifications not required).)

## Escalation References
— None — (no `blocked-in-scope` / `blocked-escalation` at any round; R&S conditional stance self-resolved via in-round revision).

## Footer
— No cross-session findings. (promotion gate log: 4 marks received, 0 retained per Operator Q5=A.)
Consensus classification: **Conditionally resolved.** Session integrity: engine pin draft@9662fb7 / draft-freeze-1 immutable throughout Phase 1 → consensus-doc; no edits to draft/, docs/, tools/, backlog/; pre-flight OK; engine-sync OK (9662fb7d).

## Downgraded Critical Findings
— None via auto-downgrade rule (no invalid-justification downgrades). Reasoned recalibration recorded: Reliability F1 critical→high per Operator Q2=A accepted-risk profile (self-downgrade with justification, not the invalid-justification rule). Non-canonical severity label "major" (R&S round 2) normalized to `high` per severity enum.

---

## Appendix A: Normalization Matrix (24 rows × 5 cols, final-round)
| Subject ID | Severity | Stance | Key Finding (≤2 lines) | From Role |
|---|---|---|---|---|
| SUBJ-002,003,004 | critical→high | support | Misclassification silent-skips Extended expertise; presence-only gate | Reliability |
| SUBJ-003,004 | high | support | No classification↔roster scoping invariant in Pre-Phase 0 pre-check | Reliability |
| SUBJ-001 | high | support | analyzer failure path writes no artifact; state lost post-hoc | Reliability |
| SUBJ-001 | high | support | ran-empty vs skipped vs failed indistinguishable; analyzer_state enum | Operations |
| SUBJ-002,003,004 | high | support | Medium/Moderate/lowercase terminology drift; two-register norm | Human-Centric + Operations |
| SUBJ-002,003 | high | support | Meta-task exemption undecidable; inline definition + tie-breaker | Human-Centric (+Reliability, +Architect cluster) |
| SUBJ-001,004 | high | support | Dual authority core-lock invariant vs manifest override | Architect |
| SUBJ-001,004 | medium | support | Ops Engineer Core-table vs Extended-tier dual representation | Operations |
| SUBJ-003 | medium | support | Tri-state analyzer_enabled binary for Moderate/Complex | Human-Centric (+Arch, +Ops) |
| SUBJ-002,003 | medium | support | Assessment block duplication + circular cross-reference | Human-Centric + Architect |
| SUBJ-003 | medium | support | ca3_skip_reason not exhaustive vs threshold skip paths (scope-clarified) | Reliability |
| SUBJ-002 | medium | support | Cross-gate classification drift unobservable; no calibration sink | Reliability |
| SUBJ-003 | medium | support | subcommand TBD dangling; recategorize to Moderator backlog | Operations |
| SUBJ-001 | medium | support | Schema lacks explicit role-rejection field | Architect |
| SUBJ-003 | info | support | ca3_skipped tri-state tension — boundary note, out of scope (Q4=B) | Operations |
| SUBJ-002 | low | support | Worked examples miss 2+Moderate anti-pattern | Human-Centric |
| SUBJ-002 | low | support | Qualitative rubric lacks quantitative anchor; accepted-by-design | Operations |
| SUBJ-001 | low | support | Fallback JSON validation gap; conceptual only (Q2=A) | Architect |
| SUBJ-003 | low | support | Tri-state omission presentational artifact | Architect |
| SUBJ-002,003 | info | support | Default Decision Rule sole-owner structure confirmed sound | Architect (positive) |
| SUBJ-002 | info | support | Rubric decidable without counting per L32 mandate (positive) | Operations (positive) |
| SUBJ-001 | info | support | Two-artifact output cheap enough by hand (Q1 of Ops brief) | Operations (positive) |
| SUBJ-002,003,004 | info | support | Chain threshold→index→template free of circular blockers | All (positive) |
| SUBJ-002 | info | support | Meta-task boundary of this session resolved per unless-clause (positive) | Orchestrator record |

## Appendix B: Convergence Clusters (HEURISTIC — promotion candidates, operator decides)
- **Cluster 1 — classification-boundary observability** (Reliability #1/#2, Architect calibration): dominant structural theme; drives A1/A4. Not auto-promoted beyond agreed high.
- **Cluster 2 — analyzer lifecycle traceability** (Operations #3, Reliability #3): `analyzer_state` enum consensus; drives A1.
- **Cluster 3 — vocabulary/case normalization** (Human-Centric #4, Operations #4, Reliability implicit): drives A2.
- **Cluster 4 — meta-task decidability** (Human-Centric #5, Reliability F5, Architect tie-break NEW): 3-role, upgraded to high in-round; drives A3. Count-filter remedy formally rejected (mandate collision) — recorded to prevent re-litigation in the fix session (HCD OQ3).
