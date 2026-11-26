# Operations Engineer Review

## Summary Position

The learning phase costs ~⅙ of a full council re-run; implement it with `questionnaire_version`, 1-pass bounded learning, hash-chained supplement on the amended brief, and contradiction-flag-for-operator (not escalation); C-6/C-7 must be dropped or softened in V2.

## Key Findings

- **[high – SUBJ-003]** Cost per learning round: 1–4 affected-role subagents launch in parallel, each receiving `{amended_brief_v2, prior_review, operator_answer} ≈ 4–6K tokens` input + 2–3K output → **6–18K tokens/round**. Max 1 pass (task-brief SUBJ-002 says "bounded clarification/re-review pass", not iterative loop). **Worst case**: all 4 core roles × 1 round = **24–72K tokens**.
- **[high – SUBJ-003]** Full council re-run baseline: Phase 1 brief load + Phase 2 (4 roles × ~10K each) + Phase 3 discussion (up to 2 rounds × 4 roles) + Phase 4/5 overhead ≈ **~100–180K tokens/session**. Learning-phase-to-re-run ratio: **≈ 1:7 worst-case, 1:25 average** (typically 1–2 affected roles). The phase pays for itself unless every question triggers a 4-role re-review. Cap at 1 learning pass by design (SUBJ-002 explicitly rejects "a full Phase 2-3 replay").
- **[medium – SUBJ-005]** Fallback mode file layout (must work without moderator): under `sessions/<session-id>/`: (a) `task-brief.md` unchanged, (b) `task-brief-amended.md` or `task-brief.md` with `brief_version: N+1` header frontmatter appended, (c) `consensus-doc.md` carries the original consensus v1 body plus a `## Supplement` section containing the questionnaire, answers, and any learning-round deltas, (d) per-learning-round files `learning-round-<role>.md`. No `events.jsonl` needed — the human operator orchestrates. This keeps everything markdown, deterministic, and readable.
- **[high – SUBJ-005]** Old C-7 (`VAL.supplement_scope_breach` hard block) conflicts with operator-as-truth-source premise: if the operator legitimately broadens/narrowed scope via an answer, the guard cannot block it. Replace with an audit flag (`scope_adjustment_detected`) recorded in the learning-round artifact, visible to the operator before final sign-off. Similarly, drop C-6's advisory-only default — operator answers are authoritative now (operator correction explicit).
- **[medium – SUBJ-005]** Contradiction handling: when a learning-round role flags `"answer contradicts decision on SUBJ-X"`, cheapest honest path = **flag + operator decides**, not full re-consensus. Record the contradiction as a delta entry in the learning-round file; the operator either adjusts the answer (re-invoking that specific role once), accepts the contradiction (marking the affected subject as amended), or declines both. Escalation is unnecessary overhead — this is bounded information-gap closure, not an adversarial disagreement. Reserve escalation only if the operator cannot resolve within a reasonableness threshold (e.g., two failed targeted rounds on same subject).
- **[low – SUBJ-003/SUBJ-006]** Hash-chained supplement remains valid — each learning-round appends to a hash chain rooted in the questionnaire answers; this provides provenance even when brief and consensus diverge. Retain `questionnaire_version` as a simple integer bump per round (NOT `brief_version`). Retain no-reformatter-agent (C-1 still applies).
- **[medium – SUBJ-003]** `phase_state` changes: do NOT add `learning` as a new enum value. Instead: after `resolved`, set `phase_state` back to `active` (the session is effectively reopened for learning), OR keep `resolved` and add a field `post_resolution_learning.active: true` on the manifest/supplement. Recommendation: `resolved` persists; add optional `learning_phase_active: boolean` + `learning_rounds_used: integer` counters. At exhaustion (or 1-pass completion), set a terminal flag `learning_complete: true`.

## Recommendations

1. **PhaseStateDelta:** Add `learning_rounds_max: integer (default 1)` and `learning_rounds_used: integer (default 0)` to the manifest/Supplement record. Keep `phase_state = resolved`; use the counters to bound lifecycle. On first answer receipt, increment `learning_rounds_used`; once exhausted, emit a `notice.learning-complete` event. No new `phase_state` enum values needed — this avoids touching `phase_id` frozen enumeration.
2. **Cost-enforced single pass:** Enforce 1 learning round maximum at the tool level (fallback: human marks `[learning] done` after reviewing all role responses). Hard-code: learning-subagent payload capped at brief + prior review + answer text (≤8K input total per role). Operator reviews consolidated deltas and signs off → consensus v2 written.
3. **Fallback file convention:** Define `task-brief.md` (original, immutable), `consensus-doc.md` (amended in-place via structured `## Post-Council: Amended Subjects` section that patches specific decisions, retaining original text below as anchor), `answers.md` (hash-chained questionnaire answers with `questionnaire_version`), and `learning-round-<role>.md` (per-role re-review output). All stored under `sessions/<id>/`.
4. **Drop C-6 advisory default & C-7 scope-breach block;** replace C-7 with `scope_adjustment_flagged: boolean` on the Supplement. Operator answers are authoritative brief amendments by mandate — guards can only observe/flag, never block.
5. **Contradiction = flag → operator resolve.** Never auto-escalate. If the operator cannot decide, retry that specific role once more (targeted resolution round, same pattern as blocked-in-scope from fallback § Phase 3). Two failures → escalate as information-gap.

## Open Questions

1. Should `brief_version` be bumped when an operator answer materially changes the task *definition* (not just adds data)? CA-3 precedent bumps on brief-affecting changes — should learning-phase answers inherit that semantics, or stay confined to `questionnaire_version`?
2. What constitutes "affected roles"? Only roles that asked questions answered? Or all roles that contributed findings relevant to subjects touched by the answer? Affects token budget directly (1 role = 6K vs 4 roles = 24K).
3. Does the `post_consensus_questions` typed array from the prior consensus (SUBJ-001) persist on `ConsensusVerdict`, or does the learning paradigm change its placement (e.g., move into a dedicated `QuestionnaireRecord` artifact instead)?

## Status
concerns
