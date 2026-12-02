# Session Task Brief — Post-Council Operator Questionnaire (V2-R): Authoritative Operator Clarifications & Learning Phase

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-26
session-id: sess-post-council-questionnaire-v2
analyzer_enabled: false  # meta-task: protocol/process design; Core roster only

## Session Goal

Redesign the Post-Council Operator Questionnaire after an OPERATOR CORRECTION to the
prior consensus (sess-post-council-questionnaire, conditionally-resolved). Select the
implementation that treats operator answers as **authoritative task-statement data**
and closes the information gap via a **post-resolution clarification (learning) phase**
instead of a full council re-run. Whether to build the questionnaire is DECIDED; this
session decides HOW.

## Operator Correction (MANDATORY PREMISE — not up for debate)

The operator (human) is the **source of truth** for the task statement. Therefore:

1. **Operator answers are NOT advisory.** An answer to a post-council question is new
   authoritative input that **augments the task statement** (the brief), exactly as
   CA-3 pre-council answers do. The prior consensus's `advisory-only` default is
   REJECTED by the operator and must be replaced.
2. **The concrete justification is this very workspace:** the immediately preceding
   council (sess-post-council-questionnaire) produced a consensus in which the roles
   demonstrably did not fully understand the task's intent (e.g. they set operator
   answers to advisory-only trust, missing the operator's core intent that the
   operator is the truth source for the task). Under the corrected design, that gap
   would surface as post-council questions ("What is the trust status of operator
   answers? What artifact do they amend?"), the operator would answer, the brief would
   be amended — and the correction would enter the record WITHOUT re-running the
   whole council.
3. **A learning phase, not a re-run:** after answers arrive, affected roles perform a
   bounded clarification/re-review pass against the amended brief — NOT a fresh
   5-phase council. The design must specify this phase.

## Prior Consensus — What Stands, What Falls (from sess-post-council-questionnaire)

STANDS (carried forward as design constraints):
- Compact delivery: role-authored structured questions (text ≤200, one-line role-authored `why` ≤100 = decision driver, not pros/cons).
- No LLM reformatter agent (operator-ingress "never paraphrase via LLM" invariant); compactness enforced structurally (schema maxItems + template).
- Questions come from roles' open_questions surfaced at consolidation; deterministic moderator dedup.
- Answers captured as a hash-chained artifact (provenance: operator_id, version counter).

FALLS (must be redesigned):
- `advisory-only` default trust → replaced by **authoritative amendment of the task statement**.
- "Session is closed; questions are a passive data artifact carried to next cycle" → replaced by an **active bounded post-resolution clarification phase** that updates the brief and lets affected roles re-review.
- `VAL.supplement_scope_breach` as a *hard block* on new subjects → must be re-examined: if the operator is the truth source, an operator answer MAY legitimately broaden/narrow the task. The guard cannot block the operator; it may only flag divergence for the re-review pass.

## Design Questions (the actual focus of THIS session)

- [SUBJ-001]: **Trust & amendment target.** Operator answers amend the *task brief*
  (new `brief_version`, per CA-3 precedent) — but the session already produced a
  Consensus Document bound to the old brief. What is the precise chain of effect:
  answer → brief v(n+1) → what happens to the existing Consensus Document (kept as
  history? marked superseded? amended in place)? Which trust semantics does the
  amendment carry into the learning phase and any later sessions?
- [SUBJ-002]: **Learning phase mechanics.** Define the post-resolution phase
  (call it Phase 6 / "Clarification Round" or better): trigger condition (answers
  received), participants (only roles whose questions were answered? all core roles?),
  boundedness (1 pass? per-question response? word caps), and exit (Consensus Document
  amendment v(n+1)? per-subject re-affirmation?). What must it NOT become (full Phase
  2-3 replay)?
- [SUBJ-003]: **State machine & loop safety.** Where does this live in
  `phase_state {active, awaiting-operator, resolved, failed}`? Does a resolved session
  transition to a reopened state on answer arrival? What bounds prevent an endless
  ask-answer-ask loop (max supplement rounds? budget)? What happens at exhaustion?
- [SUBJ-004]: **Question generation at Phase 5.** Which questions qualify? Only
  information-gap-class gaps that would have changed the decision had they been
  answered (a materiality filter) — or every surviving open question? Who marks
  materiality: the raising role in its review (structured field), or the moderator?
  Keep the ≤3/≤5 caps.
- [SUBJ-005]: **Divergence handling.** If, after operator answers, a role's re-review
  finds the amended brief CONTRADICTS the original consensus decision — what happens?
  (Re-affirmation per subject? A delta verdict? Escalation?) The prior
  `supplement_scope_breach` hard-block must be redesigned into something that
  respects operator authority while keeping the audit honest.
- [SUBJ-006]: **Consolidated recommendation** — final named design (phase name,
  artifact set, schema deltas, state transitions, guards), plus what to mark as
  superseded in the v1 consensus doc.

## Questionnaire per Role

**Architect:**
- Precise artifact/version chain: brief_version bump → learning phase inputs → Consensus Document amendment; where do QuestionnaireRecord/Supplement fit without creating a parallel truth lineage?
- Is "Phase 6" the right shape, or a Phase-4/5 loop-back with a bound counter?

**Reliability & Security Specialist:**
- With operator answers authoritative, what replaces advisory guards? Audit-truth risk: consensus v1 and v2 coexisting — how is the canonical current decision always unambiguous?
- Loop-safety: max rounds, exhaustion behavior. How to keep scope-widening by the operator visible (flag, not block) in the audit trail?

**Human-Centric Designer:**
- Operator experience: receiving questions after "done", answering, seeing the effect. What makes the operator feel *consulted as truth source*, not *bothered after closure*?
- Format of the learning-phase output back to the operator: what must they see to trust that their answer was understood (e.g. role's one-line acknowledgment/delta)?

**Operations Engineer:**
- Real cost of the learning phase: which subagent launches, token budget, worst case (answers trigger full re-consensus?).
- Fallback mode (markdown, no moderator) vs moderator mode: how does a fallback session express brief v2 + Phase 6 without the runtime?

## Output Limits
Same as standard: 5–7 findings, 3–5 recommendations, 2–3 open questions, ~150 lines.
