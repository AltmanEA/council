# Reliability & Security Specialist Review

## Summary Position

Operator authority is structurally enforced by treating questionnaire answers as brief amendments (`brief_version++`) bound to the same session, making the canonical decision unambiguous via `ConsensusVerdict.state=amended` with a `previous_verdict_hash` pointer, while loop-safety is bounded to **3 supplement rounds** with an explicit exhaustion transition to `resolved_with_supplement`.

## Key Findings

- **[critical, SUBJ-003] Decision-source ambiguity without hash-chained version linkage.** When v1 and v2 consensuses coexist in the same workspace, any consumer reading both cannot deterministically identify "the current decision" unless one is explicitly marked `superseded` with a `previous_verdict_hash` reference to the v1 artifact. Without this invariant, downstream tools (manifest, audit log, next-cycle task brief) may silently operate on stale v1 semantics. The canonical consumer rule: *read the `ConsensusVerdict` whose `state` is `active` or `amended`; follow `previous_verdict_hash` links to reconstruct full history.* Immutable preservation: v1 text is never overwritten—only annotated with `superseded_by` field pointing to the v2 path, and the hash chain recorded in the manifest.

- **[critical, SUBJ-003] Trust inversion cascade.** Under the corrected design, operator answers amend the brief → the brief change retroactively affects the validity context of every subject already decided in consensus v1. A reader who does not understand this retroactive binding will treat v1 as equally valid current state. Mitigation: the manifest MUST carry the latest `brief_version` AND a `consensus_version` counter; consumers cross-check that the consensus doc's embedded `brief_version` matches the manifest's current value—if not, the consensus is superseded. This prevents silent trust inversion.

- **[high, SUBJ-005] Replaced hard-block loses early detection.** `VAL.supplement_scope_breach` was a deterministic guard that failed writes before damage. The replacement must be: emit `notice.scope-divergence` event at write time (non-blocking, advisory), set `scope_diverged: true` on the QuestionnaireRecord, and require the learning phase to process it. If the divergence flag is present, the moderator must route affected-subject re-review to all core roles—not just question-origination roles—because scope-wide changes affect all subject contexts. The audit trail records: original scope set → amended scope set → subjects added/removed → each role's re-review stance on diverged subjects.

- **[high, SUBJ-003] Loop explosion via unresolved contradiction chains.** Without a round bound, the cycle (question → answer → role re-review finds contradiction → new question about the contradiction → repeat) can grow unboundedly. Fix: **3 supplement rounds maximum**, encoded as `supplement_round_max: 3` on the manifest (or SessionManifest extension). Each round = Q → A → learning-phase re-review. At exhaustion (round 3 completed), the session transitions automatically to `resolved_with_supplement`: the consensus document is amended v(n+3) incorporating all accepted answers, open contradictions are recorded as persistent `[ ]` items with `exhausted: true`, and no further questioning occurs.

- **[medium, SUBJ-005] Contradiction opening rule underspecified.** When operator answers contradict consensus v1: only subjects explicitly named in the answer's scope are reopened for role re-review in the learning phase (intrinsic scope of the answer). Subjects not mentioned remain decided by fiat—the operator's truth-source authority amends them without re-review. Roles disagreeing with the amended decision retain the right to escalate post-learning, but cannot force a re-review of non-named subjects. Rule: `reopened_subjects ⊆ subjects_mentioned_in_answer`, computed by the moderator's deterministic extraction from the answer payload.

- **[medium, SUBJ-003] Exhaustion artifact decay risk.** At round exhaustion, `resolved_with_supplement` produces a consensus doc containing partially-amended decisions. A future consumer might discard the augmented doc as "incomplete." Guard: append a `supplement_exhaustion_note` section to the consensus doc stating the round limit was reached, list unanswered/open contradictory subjects with recorded role positions, and mark the document `status: resolved_with_supplement` (distinct from `resolved`/`conditionally-resolved`).

## Recommendations

1. **Canonical decision identifier:** Require every `ConsensusVerdict` to carry `verdict_hash` (sha256 of canonical form excluding hash itself) and `previous_verdict_hash` (when superseded). The manifest `latest_consensus_ref` always points to the terminal-version doc. V1 is preserved immutably under `archive/sessions/<id>/consensus-doc-v1-original.md` with a manifest entry `superseded_by` → v2 path.

2. **Loop-bound implementation:** Add `supplement_round_max` (integer, default 3) and `supplement_round_current` (integer, starts 0) fields to `SessionManifest` (via service-contract delta). The Phase 6 trigger increments `supplement_round_current`; when equal to `supplement_round_max`, the exhaust transition emits `session.phase-changed` with `phase_state=resolved_with_supplement` and appends the exhaustion note. The bound is small enough to prevent token blowout but large enough for one corrective pass.

3. **Scope-divergence flag instead of hard block:** Replace `VAL.supplement_scope_breach` error with `notice.scope-divergence` advisory event. On write of a QuestionnaireRecord, the moderator runs the same scope-existence check; if any referenced subject is absent from the consensus blocking/disagreement lists, emit the notice, set `scope_diverged: true` on the record, and mandate full-core-role re-review in the learning phase instead of question-originator-only.

4. **Contradiction handling rule codified:** Define `reopened_subjects` as the intersection of subjects explicitly referenced in operator answers and the session's existing `blocking_subjects` / `disagreement_subjects` arrays. Only those subjects enter the learning phase re-review; all others are amended by fiat. Document this as a protocol rule alongside the QuestionnaireRecord schema.

## Open Questions

1. Should `supplement_round_max` be configurable per-session (e.g., 2 for simple tasks, 3 for complex) via the task brief, or hardcoded at 3 for simplicity and audit consistency?
2. Does the learning phase re-review output need its own schema (e.g., `Phase6Review` extending `RoleReview`) to distinguish it from regular reviews, or can existing `RoleReview` with a `phase_id=6` suffice?
3. When the session exhausts supplement rounds and enters `resolved_with_supplement`, should the operator receive a notification event, or is the manifest state sufficient for visibility?

## Status
concerns
