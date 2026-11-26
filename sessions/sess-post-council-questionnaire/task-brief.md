# Session Task Brief — Post-Council Operator Questionnaire (V2): Implementation Selection

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-26
session-id: sess-post-council-questionnaire
analyzer_enabled: false  # meta-task: protocol/process design; Core roster only

## Session Goal

Select the optimal implementation method for the **Post-Council Operator Questionnaire** — a compact list of remaining questions delivered to the human developer *after* the Council reaches consensus/conditional, with no embedded "pros/cons" argumentation. The decision is focused on *how* to implement it, not *whether*.

## Mandatory Constraints (from the idea author / operator)

1. **Implementation is decided.** The Council is NOT deciding if the post-council questionnaire is needed — only WHICH implementation variant to use. Treat "we need a compact post-council question delivery to the operator" as a fixed premise.
2. **Part of v2 architecture changes.** This is a v2 architectural change. Current invariants are candidates for revision where they block a better design.
3. **Core problem being solved.** Existing `information-gap` escalations require an "exact statement of facts" (`protocol-core` §Escalation Reasons). The delivery *format* is the weakness: agents/systems tend to emit verbose explanations. We need a mechanism that guarantees a compact, non-argumentative question list at the post-consensus boundary.

## Task Under Discussion

**Idea 2: Post-Council Survey of the human developer.**
After a Council session, emit a compact list of remaining questions, without "pros/cons" explanation.

### Variants under evaluation

- **Variant A — Escalation Reformatter (Layer 2 service agent CA-4 / "Escalation Formatter")**
  - A service agent takes `information-gap` entries from `EscalationRecord` and rewrites them into a fixed compact format: `Q1: [what is missing]? Options: [A/B]. Answer: ____`.
  - *Claimed pro:* fast to build; operator answers quickly.
  - *Claimed con:* context-loss risk — if the operator does not understand why a question matters, the answer may be wrong.

