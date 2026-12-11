# Consensus Document — Post-Council Operator Questionnaire (V2)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session-id: sess-post-council-questionnaire
date: 2026-11-26
status: superseded
superseded_by: sess-post-council-questionnaire-v2

> **SUPERSEDED (operator correction 2026-11-26):** the advisory-only answer-trust
> default (C-6) and passive-artifact lifecycle (C-9/C-10) of this document were
> rejected by the operator; operator answers are authoritative brief amendments
> processed via a bounded Clarification Round. See
> `sessions/sess-post-council-questionnaire-v2/consensus-doc.md`. Remaining parts
> (question format, caps, no-LLM-reformatter, hash-chained supplement) carry over.

## Decision and Rationale

The Council decides to implement the **Post-Council Operator Questionnaire** as a **Variant B-hybrid**: a typed, schema-enforced `post_consensus_questions` array on the `ConsensusVerdict` artifact, produced deterministically at Phase 5 consolidation, with answers captured in a hash-chained Supplement — and **no synthesizer service agent**.

Rationale (convergent findings, all four roles):

- **Structural cleanliness (Architect, Ops).** Post-council questions are *non-blocking* continuations of an already-resolved session. They must NOT route through the escalation pipeline (`EscalationRecord` / `awaiting-operator`), and must NOT introduce a 6th `phase_state`. Attaching them as a flat typed array to `ConsensusVerdict` (the session is already `resolved`) keeps them a *data artifact*, not a *workflow state*.
- **Invariant preservation (R&S).** Variant A's LLM "Escalation Reformatter" (CA-4) would paraphrase operator-facing text, violating `operator-ingress` §Escalation Presentation ("never paraphrases the request through an LLM"). REJECTED. Compactness is enforced structurally (schema `maxItems` + fixed template), not by an LLM rewrite pass.
- **Zero cost (Ops).** Variant B-hybrid requires zero agent launches and zero new lifecycle states; questions are collected from each role's structured review output and deduped by the moderator's deterministic consolidation step. Variant C (reusing CA-3) was DEFERRED: CA-3 is a pre-Phase-1, brief-open pass; post-consensus is a post-decision, brief-locked pass — reusing the same machinery would conflate audit trails and add ~8–12K tokens/session for a step that is a template merge.
- **Answer correctness without pros/cons (HCD).** Each question carries `origin_role` and a mandatory one-line `why` (a *decision driver*, ≤100 chars), authored by the originating role as structured metadata — not auto-generated. "No pros/cons" bans argumentation prose, not provenance context; the one-line `why` keeps questions answerable in one pass.

## Rejected Variants

- **Variant A (CA-4 Escalation Reformatter).** Rejected. Violates the no-LLM-paraphrase invariant (R&S, critical); duplicates blocking escalation machinery for a non-blocking concern (Ops); adds per-session token cost with heuristic (non-deterministic) compactness (Architect).
- **Variant C (reuse CA-3 post-consensus).** Deferred, not rejected. Symmetry with the pre-council grill is real (HCD) but does not justify a post-Phase-5 lifecycle slot, brief-vs-supplement output collision, or recurring token cost. If revisited, it MUST be a distinct agent ID (`CA-3b`) with its own `ca-run.jsonl` trace key and MUST NOT touch `brief_version` (R&S).

## Subjects with Outcomes

| Subject | Outcome | Notes |
|---------|---------|-------|
| SUBJ-001 Artifact & schema placement | Agreed | Typed `post_consensus_questions` on `ConsensusVerdict`; NOT the escalation pipeline; NOT a new phase_state. |
| SUBJ-002 Compactness enforcement | Agreed | Schema `maxItems` (hard bound 5) + fixed template + mandatory `why`. Deterministic, not LLM. |
| SUBJ-003 Context vs verbosity | Agreed | `origin_role` + role-authored one-line `why` (≤100). Pros/cons prose banned. |
| SUBJ-004 Answer capture & trust | Agreed (cond.) | Supplement + `QuestionnaireRecord`, hash-chained; `questionnaire_version` on manifest (NOT `brief_version`); default trust `advisory`. Reservation: scope-breach/contradiction guards must exist. |
| SUBJ-005 Operational cost & lifecycle | Agreed | Zero agents, zero new states, zero runtime tokens; addendum to a `resolved` session. |
| SUBJ-006 Selection decision | Agreed | Variant B-hybrid. |

## Mandatory Implementation Constraints

