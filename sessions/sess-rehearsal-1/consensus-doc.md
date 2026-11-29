# Consensus Document — sess-rehearsal-1

## Provenance

- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-dogfood / rehearsal
- **engine:** `draft@9662fb7`
- **pin:** `draft-rehearsal-2` (= `9662fb7d`)
- **arbiter:** `v0.6.1@3d29792`
- **purpose:** rehearsal — not a switch-over gate
- **backlog_id:** — (not backlog-raised)
- **status:** completed
- **date:** 2026-11-29

> NOTE: this document supersedes the prior rehearsal-1 consensus (pin `draft@15c5a1e`, tag
> `draft-rehearsal-1`, 2026-11-24), retained in git history; this session ran the rehearsal
> again on the repinned engine per `rehearsal-plan.md` pin table (rule 38 repin).

## Consolidation Progress

- Step 0 Inventory: ✓ expected 3 from brief, received 3 (Architect, R&S, HCD) — proceeding with all 3 delivered roles; roster Core-only per meta-task exemption
- Step 1 Normalize: ✓ 12 rows from 3 roles (full matrix in Appendix A)
- Step 2 Dedup: ✓ 8 merged rows, 0 conflicts remaining (1 REC-level contradiction resolved in Round 1), 1 HEURISTIC promotion candidate
- Step 3 Consensus: ✓ conditionally resolved
- Step 4a Analysis: ✓ 8 rows placed
- Step 4b Determination: ✓ 10 sections filled
- Step 4c Draft: ✓ main body under 300 lines

## Decision

Rehearsal window procedure validated end-to-end on the repinned engine `draft-rehearsal-2 @ 9662fb7`: engine materialization, CA-3 chain, Core-only roster, single discussion round, and consolidation checkpoints all executed without protocol breakage; findings about the procedure itself are recorded for the post-series fix plan.

## Rationale

- Convergent (3 roles, SUBJ-002): brief-header contract is weak — it delegates field semantics to external docs instead of encoding them inline (missing `pin:` carrier + placeholder-range vs hardcoded-limits divergence + `omit`-vs-bracket notation). One root cause, three symptoms.
- Convergent (Architect + R&S, failure chain): absent `pin:` carrier → no mechanical pin-vs-brief coherence assertion → wrong/misconfigured pin propagates silently in rehearsal windows (gate windows are covered by the rule-8 blocking pre-flight; rehearsal windows are not).
- Isolated (R&S, high): `purpose: rehearsal` marker is cultural-only — no tooling distinguishes ADVISORY from PASS verdicts; accidental gate verdict is an unguarded human error.
- Confirmed positives: draft→`.engine/` extraction is exact with sibling references preserved (Architect); CA-3 trace and skip-guard chain exercised cleanly end-to-end (orchestrator-observed); consolidation checkpoint mechanism is an effective working-memory aid (HCD).
- Contradiction resolved in Round 1: R&S REC-1 (gate `check_engine_sync.py`) withdrawn after never-gating doctrine / `sess-fix-gate-preflight-links` context; replaced by non-gating coherence assertion.

## Subjects with Outcomes

| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 `draft/index.md` | Conditionally Agreed | Engine extraction faithful; residual docs/spec dependency recorded (F4) |
| SUBJ-002 brief template | Conditionally Agreed | Primary finding cluster — header contract weak (F1/F2/F5/F6) |
| SUBJ-003 consolidation prompt | Agreed | Executable on fresh engine; minor gaps F7/F8/F9 |
| SUBJ-004 rehearsal-plan | Conditionally Agreed | Rehearsal windows lack blocking pre-flight (F3 chain) |
| SUBJ-005 arbiter-gate-rules | Conditionally Agreed | ADVISORY/PASS distinction prose-only (F3) |

## Conflicts & Disagreements

