# Architect Review

## Summary Position
Hybrid A+ can be integrated cleanly by placing the clarification pass as an operator-held gate between Pre-Phase 0 step 4 and Phase 1 entry, reusing `brief_version++` as the shared lineage mechanism with the post-council Clarification Round without introducing new state values or artifact naming conventions.

## Key Findings

- [high] SUBJ-002: The Phase State Machine (`execution-runtime`) lacks any transition slot between approved scenario preview and Phase 1 for the operator-held clarification round. Adding `awaiting-operator` as the intermediate state is correct but insufficient — without an explicit state-machine row documenting `Pre-Phase 0 (step 4) → awaiting-operator (clarification pending) → 1` with guard conditions, the fallback orchestrator and future code Moderator will diverge on what constitutes a valid session lifecycle. The `phase_state = awaiting-operator` semantics already exist for escalation; the hybrid grill must either share this value (with contextual disambiguation via `pending_operator_action`) or introduce a lightweight discriminator.

- [medium] SUBJ-001: The CA-3 contract row in `protocol-core` §Service Agents describes behavior at a prose level but lacks a formalized output schema that both the code Moderator and fallback agent can consume identically. The deduplication/prioritization criteria ("semantic fidelity over aggressive compression") are good principles but leave implementation ambiguity: two orchestrators producing different consolidated lists from the same inputs breaks auditability.

- [medium] SUBJ-003: Using `task-brief-amended.md` for the pre-council brief v2 (matching the post-council Clarification Round convention) provides symmetry but creates a collision surface if both passes run in the same session. Since pre-council produces v2 and post-council would increment to v3, using `brief_v2` as an internal label while keeping the file named consistently (`task-brief.md` overwritten + archived prior version under `sessions/<id>/artifacts/brief_v1.md`) avoids filesystem ambiguity.

- [low] SUBJ-004: The fallback Grill procedure's single-pass role signal collection must not become implicit multi-pass discussion — the constraint "roles emit independently, no cross-role deliberation" must be enforced both procedurally (one invocation per role, collect, never re-share during signal phase) and narratively in `draft/index.md`.

- [medium] SUBJ-005: Three documents require synchronized updates for CA-3 awareness: `execution-runtime` (no CA-3 mentioned in state machine text), `planned-architecture/layer-1.md` (§Auxiliary Agents listing only CA-1/CA-2), and `scenario/index.md` §Schema (`enable_clarification_pass` already present — no change needed there, but the Example Scenarios section's "Grill" illustrative example at line 106 references CA-3 correctly). Propagation hygiene means all changes land atomically in one commit.

## Recommendations

- Define the clarification pass as a **guarded pre-1 transition**: after Pre-Phase 0 step 4 approval, the orchestrator transitions to `awaiting-operator` with `pending_operator_action` set to `"CA-3 clarification questions"`. Operator answers arrive → `brief_version++` → write amended brief → resume into Phase 1 (`resume_phase: 1`). Same pattern as escalation resume, but the `escalation_id` field is absent/empty and `phase_state` moves to `resolved` not back to `active`.

- Use a **single brief artifact path** (`task-brief.md`) with atomic overwrite and archive the prior version as `sessions/<session-id>/service-agents/brief-archive/v<N>.md`. This matches `service-contract` §SessionManifest `artifacts` notes for the Clarification Round's `task-brief-amended.md` — keep the canonical name unchanged, document both pass types under the same versioning discipline. Manifest `brief_version` increments on both CA-3 (pre-council) and Clarification Round (post-council) writes; the hash chain ties them together.

- Formalize the CA-3 output schema as a minimal struct in `service-contract`: `Ca3ClarifyRecord { question_id: string, text: string, priority: enum(high|medium|low), origin_role: string }[]` written to `ca3-clarify.jsonl`; this gives both fallback and code paths an identical consumption contract without over-specifying synthesis logic.

- Document fallback mode explicitly: when the orchestrating agent acts as CA-3 under `[draft]` contract, it collects `ca3-signals-<role>.md` files from single-pass subagent invocations, then produces `ca3-clarify.jsonl` and presents ≤5 numbered questions to the operator. One batched Q&A; no second round. Trace goes to `ca-run.jsonl`.

## Open Questions

- Does the `awaiting-operator` shared state work semantically for both escalation contexts and clarification contexts, or should `phase_state` carry an additional discriminator like `clarification-pending` vs `escalation-pending` to avoid confusion in operator projections and audit logs?

- What is the crash/resume semantics for an interrupted clarification pass? If the moderator crashes between synthesizing CA-3 questions and the operator answering, does re-running CA-3 on the same brief produce identical output (non-deterministic LLM risk) or should the synthesis be persisted as a stable artifact before operator presentation?

## Status
concerns

## Escalation Reason
information-gap
