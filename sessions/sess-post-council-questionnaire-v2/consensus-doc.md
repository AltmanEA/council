# Consensus Document — Post-Council Operator Questionnaire V2: Authoritative Clarifications & Learning Round

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session-id: sess-post-council-questionnaire-v2
date: 2026-11-26
status: resolved

## Supersedes

This document supersedes the consensus of `sess-post-council-questionnaire` (v1) on
all points touching answer trust and lifecycle, per direct operator correction:
operator answers are **authoritative task-statement data**, not advisory notes.
v1 remains on disk as history (`superseded_by` this document).

## Decision and Rationale

The Council adopts the **Clarification Round design**: a bounded post-resolution
learning phase (Phase 6, "Clarification Round") in which post-council questions
(a) are role-marked material, (b) are answered authoritatively by the operator,
(c) amend the task brief (`brief_version++`), (d) trigger a narrow re-review by
affected roles only, and (e) produce an amended Consensus Document — **without**
a full council re-run and **without** new `phase_state` enum values.

This directly addresses the operator's correction and its motivating example: the
v1 session misunderstood the operator's intent (made answers advisory-only) and
required a full manual re-run. Under this design, that gap surfaces as a material
post-council question, the operator's answer amends the brief, affected roles
re-review in one bounded pass, and consensus v2 is produced at ~1:7 the token cost
of a full re-run (Ops measurement: ~6–24K vs ~100–180K).

### The flow (fallback mode = first-class)

1. **Phase 5 (unchanged) + questionnaire.** Each role's review carries a structured
   `material_questions: [q-index]` list — questions whose answer would change that
   role's position (default NOT material; roles actively promote — anti-bloat).
   Consolidation unions them, dedups, caps at **≤3** (schema max 5). The Consensus
   Document ends with a `## Post-Council Clarifications` checklist.
2. **Delivery.** Operator sees status `Resolved (clarifications pending)` and ONE
   batched block: `- [ ] Q1 (Architect): <question ≤200> · why: <≤100> · Options: …`.
   Answers come as a single numbered reply; `DISMISS: <n>` = authoritative
   "not relevant, proceed as decided" (hashed, no re-review).
3. **Amendment.** Non-dismissed answers → `answers.md` (hash-chained supplement),
   merged into the brief: `task-brief-amended.md`, `brief_version++` (CA-3
   precedent — operator input is authoritative at original-brief level).
4. **Learning round 1 (bounded, one pass).** Only roles whose material questions
   were answered re-review; input capped ≈8K tokens: `{amended brief, own prior
   review, answer(s)}`. Output = one-line delta per affected subject
   (`position unchanged` / `now recommends X`). Operator-visible output: one-page
   delta view (brief diff 3–5 lines + per-role deltas + "Consensus v2 — confirmed"),
   never a transcript.
5. **Contradiction handling.** If a role flags `VAL.amendment_contradiction` on
   SUBJ-X (answer contradicts the v1 decision): the answer, being operator truth,
   AMENDS the decision by fiat; the flagged subject alone gets **learning round 2 —
   targeted retry** (that role, that subject only). Still contradictory after
   round 2 → `notice.contradiction_unresolved` archived into the final document's
   footer. Never a full re-consensus.
6. **Close.** Consensus Document amended in place with inline per-subject diff,
   `consensus_version++`; footer log lists answers / dismissals / unresolved items.
   Status becomes `Resolved` (clean) or `Resolved (clarifications exhausted)`.

## Subjects with Outcomes

| Subject | Outcome | Decision |
|---------|---------|----------|
| SUBJ-001 Trust & amendment target | Agreed | Answers are authoritative brief amendments (`brief_version++`); Consensus Doc amended in place, immutable history via hash chain; no parallel truth lineage. |
| SUBJ-002 Learning phase mechanics | Agreed | Bounded Clarification Round: round 1 = affected roles, 1 pass, capped input; round 2 = targeted contradiction-retry only. Delta one-pager back to operator. NOT a Phase 2–3 replay. |
| SUBJ-003 State machine & loop safety | Agreed | NO new `phase_state`. Manifest fields: `supplement_rounds_used`/`max` (max 2), `learning_complete: bool`, `consensus_hash`. Round bound 2 (compromise: Ops 1, R&S/Architect 3). |
| SUBJ-004 Question qualification | Agreed | Role-promoted `material_questions` (default false), union+dedup, cap ≤3 operational / 5 schema. Operator may DISMISS. |
| SUBJ-005 Divergence handling | Agreed | v1 scope-breach hard block REJECTED (operator may widen scope). Replaced by flag `VAL.supplement_scope_widened` + `scope_diverged: true` → learning round escalates to ALL core roles. `reopened_subjects ⊆ subjects mentioned in answers` otherwise. |
| SUBJ-006 Consolidated recommendation | Agreed | The flow above; v1 advisory model marked superseded. |

## Mandatory Implementation Constraints

