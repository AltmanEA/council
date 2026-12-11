# Consensus Document — Implementation of Pre-Council Grill (V2)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session-id: sess-pre-council-grill-v2
date: 2026-11-26
status: resolved

## Decision and Rationale

The Council has decided to implement the **Hybrid Variant A+** for the Pre-Council Grill. 

This variant is selected because it successfully synthesizes the adversarial signal quality of role-driven questioning (Variant B) with the operational efficiency and user experience of a specialized service agent (Variant A), without violating the architectural goals of v2.

**The logic flow is defined as follows:**
1. **Pre-Phase 0 (Analysis):** CA-1 and CA-2 run as usual.
2. **Role-Sourced Signal (Phase 1a):** Activated roles each provide 1–2 high-signal concerns/questions based on the task brief. This is a **single-pass** step; no cross-role deliberation occurs here to avoid stalling.
3. **Synthesis (CA-3):** A new service agent, **CA-3 (Task Clarifier)**, ingests these role-specific concerns, deduplicates them, and synthesizes a single, prioritized list of questions.
4. **Human Interaction:** The operator receives one consolidated list (max 5 questions). Answers are provided.
5. **Brief Evolution:** Answers are incorporated into the task brief, creating a versioned artifact (`brief_v1` $\to$ `brief_v2`).
6. **Phase 1 Entry:** Roles proceed to Individual Review using the updated brief.

## Mandatory Implementation Constraints

To ensure reliability, security, and UX, the following constraints are non-negotiable:

| Constraint | Source | Detail |
|-----------|---------|--------|
| **Single-Pass Signal** | Architect | Roles emit concerns independently; no threaded discussion before CA-3 synthesis. |
| **Bounded Input** | Ops | Each role is capped at ~2 bullet-points of concerns to prevent input bloat. |
| **Source Mapping** | R&S | CA-3 must tag each synthesized question with its origin role (e.g., `[Architect]`). |
| **Semantic Fidelity** | R&S | CA-3 must not merge semantically distinct concerns; prioritize precision over aggressive compression. |
| **Output Budget** | HCD/R&S | Hard cap of **max 5 synthesized questions** presented to the operator. |
| **Brief Versioning** | R&S | Human answers must trigger a formal brief update (`v1` $\to$ `v2`) to prevent state divergence. |

## Rejected Variants

- **Variant A (Pure CA-3):** Rejected due to "generic checklist" risk. Questions would lack the adversarial depth provided by the active roles.
- **Variant B (Split Phase 1):** Rejected due to UX fragmentation ("Panel Interview" fatigue) and higher orchestration complexity for the Moderator.
- **Variant C (Scenario Grill):** Integrated into the hybrid approach. The "Grill" can be a scenario-driven trigger for this process, but the core mechanism is the Hybrid A+ flow.

## Action Items

1. **Define CA-3 Contract:** Draft the `ca-task-clarifier` prompt and trace schema in `docs/en/protocol-core/index.md` §Service Agents.
2. **Update Orchestration Logic:** Plan the transition from CA-2 $\to$ Roles $\to$ CA-3 in the v2 Moderator specification.
3. **Implement Brief Versioning:** Define how the manifest handles `brief_v1` $\to$ `brief_v2` transitions.
