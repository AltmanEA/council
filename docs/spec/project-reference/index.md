# Council Reference (Draft)
<!-- @id: D-EG1Y012QEZ | @annotation: Reference draft: stack choices, role/service-agent context, the three protocol artifacts, roadmap | @version: 1 | @status: draft | @changelog: applied a1-d-eg1y012qez -->
id: project-reference
Version: 0.5.2
Status: draft
Abstraction: reference
changelog-path: CHANGELOGS/project-reference.changes.md

---

## Technical Implementation
<!-- @id: E-5HKQ8D1AS4 | @annotation: Python + LangChain/LangGraph stack choices and the phase-to-component mapping (Moderator, Role Agents, Operator API) -->

**Principle:** whatever is not hard to implement in code is done in code; everything else is delegated to AI. Code provides protocol predictability; AI provides the content of decisions.

**Stack:** Python + LangChain. LangChain provides abstractions over LLM calls, chains, agents, and memory — what is needed to orchestrate a multi-agent system. The Moderator (deterministic consensus/validation) operates independently of LLM layers; agent orchestration uses LangGraph while the core protocol remains pure code. Under **Code over instruction** (`project-concept` §Core Principles), verified capabilities migrate from prompt-contracts to deterministic implementations.

**Architectural decisions:**

• **Orchestration** — LangGraph (LangChain's state graph). Phase by phase, transitions are driven by role statuses. A ready foundation for future parallel execution (Development Phase 2).

• **State** — JSON files in the session directory (`sessions/<id>/`). Each phase is a separate file. No extra complexity: tasks are short-lived and data does not flow between discussions.

• **LLM abstraction** — a single `get_model()` function. One provider at the start (MVP), replacement is trivial when scaling.

Protocol phases → components: Moderator (the StateGraph orchestrator), Role Agents (one instance per role with a prompt and context), Human Operator API (the escalation input entry point).

---

## Project Context
<!-- @id: E-BGME5S8YW6 | @annotation: Role activation tiers (core three, max five) and CA-1/CA-2 service agents populating the scenario before Phase 1 -->

The four roles — Architect, Reliability & Security Specialist, Human-Centric Designer, Operations Engineer — participate according to an activation tier model. Core tier (first three) is active by default; Extended adds additional roles when task scope justifies. Maximum five roles under the sequential protocol; beyond that, parallel review mode must be implemented first.

Pre-Phase 0 — before Phase 1 — two service agents populate the Scenario artifact: CA-1 (Context Collector) gathers authoritative repository sources; CA-2 (Task Analyzer) selects and locks participant roles. A deterministic pre-check validates role composition against the locked-core invariant. Simple tasks (classified Simple per protocol-core (#service-agents)) skip both agents.

---

## Project Artifacts
<!-- @id: E-Y73B0BZBS1 | @annotation: Role Review, Consensus Document and Escalation Record: fixed element sets and mechanical binding constraints -->

The protocol revolves around three artifacts. Each has a fixed set of elements, and all protocol transitions are computed from these elements in code; the exact serialization format (file layout, field naming, schema syntax) is an implementation concern and is not specified here.

**Role Review** — produced by each role in each round; contains summary position, severity-tagged findings, stance, justification (for critical), recommended actions, open questions, and role status. Schema defined in service-contract (#session-manifest).

**Consensus Document** — primary output artifact produced when a task resolves; contains decision, rationale, subject outcomes, reservations, action items, escalation references, and transparency log of downgraded critical findings. Produced per protocol-core (#phase-5).

**Escalation Record** — produced each time the system hands a problem to the operator; contains escalation type (information gap / irresolvable conflict / risk threshold breach / invalid scenario preview), raising role, severity, blocker description, conflicting positions (if applicable), operator request, fallback strategy with timeout, resolution outcome, and resumption phase.

Mechanical constraints bind review elements (blocking requires medium+ severity, blocked-escalation requires stated reason, critical-without-justification downgrades to high); see protocol-core (#interaction-protocol) for enforcement details.

---

## Roadmap
<!-- @id: E-D014R0QYEE | @annotation: Staged growth: Phase 1 minimal four-role protocol, Phase 2 parallel review, Phase N nested sessions -->

Council starts minimal and evolves organically.

Phase 1 — four roles under tier-based activation (Core default, Extended when justified), a sequential protocol, four escalation types.

Phase 2 — expanding the role set via Extended-tier activation, introducing a parallel task-review mode.

Phase N — full support for nested sessions, cross-session dependencies, and automated audit logs.

Council evolves through staged capabilities. Current readiness status for each capability is tracked in protocol-core (#capability-lifecycle).

---

## Cross-References
<!-- @id: E-XAMHNBTKMK | @annotation: Pointer table from reference sections to protocol-core and service-contract anchors -->

- Roles & tier activation → protocol-core (#role-activation-rules)
- Artifact schemas → service-contract (#session-manifest)
- Escalation reasons → protocol-core (#escalation-protocol)
- Capability lifecycle → protocol-core (#capability-lifecycle)
- Dynamic scenarios → **Dynamic scenario formation** (`project-concept` §Core Principles), protocol-core (#scenario-driven-assignment)
