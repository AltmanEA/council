# Scenarios
<!-- @id: D-AKJV396K7K | @annotation: Scenario model: declarative role-activation configuration — schema, constraints, catalog | @version: 2 | @status: draft | @changelog: applied debt-a2-v2-D-AKJV396K7K -->

id: scenario
Version: 0.6.0
Status: draft
Abstraction: protocol
changelog-path: CHANGELOGS/scenario.changes.md

---

## Overview
<!-- @id: E-89SEKP3MA1 | @annotation: Scenario overview: role-activation surface (drill: replay scenario doc) -->

A **Scenario** defines a set of active Roles and a parameterization of the base five-phase interaction protocol (see `protocol-core/index.md` §Interaction Protocol) for solving problems of a particular kind. It is a declarative recipe, not an execution instance: a Scenario is what gets selected; a Session is what gets created when a Scenario runs against a Task.

Scenarios do not replace or extend the core protocol structure. They select roles, tune parameters, and do not add preparatory pre-phases: Pre-Phase 0 is provided exclusively by the protocol via its service agents — Context Collector (CA-1), Task Analyzer (CA-2), and Task Clarifier (CA-3) (see `protocol-core/index.md` §Service Agents). Scenarios may reference protocol-provided pre-phases and may toggle whether a pre-phase agent runs (e.g. `enable_clarification_pass`), but do not define new ones and never spawn or activate a service agent by themselves. Protocol-level modifications (different phase sequences, different consensus logic) are handled by separate protocol variants, not by scenarios.

The scenario artifact is both a template and a runtime product: CA-2 service agents populate it from task brief fields at Pre-Phase 0, producing a scenario preview that the operator reviews. The catalog serves as the fallback/default; the authoritative scenario for each session is the approved CA-2 output.

---

## Model Hierarchy
<!-- @id: E-JR1AFRSGW6 | @annotation: Second element drill: model hierarchy (drill: heal scenario doc) -->

The conceptual layering is:

| Layer | Concept | Role |
|-------|---------|------|
| Recipe | **Scenario** | Declares roles and parameters; inherits pre-phases from protocol-core (see §Scenario vs Protocol Core) |
| Input | **Task** | User-submitted problem description |
| Execution | **Session** | Concrete run combining a Scenario with a Task |
| Participants | **Roles** | Perspective-driven capacities activated by the Scenario |

A Scenario selects Roles from the available set defined in `protocol-core`. A Scenario parametrizes the base protocol (discussion round limits, subject admission criteria, etc.) but does not alter its phase sequence or consensus logic.

---

## Schema
<!-- @id: E-2GCZMB3Y4B | @annotation: Declarative scenario structure: fields, types, and constraints binding a Council run -->

Each Scenario declaration carries the following fields:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | yes | Human-readable identifier |
| problem_type | string | yes | Free-text description of the problem domain this scenario solves |
| roles | array of role identifiers | yes | Roles to activate; must include all Core-tier roles (Architect, Reliability & Security Specialist, Human-Centric Designer). Additional roles beyond Core are Extended-tier and require explicit task justification recorded in Phase 1. |
| no_consensus_budget | integer | yes | Maximum number of targeted discussion rounds before a `no-consensus` outcome automatically transitions to `blocked-escalation` with `escalation_reason = information-gap`. Budget counts downward from each round in Phase 3; when it reaches zero, Phase 4 evaluates budget as exhausted rather than `no-consensus`. Note: "invalid scenario preview" is a separate error path caused by CA-2 invariant failure and does not use this budget. |
| version | semantic version string | yes | Independent scenario version |
| scenario_id | string | yes | Stable unique identifier for this scenario definition. REQUIRED — every scenario must provide its own identifier matching the catalog entry. Identifiers are kebab-case and must be globally unique across all scenarios. Inferred from the filename when present in the default catalog (`default-council-session.yaml` → `default-council-session`). |
| round_timeout_minutes | integer | no | Default timeout (minutes) for each discussion round. Defaults to `protocol.max_discussion_rounds * 5` when omitted. Used by the runtime to set per-round `timeout_at`. |
| escalation_timeout_minutes | integer | no | Default timeout (minutes) for escalated sessions awaiting operator resolution. Defaults to `defaults/policy.yaml` value (30 min) when omitted. Overrides the policy file when present. |
| enable_clarification_pass | boolean | no | When `true`, the protocol-provided **Task Clarifier** (CA-3) runs at Pre-Phase 0 before Phase 1 (see `protocol-core` §Service Agents, §Pre-Phase 0 step 5). Default `false`. This only *toggles* a protocol pre-phase agent; it never spawns one (see §Overview). Skipped automatically on Simple/meta tasks (session economy). |
| clarification_question_max | integer | no | Hard cap on synthesized questions presented to the operator by CA-3. Default `5`. |
| clarification_concern_max | integer | no | Cap on single-pass concerns each active Role may feed into CA-3. Default `2`. |
| clarification_single_pass | boolean | no | When `true` (default), Roles emit concerns independently in one pass with no cross-role deliberation, preventing the stalling/loop failure mode. |

---

## Constraints
<!-- @id: E-TQW1339N2M | @annotation: Rules a scenario must honor, checked before Phase 1 begins -->

### Non-negotiable Invariants
<!-- @id: E-6F7DEF4R5V | @annotation: The invariants no scenario may relax (locked core roles, consensus rules) -->

1. **Protocol structure immutability.** Scenarios may parameterize the base five-phase protocol but never insert, remove, or reorder phases. The canonical sequence (Task Submission → Individual Review → Discussion Round → Consensus Check → Resolution Formation) is inviolable.

