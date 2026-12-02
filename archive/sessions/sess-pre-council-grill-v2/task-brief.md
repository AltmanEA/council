# Session Task Brief — Pre-Council Grill (V2): Implementation Selection

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-26
session-id: sess-pre-council-grill-v2

## Session Goal

Select the optimal implementation method for the **Pre-Council Grill** (a clarification pass where roles/agents formulate questions for the developer before Phase 1). 
The decision is focused on *how* to implement it, not *whether* to implement it.

## Task Under Discussion

**Idea 1: Прожарка перед консилиумом (Pre-Council Grill)**
Суть: Перед Phase 1 (Task Submission) Роли формулируют уточняющие вопросы для человека-разработчика.

**Implementation Variants:**

- **Variant A — Service Agent CA-3 (Task Clarifier)**
  - After CA-2, add CA-3 which checks task brief completeness via a checklist.
  - Emits 3–5 prioritized questions. Human answers supplement the brief.
  - *Pros:* Clear separation of concerns (Service Agent logic).
  - *Cons:* Requires a new agent prompt/contract and orchestration logic.

- **Variant B — Split Phase 1**
  - Phase 1 is divided: Human submits brief $\to$ Roles perform a "clarification pass" (short paragraph + 1–2 questions) $\to$ Human answers $\to$ Proceed to Phase 2.
  - *Pros:* Questions are highly targeted because they come from the roles themselves, not a generic clarifier.
  - *Cons:* Modifies the canonical five-phase sequence.

- **Variant C — Grill Scenario**
  - Formalize "Grill" as a parameterizable scenario. When `scenario_id: grill` is active, CA-3 is triggered before Phase 1.
  - *Pros:* Reuse of Scenario abstraction.
  - *Cons:* Requires formalizing the scenario catalog and CA-3 implementation.

## New Context & Mandatory Constraints

1. **Implementation is decided:** The Council is NOT deciding if Grill is needed, but WHICH variant to use.
2. **Trust Level:** Human answers provided during the Grill are treated as part of the original task brief. They are a **single trusted source of information**. No quarantine or special trust-level isolation is required.
3. **Architectural Plasticity:** This is v2 development. Current protocol invariants (e.g., "Protocol structure immutability", "Pre-Phase 0 is CA-1/CA-2 only") are NOT blockers. If a variant (like Variant B) requires changing the protocol for the better, it is a valid candidate.

## Focus Areas

- [SUBJ-001]: **Structural Integrity** — Which variant provides the cleanest flow for v2? Does a service agent (A) or a role-based pass (B) integrate better with the future Moderator?
- [SUBJ-002]: **Question Quality** — Does a generic CA-3 (A/C) produce "checklist questions" vs. Role-driven questions (B) that are actually adversarial and high-signal?
- [SUBJ-003]: **User Experience (HCD)** — Which flow feels most natural? Does the human prefer a single "Clarifier" or a "Council of Roles" questioning them?
- [SUBJ-004]: **Operational Cost (Ops)** — Token cost, latency, and audit trail complexity for each variant.
- [SUBJ-005]: **Selection Decision** — Final recommendation: Variant A, B, C, or a hybrid.

## Questionnaire per Role

**Architect:**
- Which variant is most sustainable? Does splitting Phase 1 (B) create a better foundation for v2 than adding another pre-phase agent (A)?

**Reliability & Security Specialist:**
- Since trust is a given, what are the *functional* failure modes? (e.g., contradictions between original brief and answers, loop stalls, or inconsistent expectations between roles).

**Human-Centric Designer:**
- Which interaction model reduces friction for the developer? A specialized clarifier (A) or direct engagement with the roles (B)?

**Operations Engineer:**
- Compare the "infrastructure" cost: implementing a new CA-3 contract (A) vs. modifying the Phase 1 orchestration logic (B) vs. expanding the Scenario catalog (C).

## Output Limits
Same as standard: 5–7 findings, 3–5 recs, ~150 lines.