— None — (Round-1 REC-level contradiction: R&S REC-1 gating proposal vs Architect's never-gating objection; resolved by R&S voluntary withdrawal + revised non-gating REC. Not a standing disagreement.)

## Reservations

- **R&S:** rehearsal windows deliberately skip the blocking pre-flight (rule 8 is gate-scoped); residual silent-drift risk accepted as rehearsal-by-design, but coherence assertion still recommended (F3).
- **HCD:** "≤5-minute loadability" remains unmeasured; judgment was exemplar-based (CA-3 OQ dismissed by operator); severity rests on assumption until timed evidence exists.
- **Architect:** Round-1 status `agree` moved to `concerns` after convergence work — header-contract cluster stays High pending fix.

## Open Questions

1. (Architect) Does `check_gate_preflight.py` validate cross-worktree sibling references (`../council/…`), or same-tree only?
2. (Architect) On pin reuse across multiple rehearsal sessions, what artifact keeps sessions distinguishable to the arbiter?
3. (HCD) Is the exemplar consensus-doc (sess-doc-retrieval-efficiency, 160 lines) a ceiling or a floor for first-attempt output?
4. (R&S) Is an operator's decision to proceed despite advisory-check output documented anywhere, or implicit trust?
5. (R&S) Can consolidation Step 0 Inventory detect "expected extended roles absent" (vs the currently awareness-only line)?

## Material Questions (per role)

- Architect: none material (both OQs informational).
- R&S: none material (OQ4 would deepen F3 but not flip stance).
- HCD: [1] (exemplar ceiling-vs-floor) material for the loadability severity basis.
- Post-Council set (deduped, capped 3): Q1/Q2 below from HCD/R&S OQs above.

## Action Items

1. Fix brief-header contract: self-describing Provenance block (field|value table, inline allowed-values, per-field defaults incl. `pin: omitted=not-a-gate`), add `pin:` to all dogfood briefs, resolve range-placeholder vs hardcoded-limits divergence and `omit` notation — target `draft/session-task-brief-template.md` (owner: Architect+HCD joint draft, carried in HCD Round-1 recommendation).
2. Add non-gating pin-vs-brief coherence assertion (brief `engine:`/`pin:` ↔ materialized engine tag source hash), medium advisory ceiling, never-gating per `sess-fix-gate-preflight-links` contract — target `tools/` + docs of per-mode check invocation (owner: R&S).
3. Record in fix plan: mechanical ADVISORY-vs-PASS verdict guard for rehearsal purpose marker; Step 4c/Step 5 line-count circularity; stance→consolidation one-line mapping note in Step 1.
4. (Deferred to post-series analysis, collection mode per WIP) — no in-session edits to `draft/`/`tools/` (session constraint); items 1–3 are fix-plan entries, not this-session commits.

## Task Findings

- [high] F1: No `pin:` provenance carrier in brief headers → nothing mechanical asserts pin immutability across Phase 1→consensus; structural precondition of silent pin drift. (Architect; R&S converged) `<SUBJ-002> <SUBJ-004> <SUBJ-005>`
- [high] F2: `purpose: rehearsal` marker culturally enforced only; no tooling guards ADVISORY-vs-PASS verdict. (R&S, reaffirmed R2) `<SUBJ-004> <SUBJ-005>`
- [medium] F3: Rehearsal windows omit blocking pre-flight (rule 8 is gate-scoped); pin-vs-brief coherence unchecked — revised form of R&S withdrawn High. `<SUBJ-004> <SUBJ-005>`
- [medium] F4: Engine materialization exact (sibling refs preserved) but retains `docs/spec/…` links → engine depends on docs/spec tree presence. (Architect) `<SUBJ-001>`
- [medium] F5: Template placeholder ranges vs hardcoded instance limits — governance ambiguity. (Architect High→Medium R2; R&S converged) `<SUBJ-002>`
- [medium] F6: Brief first-fill cognitive load; `omit`-vs-bracket notation inconsistency; tri-state `analyzer_enabled` defaults require external-doc cross-reading. (HCD High→Medium R2, exemplar-based) `<SUBJ-002>`
- [medium] F7: Stance→consolidation linkage invisible across Step 1→3. (HCD) `<SUBJ-003>`
- [medium] F8: ca3-skipguard advisory-only; compounds advisory-only control surface (Round-1, not reaffirmed R2). (R&S) `<SUBJ-002>`
- [low] F9: Consolidation Step 4c line-count checkpoint vs Step 5 self-check is circular. (Architect) `<SUBJ-003>`
- [low] F10: material_questions qualification criteria absent from role output contract. (HCD) `<SUBJ-003>`
- [low-positive] F11: Checkpoint/crash-resume consolidation mechanism validated as effective on fresh engine. (HCD) `<SUBJ-003>`

HEURISTIC (promotion candidate, operator decides): F5+F6 (+F1 notation facet) — three roles independently raised SUBJ-002 brief-format instability at medium; combined weight may justify high in the fix plan.

## Project-Wide Findings

- [x] BLG-candidate-1 · [medium] · Content-aware pin-vs-engine coherence checks needed beyond link-level validation · why: stale-content pins pass link pre-flight cleanly — **DISMISSED**
- [x] BLG-candidate-2 · [medium] · Meta-task exemption classification boundary needs indicators beyond prose · why: misclassification flips analyzer/CA-3 activation silently — **DISMISSED**
- [x] BLG-candidate-3 · [low] · material_questions qualification criteria missing from role output contract · why: every session inherits the gap; orchestrator cannot qualify questions — **DISMISSED**

Operator reply: `DISMISS: 1 2 3` — all three marks dismissed; none promoted to backlog (dismissed marks never enter the backlog; fix-relevant substance of items 1–2 remains covered by Task Findings F3/F4 and the WIP fix-plan channel).

## Post-Council Clarifications

- [x] Q1 (Human-Centric Designer): Is the exemplar consensus-doc (sess-doc-retrieval-efficiency, 160 lines) the ceiling or the floor for acceptable first-attempt output? · why: determines whether F6 loadability severity rests on evidence · Options: [ceiling/floor/neither] — **DISMISSED**
- [x] Q2 (Reliability & Security): Is an operator's proceed-anyway decision after an advisory check finding recorded anywhere (brief, consensus footer, answers.md)? · why: decides whether implicit trust is itself a finding · Options: [recorded where/nowhere] — **DISMISSED**
- [x] Q3 (Architect): Does check_gate_preflight.py resolve cross-worktree refs (`../council/…`) or same-tree siblings only? · why: bounds the F3/F4 residual-risk surface · Options: [cross-tree/same-tree/unknown] — **DISMISSED**

## Clarification Supplement Log

- Answered: — none —
- Dismissed: Q1, Q2, Q3 (operator reply `DISMISS: 1 2 3`, authoritative — "not relevant, proceed as decided"; no learning round triggered)
- Unresolved-archived: — none —
- Consensus Document effective version: v1

## Escalation References

— None —

## Downgraded Critical Findings

— None — (no critical findings were raised; three self-re-severities — Architect F5, HCD F6, R&S High#1→F3 — were evidence-driven Round-1 adjustments, not justification downgrades.)

## Footer

— No cross-session findings. Promotion gate log: 3 marks received, 0 retained (all dismissed by operator). Post-Council round closed: 0 answered, 3 dismissed, 0 unresolved — Resolved (clarifications exhausted). Prior-pin rehearsal (draft-rehearsal-1) findings F1–F17 are tracked in the WIP fix-plan; see git history of this path.

## Appendix A — Normalization Matrix (Step 1, exempt from cap)

| Subject ID | Severity | Stance | Key Finding (≤2 lines) | From Role |
|---|---|---|---|---|
| SUBJ-002,004,005 | high | support | `pin:` carrier absent → no mechanical immutability assertion | Architect |
| SUBJ-002,004,005 | medium | support | (revised) rehearsal windows skip blocking pre-flight; coherence unchecked | R&S (merged ↑) |
| SUBJ-004,005 | high | support | purpose marker cultural; verdict class unguarded | R&S |
| SUBJ-001 | medium | support | engine retains docs/spec dependency after extraction | Architect |
| SUBJ-002 | medium | support | template ranges vs hardcoded limits divergence (High→Medium) | Architect, R&S (converged) |
| SUBJ-002 | medium | null | first-fill loadability; notation inconsistency (High→Medium) | HCD |
| SUBJ-002 | medium | support | ca3-skipguard advisory-only compounding (R1, not reaffirmed) | R&S |
| SUBJ-003 | medium | null | stance→consolidation linkage invisible Steps 1→3 | HCD |
| SUBJ-003 | low | support | Step 4c vs Step 5 line-count circularity | Architect |
| SUBJ-003 | low | null | material_questions criteria absent from output contract | HCD |
| SUBJ-003 | low | null | checkpoint mechanism effective (positive) | HCD |
| SUBJ-002,004 | medium | support | meta-task exemption boundary is prose guidance only | Architect |

--- CONSOLIDATION CHECKPOINT --- Step 5 Self-Check — all matrix rows placed; no duplicate findings; 0 standing conflicts; statuses reflected (concerns×3 → conditional); main body <300 lines; Appendix A referenced in-place; zones + footer present

## Verdict

**ADVISORY** (rehearsal — not a switch-over gate)

The dogfood procedure mechanics execute cleanly on engine `draft@9662fb7`: pre-flight triple green, CA-3 full chain exercised (signals → synthesis → dismissal → trace), Core-only roster respected under meta-task exemption, one discussion round sufficed with a voluntary REC withdrawal resolving the only contradiction, and consolidation checkpoints proved crash-resumable. Residual procedural gaps (F1–F10) are feed for the post-series fix plan; none invalidates the rehearsal window or blocks the next rehearsal/gate-seed step. Session not eligible for gate counters (rehearsal-plan rule 6).

**Status:** completed