- **Variant B — Post-Council Questionnaire (new artifact section)** *(idea author's recommendation)*
  - Even under `consensus`/`conditional`, the Consensus Document may retain `open_questions`. Add a **"Remaining Questions for Operator"** section to the Consensus Document:
    ```
    ## Remaining Questions for Operator
    - [ ] Q1 (Architect): [concrete question, no justification]
    - [ ] Q2 (Security): [concrete question]
    ```
  - The operator answers via the standard interface; answers are written to a Consensus Document Supplement.
  - *Claimed pro:* matches Principle 4 (Iterative evolution); no new phase — just a Phase 5 artifact extension.
  - *Claimed con:* requires updating `ConsensusVerdict` / Consensus Document schema in `service-contract`.

- **Variant C — Reuse CA-3 synthesis machinery** *(exploratory)*
  - Mirror the Pre-Council Grill Hybrid A+ (CA-3 Task Clarifier): roles emit ≤2 single-pass concerns; a synthesizer dedupes into a ≤5-question list tagged with `origin_role`; answers recorded as a supplement.
  - *Pro:* reuses an already-designed, already-constrained pattern (`protocol-core` §Service Agents CA-3); symmetric with the pre-council side; inherits source-mapping, bounded-input, semantic-fidelity and output-budget constraints already ratified.
  - *Con:* CA-3 is defined as a *pre-Phase 1* pass against the brief; reusing it post-consensus needs a new lifecycle slot and a distinct trace/contract.

## New Context & Constraints (relevant facts already in the repo)

- **CA-3 Task Clarifier already exists** (`protocol-core` §Service Agents, Hybrid A+ from sess-pre-council-grill-v2): role-sourced single-pass concerns → synthesis → ≤5 prioritized questions, each tagged `origin_role`, answers merged as a new `brief_version`. This is the closest existing precedent and a strong candidate for symmetry (Variant C).
- **EscalationRecord** (`service-contract` §EscalationRecord) already carries a *structured* `operator_request` field ("one concrete decision or missing input") plus `positions`, `fallback_strategy`, `timeout_at`, `resolution`. **Escalation Presentation** (`operator-ingress` §Escalation Presentation) already renders a compact, non-LLM-paraphrased projection. Note: the "verbose pros/cons" problem is asserted for post-consensus open questions, which are *not* currently escalations.
- **ConsensusVerdict** (`service-contract`) currently has no `open_questions` / `remaining_questions` field. Role reviews already carry an `open_questions[]` string array (line 85). The Consensus Document already lists "Open Questions" in the consolidation prompt / engine Phase 5 spec — but as free text, not a tracked operator-answer loop.
- **The standard interface** the idea references is the Operator Ingress (`operator-ingress`): stdio JSON-RPC verbs, escalation state machine (`pending → accepted/rejected`), resolution binding via `council.resolve_escalation`.
- **Distinguish two distinct mechanisms** the idea may be conflating: (a) *blocking* escalations (`blocked-escalation`, session parked in `awaiting-operator`) vs (b) *non-blocking* remaining questions that survive a successful consensus. The design must state which one (or both) it serves.

## Focus Areas

- [SUBJ-001]: **Artifact & schema placement** — Where do post-council questions live? A new `Remaining Questions for Operator` section in the Consensus Document (B), a dedicated service agent (A), or a CA-3-symmetric synthesis pass (C)? What schema changes in `service-contract` (`ConsensusVerdict`, review `open_questions`, new `QuestionnaireRecord`?) are required for each?
- [SUBJ-002]: **Compactness enforcement** — What mechanism *guarantees* compact, non-argumentative delivery? A fixed question template/format, an output budget, an LLM rewriter (A), or structural constraints inherited from CA-3 (source-mapping, semantic-fidelity, ≤5 cap)? Where is compactness enforced: synthesis agent, schema, or rendering layer?
- [SUBJ-003]: **Context-loss vs verbosity tradeoff** — Variant A's core con is losing "why this matters." How do we keep a question answerable without reintroducing pros/cons bloat? (e.g., one-line `origin_role` + one-line `why` field vs free justification.) Is a structured single `context` field acceptable under the "no pros/cons" rule?
- [SUBJ-004]: **Answer capture & trust** — How are operator answers recorded and what trust level do they get (precedent: CA-3 answers are a new `brief_version`, trusted at original-brief level)? Do post-council answers open a follow-up session, amend the current Consensus Document, or spawn a Supplement artifact? Are they versioned/hash-chained?
- [SUBJ-005]: **Operational cost & lifecycle** — Token cost, new-agent contract cost, audit-trail complexity, and interaction with `no_consensus_budget` / session lifecycle. Does this need a new session state (e.g. `awaiting-operator` post-resolve), or reuse existing states?
- [SUBJ-006]: **Selection decision** — Final recommendation: Variant A, B, C, or a named hybrid, with mandatory constraints.

## Questionnaire per Role

**Architect:**
- Where does the questionnaire structurally belong — Phase 5 artifact extension (B), a new Layer-2 service agent (A), or a CA-3-symmetric pass (C)? Which keeps the cleanest v2 boundary between the *decision* (Consensus Document) and the *open-question loop*?
- Does introducing post-council questions blur the line between `open_questions` (advisory) and `EscalationRecord` (blocking)? How should the schema separate them?

**Reliability & Security Specialist:**
- If a post-council answer is treated as authoritative, what are the failure modes (contradicting the just-formed consensus, injecting a late scope change, state divergence between Consensus Document and Supplement)? How are answers versioned / provenance-tracked (hash chain, operator_id)?
- Is there a risk that "compact, no justification" questions cause *wrong authoritative answers* (mis-answered questions silently corrupting the record)? What minimal field guards this without reintroducing verbosity?

**Human-Centric Designer:**
- Which delivery is least cognitively burdensome yet still answerable: bare `Q + options + ____` (A), a checkbox list in the Consensus Document (B), or a synthesized ≤5 list tagged by origin role (C)?
- Is a one-line "why it matters" allowed without violating the "no pros/cons" requirement? What is the right format so the operator can answer correctly in one pass?

**Operations Engineer:**
- Compare infrastructure cost: a new CA-4 contract + orchestration (A) vs a Consensus Document schema/template change (B) vs reusing CA-3 machinery with a new lifecycle slot (C).
- Does this introduce a new durable session state or reuse `awaiting-operator`? What is the timeout/fallback story for unanswered post-council questions (if any)?

## Output Limits
Same as standard: 5–7 findings, 3–5 recommendations, 2–3 open questions, ~150 lines.
