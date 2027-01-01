# Planned Architecture
<!-- @id: D-20BFHHFC6V | @annotation: Three-layer architecture map: layer chain, dependency rules, supporting services, distribution and operational modes | @version: 1 | @status: draft | @changelog: applied a1-d-20bfhhfc6v -->

id: planned-architecture
Version: 0.6.2
Status: draft
Abstraction: conceptual
references: [planned-architecture-layer-0, planned-architecture-layer-1, planned-architecture-layer-2, planned-architecture-decisions, council-distribution]
allow_non_index_paths: true
changelog-path: CHANGELOGS/planned-architecture.changes.md

---

## Overview
<!-- @id: E-C6VEGYZSS5 | @annotation: Layer 2/1/0 diagram with downward-only dependencies; Moderator as deterministic control plane inside Layer 1; maturity markers -->

Council uses three core layers plus supporting services. Dependencies point downward only: no layer imports from a layer above it, and supporting services have a restricted call surface. The Moderator is not a separate layer — it is the deterministic control plane inside Layer 1.

```
Layer 2 ─ External Interfaces / Adapters
          MCP stdio transport · input validation · error localization · Operator Ingress
              │ invoke
              ▼
Layer 1 ─ Execution Runtime
          deterministic Moderator · Role Agents · Auxiliary Agents · ScenarioLoader (CA-2 input) · persistence
              │
              ▼
Layer 0 ─ Protocol Enforcement
          deterministic consensus · validation rules

Supporting services (outside the layer chain)
          Documenter · JSON persistence

FALLBACK NOTICE — see §Operational Modes
```

Every architectural element carries a maturity marker (`[draft]` / `[tried]` / `[code]`) per `protocol-core` §Capability Lifecycle; the **Code over instruction** principle governs conversion from prompt-contract to deterministic code.

## Layer Summary
<!-- @id: E-0Q82SMFAX5 | @annotation: Responsibility and determinism profile per layer -->

| Layer | Name | Responsibility | Determinism |
|-------|------|----------------|-------------|
| 2 | External Interfaces / Adapters | Transport, ingress validation, error localization, Operator Ingress | Adapters only; no LLM |
| 1 | Execution Runtime | Phase orchestration, agent instantiation, scenario loading, session persistence | Mixed: deterministic Moderator, non-deterministic agents |
| 0 | Protocol Enforcement | Consensus evaluation, subject validation, status extraction, justification format | Fully deterministic; no LLM |

## Dependency Rules
<!-- @id: E-ESWPZK414B | @annotation: Call/import matrix: no Layer2→0, no upward imports, LLM confined to Layer 1 agents -->

- Layer 2 may call Layer 1. It MUST NOT call Layer 0 directly.
- Layer 1 may call Layer 0. Layer 0 calls nothing above it.
- Layer 1 MUST NOT import Layer 2. Layer 0 MUST NOT import Layer 1 or Layer 2.
- Layer 2 MUST NOT invoke an LLM directly. LLM access is confined to Layer 1 agents through `get_model()`.
- The Moderator is deterministic and lives in Layer 1 (`orchestrator/`). No LLM participates in control flow or safety verification.

## Supporting Services
<!-- @id: E-NRZFEP3S4T | @annotation: Services outside the chain (Documenter, JSON persistence) and their restricted call surface -->

Supporting services sit outside the layer chain. They may call Layer 1 and MUST NOT call Layer 2 or Layer 0 directly.

| Service | Role | Call surface |
|---------|------|--------------|
| Documenter | Documentation audit and delegated writes via the Documentation Worker skill | Invoked by the primary agent through the skill; audit engines `tools/check_docs.py` (document) and `tools/check_protocol.py` (protocol) are read-only and advisory; no MCP interface |
| JSON persistence | Session state store (`sessions/<id>/`) | Used by Layer 1 `persistence/`; local-only, not committed |

## Distribution
<!-- @id: E-34R6PA6QHK | @annotation: Self-contained archive install/update per the council-distribution spec -->

The Council framework is distributed as a self-contained archive via an
installer/updater pair described in `council-distribution.md`. See
`council-distribution` §Architecture Overview for file classification
(core vs. templates), `init`/`overlay` modes, and the update mechanism.

## Operational Modes
<!-- @id: E-AB5NYYK6JZ | @annotation: Fallback mode: frozen working mode replacing the code Moderator until the seven-step switch-over -->

**Fallback mode** is an operational mode that replaces the code-based Moderator before implementation (see `fallback/index.md`). It operates via named subagents launched through this agent harness. Fallback sessions are excluded from `SessionManifest` requirements (see `execution-runtime/index.md` §Namespace Rule) and share only the artifact format with the canonical specification. The code-based Moderator, once implemented through the seven-step switch-over procedure (AGENTS.md §1.8), will replace fallback as the default mode. Fallback is frozen and remains the working mode for development until then.

## Migration Path
<!-- @id: E-TBQZ4249A1 | @annotation: Extract an Orchestration Core behind Layer 1's interface if orchestration outgrows it -->

If orchestration outgrows Layer 1, extract an Orchestration Core behind Layer 1's public interface. The layer boundaries and the Layer 0 rule remain unchanged.

## Enhancements
<!-- @id: E-G9BZ6RAPZP | @annotation: Integrated vs deferred enhancements from Architecture B -->

All six functional enhancements from Architecture B are integrated; none require changes to the layer boundaries. Deferred items — ScenarioLoader catalog, schema migration chain, quick-review classifier, Typer CLI, checkpoint/resume, distributed locking — are listed in the consensus document that produced this revision and will be tracked in the service specifications.

See: `layer-0.md`, `layer-1.md`, `layer-2.md`, `decisions/index.md`, `council-distribution.md`.