2. **Escalation paths preserved.** No scenario may disable or weaken escalation channels (information gap, irresolvable conflict, risk threshold breach, invalid scenario preview). Note: "invalid scenario preview" returns the task to the operator for resubmission and bypasses standard resolution paths (operator intervention / deferred fallback / partial continuation).

3. **Consensus computation unchanged.** The deterministic consensus rules (agree/concerns/blocked-in-scope/blocked-escalation evaluation) cannot be overridden by scenario configuration.

### Safety Guardrails
<!-- @id: E-FCM69FCZA6 | @annotation: Safety-oriented constraints bounding what a scenario may authorize -->

4. **Core tier inclusion.** All Core-tier roles (Architect, Reliability & Security Specialist, Human-Centric Designer) must be active by default. Omitting any Core role requires `excluded_core_roles` + `operator_approval: true` in SessionManifest. Additional Extended-tier roles may be included only when justified by the task scope.

5. **Fixed catalog at launch.** The catalog provides static fallback declarations for the CA-2 analyzer pipeline. Scenario templates are authored by framework maintainers; dynamic runtime assignment is handled by CA-2 service agents from task brief fields (`protocol-core/index.md` §Service Agents). Operator-authored templates are deferred until a governance model exists.

6. **No composability at MVP.** Scenarios reference other scenarios via a reserved field but cannot compose others at launch. Composition validation semantics will be defined in a later milestone.

---

## Scenario Catalog
<!-- @id: E-TE5VJCTMWK | @annotation: The built-in scenario set and how new scenarios enter the catalog -->

Scenarios are stored in the `scenario/` directory alongside this specification at MVP. The default scenario (`default-council-session.yaml`) is always available regardless of catalog contents. New scenarios must be added to both the catalog table below AND their own YAML file under `scenario/`.

| File | scenario_id | name | problem_type | core_roles | extended_roles | Status |
|------|-------------|------|--------------|------------|----------------|--------|
| `default-council-session.yaml` | `default-council-session` | Default Council Session | General-purpose collaborative design session using Core tier; suitable for broad technical problems without domain-specific pre-phases | Architect, Reliability & Security Specialist, Human-Centric Designer | — | Active (MVP) |

When loaded from the filesystem, `scenario_id` is inferred from the filename (without extension). When specified explicitly in the manifest, it MUST match the catalog entry. Conflicts between catalog definition and YAML content produce a `CONFIG.002` error.

---

## Relationships
<!-- @id: E-W1DVWM3NAC | @annotation: How scenarios relate to Tasks, Sessions, and the role analyzer -->

- **Scenario vs Task:** A Task describes *what* needs solving. A Scenario describes *how* the system approaches that type of problem structurally.
- **Scenario vs Session:** A Scenario is a template/recommendation; a Session is a concrete execution instance with a single Scenario bound to a single Task.
- **Scenario vs Roles:** A Scenario selects Roles from the available set. It does not redefine them or their responsibilities. Prompt customization within a Scenario is scoped to emphasis/context injection, not behavioral substitution.
- **Scenario vs Protocol Core:** A Scenario inherits the base five-phase protocol structure from `protocol-core/index.md` and parameterizes it. New protocol variants would be separate artifacts referenced independently.
- **Scenario vs Role Activation Tiers:** The tier model (Core / Extended) in `protocol-core` (§Role Activation Rules) is the baseline activation mechanism. Dynamic scenario assignment is performed by CA-2 at Pre-Phase 0; tier-based defaults apply only when no analyzer output exists.
- **Scenario vs Layer 0 (Protocol Enforcement):** Scenarios declare intent (roles, parameters); Layer 0 enforces deterministically. Scenario constraints must be expressible as Layer 0 invariants; conversely, all Layer 0 enforcement rules are declared in-scenario.

---

## Example Scenarios (Illustrative)
<!-- @id: E-6SCRNJCTRN | @annotation: Worked illustrative examples; explicitly non-normative -->

These problem-type patterns are proposed as illustrative examples of how CA-2 might classify incoming tasks and what configurations it would recommend. They are NOT part of the initial implementation — the initial implementation consists of documenting the Scenario abstraction itself. Future iterations will populate a curated catalog based on observed usage patterns.

- **Brainstorming** — Multi-perspective ideation session focused on generating options without premature convergence. Likely includes extended discussion rounds.
- **Grill** — Intense adversarial clarification mode. Multi-round questioning to surface hidden assumptions and requirements before formal review begins. Expressed by setting `enable_clarification_pass: true` (CA-3 **Task Clarifier**, see `protocol-core` §Service Agents) alongside higher pre-phase round limits and stricter critical-justification thresholds.
- **Specification Generation** — Transforms a detailed task description into a structured specification. Minimal pre-phases, possibly zero discussion rounds for well-defined inputs.
- **Implementation Planning** — Converts a specification into a step-by-step execution plan. Activates Roles that cover architectural decomposition, operational concerns, and sequencing dependencies.

---

## Compliance Notes
<!-- @id: E-P92F26ASH2 | @annotation: Compliance checks applicable to scenario artifacts -->
- This document complies with the line limit of `boundary:documentation-rules` (≤200 lines excluding metadata and changelog entries).
- This document is a spec; human-facing walkthroughs live in the guide tree (language policy of `boundary:documentation-rules`).
- Version bumps follow the versioning convention of `boundary:documentation-rules`: patch for typos/formatting, minor (X.**Y**.Z) for structural additions, major (**X**.Y.Z) for foundational changes.