| # | Constraint | Source | Detail |
|---|-----------|--------|--------|
| C-1 | No synthesizer/rewriter agent | R&S (critical), Ops, Arch | Questions collected from role reviews and deduped by the moderator's deterministic consolidation pass. No LLM reformatter. |
| C-2 | Typed array on `ConsensusVerdict` | Arch, Ops | `post_consensus_questions: QuestionItem[]`; `QuestionItem = {question (≤200), origin_role (role-catalog id), why (≤100, required non-empty), trust_level (enum)}`. |
| C-3 | Machine cap: hard 5 / operational 3 | Ops, R&S, Arch | JSON-schema `maxItems: 5` (hard); operational default/policy cap = 3 per session (config, no code change). |
| C-4 | `why` mandatory, role-authored | Arch, HCD, R&S | Required non-empty at schema level; authored by the originating role at review time (not transcript-summarized). Resolves the no-pros/cons vs answerability tension. |
| C-5 | Answers in hash-chained Supplement | R&S, Ops | `QuestionnaireRecord` (moderator mode) / `consensus-doc-supplement.md` (fallback), with `supplement_hash` recorded in a new `post_council_supplement_ref` field on `SessionManifest`. |
| C-6 | Trust default = advisory | R&S, HCD | A post-council answer CANNOT silently reopen a decided subject. Contradiction → advisory `VAL.supplement_contradiction` event; reopening requires an explicit operator verb (`council.amend_consensus`), separate escalation. |
| C-7 | Scope-breach guard | R&S | On `QuestionnaireRecord` write, every answer's referenced subject MUST exist in `ConsensusVerdict.blocking_subjects` or `disagreement_subjects`; else fail `VAL.supplement_scope_breach`. Catches late scope injection. |
| C-8 | Version counter, not brief_version | Arch, R&S | New `questionnaire_version` integer on `SessionManifest`, independent of `brief_version`; increments per supplement write. Post-council answers amend the *decision record*, not the *task*. |
| C-9 | No new phase_state | Ops, Arch | Post-council questions attach to a `resolved` session as an addendum. No 6th state, no `awaiting-operator` reuse, no budget interaction. |
| C-10 | Unanswered = persistent, never auto-resolved | Ops, R&S | Unanswered items persist as visible `[ ]` open items carried into the next cycle. No `timeout_at`, no fallback, no synthetic resolution. Operator decides after two cycles. |

## Reservations

- **Reliability & Security Specialist** — `concerns` (narrowed, not blocking). Holds two guards as non-negotiable: scope-breach check C-7 and advisory-only default C-6 (no silent decision reopening). Also records that post-council answers do NOT inherit CA-3's "original-brief level" trust authority — the pre-decision/post-decision asymmetry is material.
- **Architect** — `concerns` (narrowed, not blocking). Holds that `why` MUST be enforced at the *schema* level (not merely by the moderation prompt), so an empty `why` cannot pass validation. Resolved as C-4.

## Conflicts & Disagreements

- **Variant C reuse (CA-3-symmetric synthesis) vs B (no agent).** Architect/HCD initially favored C for audit symmetry and operator procedural-memory; Ops/R&S favored B for zero cost and zero lifecycle risk. **Resolved** by removing the agent from C (the synthesis step) and keeping the schema structure — a no-agent B-hybrid that delivers C's UX/symmetry surface (role-tagged, capped, one-line-why) at B's cost. Recorded as DEFERRED C-implementation, not rejected design.

## Open Questions

- Is `advisory` the correct *default* trust for all post-council answers, or should a question explicitly authored `blocking-intent` by a role be allowed to park the next cycle? (Council leaned advisory-only default; revisit in dogfood.)
- Should `origin_role` be rendered verbatim or anonymized to reduce role-pressure on the operator? (Leaning verbatim for provenance/auditability.)
- Should the operational cap be 3 uniformly, or scenario-dependent (fatigue varies with session length)? Held at 3 default for now.

## Action Items

1. **`service-contract/index.md`** — add `post_consensus_questions: QuestionItem[]` to §ConsensusVerdict (C-2, C-3, C-4); add `QuestionnaireRecord` schema + `post_council_supplement_ref` and `questionnaire_version` fields to §SessionManifest (C-5, C-8); add `VAL.supplement_scope_breach` / `VAL.supplement_contradiction` codes to error-management.
2. **`protocol-core/index.md`** — document the post-consensus questionnaire as a Phase 5 artifact extension (C-1, C-9); explicitly scope it apart from §Escalation Protocol (non-blocking, advisory).
3. **`operator-ingress/index.md`** — confirm the questionnaire is NOT rendered through the escalation presentation path; define the `council.amend_consensus` reopen verb (C-6).
4. **`draft/index.md` + `session-consolidation-prompt.md`** — add the fallback "Remaining Questions for Operator" section to the Phase 5 / consolidation rendering (fixed template, ≤3 operational / ≤5 hard, role-tagged, one-line why, `[ ]` checklist).
5. **Tooling** — `tools/check_all.py` schema `maxItems` + scope-breach validation hooks (deferred to a dedicated implementation session).

## References

- Session workspace: `sessions/sess-post-council-questionnaire/` (task-brief, review-*, discussion-round-1-*).
- Precedent: sess-pre-council-grill-v2 (CA-3 Hybrid A+), CA-3 contract `protocol-core` §Service Agents.
- Invariants honored: operator-ingress §Escalation Presentation (no LLM paraphrase); project-concept Principle 4 (Iterative evolution).

## Downgraded Critical Findings

— None — (R&S findings upheld at their stated severities.)