| # | Constraint | Source |
|---|-----------|--------|
| C-1 | Operator answers are authoritative task-statement input; they amend the brief (`brief_version++`), trusted at original-brief level (CA-3 precedent). Advisory-only status is PROHIBITED. | Operator mandate |
| C-2 | No new `phase_state` enum values. Lifecycle carried by manifest fields: `supplement_rounds_used`/`supplement_rounds_max` (≤2), `learning_complete`, plus `consensus_hash` on ConsensusVerdict. (Maximum simplicity.) | Ops, Architect, R&S converged |
| C-3 | Round bound = 2: round 1 general (answered subjects), round 2 targeted contradiction-retry only. Exhaustion → `supplement_exhaustion_note` in doc + `notice.contradiction_unresolved` per open item. | Ops↔R&S compromise |
| C-4 | Materiality: default NOT material; roles promote via structured `material_questions` list. Union → dedup → cap ≤3 (schema maxItems 5). | HCD (default-false rationale accepted over Architect's default-true) |
| C-5 | Question format inherited from v1: `text ≤200` + role-authored one-line `why ≤100` (decision driver, not pros/cons); no LLM reformatter agent; deterministic moderator dedup. | v1 consensus, upheld |
| C-6 | Narrow re-review: only roles whose material questions were answered; input capped ≈8K tokens (amended brief + own review + answers). Exception: `scope_diverged: true` → all core roles. | Ops, R&S, Architect |
| C-7 | Scope divergence: flag, never block. Operator answers introducing new subjects emit `VAL.supplement_scope_widened` (informational) + full-core re-review. | R&S, Ops, operator mandate |
| C-8 | Contradiction rule: operator answer amends the decision by fiat on subjects it names; roles re-review named subjects only (`reopened_subjects ⊆ subjects mentioned in answer`); post-learning role dissent allowed as recorded reservation, cannot force re-review. | R&S |
| C-9 | Provenance: `answers.md`/QuestionnaireRecord hash-chained (operator_id, questionnaire rounds); `consensus_hash` = sha256 of ConsensusDocument body; consumers cross-check embedded `brief_version` against manifest to detect superseded docs. `amendment_hash` REJECTED as redundant (R&S↔Architect merge). | R&S, Architect |
| C-10 | Operator surface (fallback first-class): batch ≤3 in one block; single numbered reply; `DISMISS: <n>`; status line `Resolved (clarifications pending)` → `Resolved` / `Resolved (clarifications exhausted)`; final footer log: answered / dismissed / unresolved-archived. Learning output = one-page delta view, never transcript. | HCD, Ops |
| C-11 | Fallback layout under `sessions/<id>/`: `task-brief.md` (immutable v1), `task-brief-amended.md` (v2), `answers.md`, `learning-round-<role>.md`, amended `consensus-doc.md` (inline diff + footer log). Works with no runtime. | Ops |

## Rejected / Revised from v1 Consensus

- **v1 C-6 (advisory default trust)** — REJECTED by operator: truth-source authority, brief amendment semantics.
- **v1 C-7 (`VAL.supplement_scope_breach` hard block)** — REJECTED as operator-authority violation; replaced by flag + broadened re-review (C-7 above).
- **v1 C-9/C-10 (passive artifact on closed session; carried to next cycle)** — REPLACED by the bounded active Clarification Round.
- **`Phase 6` as a formal protocol phase vs post-consensus flow hook** — Ops argued no separate phase definition needed; Architect conceded. Settled: it is a **named bounded overlay of Phase 5** ("Clarification Round"), not a sixth numbered protocol phase; documentation goes in `protocol-core` §Phase 5 extension, not a new phase section.
- **`amendment_hash`** — dropped as redundant against `consensus_hash` + `brief_version` (R&S, accepted by Architect).

## Reservations

None. All four roles concluded `agree` in Phase 3.

## Open Questions (deferred, non-blocking)

1. Is `supplement_rounds_max` configurable via task brief, or fixed at 2 (audit consistency). Leaning fixed.
2. Learning-round output schema: reuse `RoleReview` with `phase_id=6` (leaning yes — simplicity) vs dedicated `Phase6Review`.
3. Whether scope-divergence emits an operator notification event beyond the manifest (visibility at exhaustion).

## Action Items

1. `docs/en/protocol-core/index.md` — define the Clarification Round as Phase 5 extension: materiality field, flow steps 1–6, contradiction rule, DISMISS semantics.
2. `docs/en/service-contract/index.md` — `material_questions` on RoleReview; `post_consensus_questions` (≤5) + `consensus_hash` on ConsensusVerdict; `supplement_rounds_used/max`, `learning_complete`, `questionnaire_version` on SessionManifest; `VAL.supplement_scope_widened` (informational), `VAL.amendment_contradiction`, `notice.contradiction_unresolved` codes.
3. `docs/en/operator-ingress/index.md` — clarification delivery & resolution verbs; confirm non-escalation path.
4. `draft/index.md` + `draft/session-consolidation-prompt.md` + `draft/session-task-brief-template.md` — fallback layout (C-11), question checklist format, status-line convention, delta one-pager, exhaustion note copy (HCD wording adopted).
5. Mark v1 consensus doc `superseded_by: sess-post-council-questionnaire-v2` (header note).
6. Tooling (deferred): `check_all.py` hooks for round-cap and version monotonicity.

## Downgraded Critical Findings

— None — (v1's R&S criticals on LLM-paraphrase and divergence were resolved by design acceptance, not downgrade.)
