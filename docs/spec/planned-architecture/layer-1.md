# Layer 1 — Execution Runtime
<!-- @id: D-BTJHE8SR61 | @version: 0 | @status: draft | @changelog: CHANGELOGS/council-live.md -->

id: planned-architecture-layer-1
Version: 0.2.6
Status: draft
Abstraction: protocol
allow_non_index_paths: true
changelog-path: CHANGELOGS/planned-architecture.changes.md

---

## Purpose
<!-- @id: E-4S71HNZVDJ -->

Execute the Council protocol. Layer 1 combines a deterministic control plane (the Moderator) with non-deterministic execution units (Role Agents and Auxiliary Agents). It is the only layer that calls Layer 0.

## Internal Modules
<!-- @id: E-64QMNPSKKQ -->

| Module | Responsibility | May import |
|--------|----------------|------------|
| `orchestrator/` | Phase state machine, Moderator, consensus and escalation routing | `agents/`, `scenario/`, `persistence/`, Layer 0 |
| `agents/` | Role Agents, Auxiliary Agents, `RoleAgentFactory`, `get_model()` | `scenario/`, Layer 0 parser types |
| `scenario/` | `ScenarioLoader`, scenario validation | Layer 0 validation types |
| `persistence/` | Session manifest, phase files, atomic writes | — |

Import rules:

- `orchestrator/` may import the other modules; `agents/` MUST NOT import `orchestrator/`.
- Only `agents/` may call `get_model()`; `orchestrator/` MUST NOT import it directly.
- Layer 1 MUST NOT import Layer 2.

## Moderator
<!-- @id: E-6CNEQNH6S5 -->

The Moderator is the deterministic control plane inside `orchestrator/`. It aggregates role statuses, joins findings by `subject_id`, evaluates consensus through Layer 0, and routes escalation. It performs no free-text interpretation, holds no decision power, and contains no LLM call. Phase and consensus decisions are deterministic functions of validated role outputs; no model participates in control flow or safety verification.

## RoleAgentFactory
<!-- @id: E-NHW08S3QTX -->

Centralized factory creating role agent instances from validated scenario config.

### Zero silent defaults policy (ADR-002)
<!-- @id: E-11NAZC40H9 -->

Every parameter either specified by caller OR taken from a documented safe value visible in session manifest. No magic defaults. All applied defaults appear in session record under `"configuration_source": "scenario_defaults"` or `"configuration_source": "operator_explicit"`.

| Parameter | Default | Scope |
|-----------|---------|-------|
| temperature | 0.1 | analytical-task reviews |
| top_p | 0.9 | analytical-task reviews |
| frequency_penalty | 0.0 | neutral (explicitly set, never inferred) |

Default whitelist managed centrally in `defaults/policy.yaml`. Expansion requires PR with justification. Reviewed quarterly.

### Contract validation hook
<!-- @id: E-0733GBGECT -->

After creation but before enqueue, verify:

- Role identifier matches known role from `protocol-core/index.md`
- Prompt template contains required sections (perspective, responsibilities, output structure reminder)
- No unauthorized instructions appended beyond role definition and scenario context

### Session manifest traceability
<!-- @id: E-2TYNQNCQXJ -->

Each session record includes `"role_agent_config"` section listing exact parameters used for each active role, traceable back to scenario config → factory resolution → actual agent instantiation.

### No prompt modification rule
<!-- @id: E-5QJK5VAX1Y -->

Factory injects scenario-specific context (task scope, scenario name, pre-phase results) but does NOT modify the role's base prompt template. Prompt customization scoped to emphasis/context injection only — behavioral substitution prohibited.

## Auxiliary Agents
<!-- @id: E-8VYVJ120G7 -->

Auxiliary Agents are non-role LLM workers invoked by the runtime for supporting tasks. The Documentation Worker is the first such instance: it is a reusable harness skill, not an instantiated Layer 1 worker, and Documenter's audit engine runs deterministically under `tools/`. Auxiliary Agents never participate in consensus, never vote, and never advance a phase.

Note: Service Agents (CA-1, CA-2, CA-3) operate at Pre-Phase 0, outside the Layer 1 phase execution pipeline. They produce the **Scenario Preview** artifact that Layer 1 receives as validated input; they are distinct from Auxiliary Agents. See `protocol-core` §Service Agents.

## ScenarioLoader
<!-- @id: E-N99AKZ7QD0 -->

Loads and validates the scenario configuration produced by Pre-Phase 0 service agents (CA-2). Validates that activated roles exist in the `protocol-core` registry before passing to RoleAgentFactory. Falls back to tier-based defaults (Core set) when no CA-2 output is available. Scenario matching is a Layer 1 concern; Layer 2 only passes the task and scenario identifier.

## Model Abstraction
<!-- @id: E-GJ1QZTG5H0 -->

Single entry point `get_model()` abstracts provider details. MVP uses one provider; swapping requires touching only this function. The entry point is owned by `agents/`; `orchestrator/` never imports it. Structured output parser converts LLM responses into validated intermediate representation before passing to Layer 0.

## Phase Control
<!-- @id: E-SMK54XXCZS -->

Only `orchestrator/` advances a phase. Every transition is a deterministic function of validated artifacts. Phase states, guards, escalation routing, and session persistence mechanics are specified in the Execution Runtime & Session Lifecycle specification.

## Migration Path
<!-- @id: E-GAD9X7NV84 -->

If orchestration outgrows Layer 1, extract an Orchestration Core behind Layer 1's public interface (variant B). The layer boundaries and the Layer 0 rule remain unchanged.
