# Architect Review

## Summary Position

Operator answers must flow through a **bound Clarification Round (Phase 6)**—not a full council replay—where operator answers amend the brief (`brief_version` bump, CA-3 precedent), a one-pass learning phase lets affected roles re-review, and the Consensus Document is amended *in-place* with hash-chained provenance that records "superseded by clarification on reason," eliminating any parallel-truth lineage.

## Key Findings

- [high] **<SUBJ-001>** Per CA-3 (§Pre-Phase 0, step 5), operator answers merge into the brief as a new `brief_version`; the same authority applies post-resolution. The chain is: **operator answer → QuestionnaireRecord/Supplement (read-only history) → SessionManifest.brief_version n→n+1 (canonical) → learning-phase inputs (amended brief) → ConsensusVerdict.amendment_hash → updated-consensus-doc.md**. The old ConsensusDocument is retained at its path as `<session>-consensus-v1.md` (or inline `<superseded_by>: <hash>`) with only the hash-chain pointer amended, never duplicated decision content.
- [high] **<SUBJ-002>** A **dedicated Phase 6** ("Clarification Round") is architecturally correct over a Phases 4→5 loop-back: the resolved session stays terminal; Phase 6 is a *bounded*, one-pass overlay whose purpose is singular—reconciling answers to the original decisions. Exit condition: Consensus Document emits a single amendment delta (not per-subject re-deliberation). Guardrail: no role may inject new analysis arguments beyond what the clarified brief enables.
- [high] **<SUBJ-005>** With operator authority established, the prior C-7 `VAL.supplement_scope_breach` hard-block (C-7: subject must exist in `blocking_subjects`/`disagreement_subjects`) becomes a **flag**, not a block: emit `VAL.supplement_scope_widened` (audit event) recording which new subjects were introduced by the operator's answer, but allow the learning phase to proceed. If a re-review finds the amended brief contradicts the original verdict, emit `VAL.amendment_contradiction` per subject—a structured delta verdict, not an escalation. Exhaustion (>3 rounds) auto-closes the session with all unanswered items archived.
- [medium] **<SUBJ-003>** Materiality gate: only questions marked `material: true` by the raising role enter Phase 6; every surviving open question starts as material unless explicitly demoted. The raising role declares materiality in its Phase 5 review output (structured field, schema-enforced default `true`). Moderator consolidates with dedup.
- [medium] **<SUBJ-004>** The revised `phase_state` enum adds `clarifying` between `resolved` and a final `closed`. Transition table: `resolved` → (answers received) `clarifying` → (amendment applied OR exhaustion) `closed`. A second manifest write during clarification increments both `brief_version` and a new `questionnaire_version` (renamed from prior consensus usage); the manifest hash chain encodes each amendment commit, answering "v1 was amended, here is why".
- [low] **What survives from the prior consensus:** compact format (≤200/≤100-why), no LLM reformatter, ≤3/≤5 caps, hash-chained QuestionnaireRecord/Supplement, deterministic moderator dedup. These remain valid constraints.
- [low] **What falls:** advisory-only default, scope-breach hard-block, passive artifact posture, "session closed = questions carried forward only."

## Recommendations

1. **Schema deltas to `service-contract/index.md`:** add `post_consensus_questions: QuestionItem[]` to ConsensusVerdict (as before, now with `trust_level: "authoritative"` default), add `questionnaire_version` + `current_supplement_round` to SessionManifest, add `amendment_hash` to ConsensusVerdict, add event types `questionnaire.answers-received`, `questionnaire.clarification-complete`, rename `VAL.supplement_scope_breach` → `VAL.supplement_scope_widened` (informational).
2. **Protocol-core update:** insert Phase 6 after Phase 5, defined as a one-pass clarification overlay with explicit enter/exit conditions; document the `resolved → clarifying → closed` transitions in the outcome-to-transition table.
3. **Fallback-mode adapter:** render Phase 6 identically in markdown using a `## Post-Council Clarification` section appended to `consensus-doc.md`, with the amended brief diff and role re-review notes; no runtime required—the orchestrating agent performs the amendment pass.
4. **Tooling (deferred):** `tools/check_all.py` validation hooks for `questionnaire_version` monotonicity, supplement round cap ≤3, and scope-widening audit-event presence on every amended consent document.

## Open Questions

1. Should `amendment_hash` be computed over the *full* ConsensusDocument text (cheaper, preserves narrative) or only over the specific `{subject, decision}` tuples that changed (more precise delta tracing)?
2. During Phase 6, should all core roles re-review uniformly, or only those whose questions received answers? (Narrow window reduces cost but risks blind spots on cross-subject implications.)
3. How does the fallback orchestrator express the dual-version brief diff to the operator in a way that matches the HCD expectation ("feel consulted as truth source") without requiring structured tooling?

## Status
agree
