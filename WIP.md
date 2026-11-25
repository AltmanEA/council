# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## Bring docs in line with project-concept v0.4.0

1. [x] project-concept (v0.4.0, **Code over instruction**, **Dynamic scenario formation**)
2. [x] protocol-core (Capability Lifecycle, Service Agents, Pre-Phase 0)
3. [x] scenario (re-thought as fallback; CA-2 forms the scenario)
4. [x] service-contract
5. [x] project-reference (link to **Code over instruction** / **Dynamic scenario formation**)
6. [x] glossary: Service Agent, CA-1, CA-2, Scenario Preview, Locked-Core Invariant
7. [x] RU mirrors of the above
8. [x] glossary update (incl. Framework Principles name-only entries — sess-principle-identifiers merged with sess-glossary-update)
9. [x] planned architecture (planned-architecture) — sess-planned-architecture-alignment: ScenarioLoader CA-2 wording, Service Agents note, Capability Lifecycle/Code over instruction link, post-reconstruction Documenter/Operator Ingress corrections, ADR supersession note
10. [ ] document state check and planning of further edits (incl. deferred: full reconciliation of `docs/en/operator-ingress/index.md` mixed live/dormant content — per sess-planned-architecture-alignment)

## Prose-contract: check_drift --validate-glossary flag missing

Discovered by sess-principle-identifiers (2026-11-25, M4): `docs/en/translation-project/contract.md` L102 documents `tools/check_drift.py --validate-glossary <path>` as the Council-side glossary grammar pre-flight, but `check_drift.py` exposes no such flag (CLI: positional en/ru paths only). Prose-contract divergence per AGENTS.md §1.7 — implement flag or correct the contract in a dedicated session.

1. [ ] reconcile contract vs CLI

## Archived
