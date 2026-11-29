# Task Brief — Planned Architecture Alignment with project-concept v0.4.0 (WIP plan item 9)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-25

## Task

Audit `docs/en/planned-architecture/` (index.md v0.6.0, layer-0.md, layer-1.md, layer-2.md, decisions/index.md, council-distribution.md) against `docs/en/project-concept/index.md` v0.4.0 — specifically the two Core Principles added in that revision: **Code over instruction** and **Dynamic scenario formation** — and against the current state of the documentation system post 2026-11-19 Documenter reconstruction. Produce a findings-and-proposals changeset for the Documentation Worker.

## Context

- Repository root: /home/pn/projects/council-dev. Authoritative docs: docs/en/. RU mirrors: docs/ru/ (item 10 will cover full-state check; RU sync of touched files may be part of this changeset if proposals land).
- project-concept v0.4.0 Core Principles 5–6: **Code over instruction** (an AI instruction is a draft of a future code function; capabilities verified in operation convert to code) and **Dynamic scenario formation** (no rigid pre-written scenario catalogs; service agents CA-1/CA-2 form the scenario pre-session under operator approval). Both are registered in the glossary (name-only entries, v0.25.0).
- Related ratified history: protocol-core §Capability Lifecycle (`[draft]/[tried]/[code]` statuses, v0.8.0); scenario doc re-thought as fallback artifact (CA-2 forms scenario); 2026-11-19 Documenter reconstruction (trust tiers / policy engine / Operator Ingress service / documenter_service package deleted; spec `docs/en/documenter-service/index.md` now describes a thin approval-loop concept).
- Known baseline noise (NOT for debate): check_all.py unresolved `fallback/index.md` refs (fallback absent in dev workspace by design, AGENTS.md §1.8) and vendor patch drift on translate.sh.
- Governance: Instant operator approval / Maximum simplicity / Commit audit as primary error control (AGENTS.md §1.5); fallback/ and .engine/ frozen; all writes via Documentation Worker after operator step-5 Approve; OP-* acronyms are deprecated in favor of name-only citations (documentation-rules §7.7, sess-principle-identifiers).

## Subject list

- SUBJ-001: **ScenarioLoader / "Scenario Catalog" tension.** index.md diagram and layer-1.md describe `ScenarioLoader` mapping `problem_type` declarations to default role sets and "pre-validates that activated roles exist in the catalog" — vocabulary of a pre-written catalog. project-concept v0.4.0 **Dynamic scenario formation** says rigid catalogs are not used and CA-2 forms the scenario dynamically. layer-1.md ScenarioLoader text also has no service-agent (CA-1/CA-2) hook. Does Layer 1 need to be re-worded to accommodate CA-2-formed (operator-approved) scenarios, keeping a catalog only as optional defaults? Which sentences change, with proposed replacement text?
- SUBJ-002: **Capability Lifecycle / Code over instruction absent from architecture.** The architecture documents the Moderator as deterministic and agents as LLM-backed, but nowhere references the `[draft]/[tried]/[code]` maturity model or **Code over instruction** as the end-state rule. The WIP item 5 closed project-reference with a "link to Code over instruction / Dynamic scenario formation"; should planned-architecture carry a comparable normative link or section, or is project-reference the single linking surface (avoid duplication per Maximum simplicity)?
- SUBJ-003: **Stale Documenter-era vocabulary in planned-architecture.** index.md Supporting Services says "Documenter | Documentation audit and delegated writes | Invoked by the Layer 2 Operator Ingress; LLM-backed writes use a Layer 1 execution port"; layer-2.md §Operator Ingress lists `audit`/`delegate` tools and refers to an "Operator Ingress & Escalation specification"; decisions/index.md lines 19/35/39–42 (ADR-013/015/016/017/019/020) normatively point to deleted machinery (documenter_policy.yml, Tier 2+ interlock, sentinel, documenter_service.core, activation overlay, pre_check gate) and to `docs/en/operator-ingress/` whose content predates the reconstruction. The documenter-service spec (post-reconstruction) describes a thin approval loop with no MCP service, no tiers, no sentinel. Which statements are now *factually wrong* (describe deleted components as current/planned architecture) vs. *history* (ADR records, acceptable as history)? Propose minimal corrective edits; ADR table rows are historical records — decide whether an annotation ("superseded by 2026-11-19 reconstruction") suffices instead of rewriting them.
- SUBJ-004: **Auxiliary Agents vs Service Agents.** layer-1.md §Auxiliary Agents documents the Documentation Worker as first instance; the v0.4.0 model adds Service Agents (CA-1/CA-2, protocol-core §Service Agents) that are distinct (glossary says so explicitly). Is Layer 1 missing a Service Agents module/responsibility line, and does council-distribution.md file classification account for CA artifacts?
- SUBJ-005: **Operational Modes section accuracy.** index.md §Operational Modes says "The code-based Moderator, once implemented, will replace fallback as the default mode for development." Check against fallback being "operational and the working mode" (AGENTS.md §1.5) and the frozen-fallback rule; propose wording fixes only if the sentence is factually misleading, not stylistic.

## Constraints

- Do not propose edits to fallback/, .engine/, draft/, CHANGELOGS/, docs-manifest.yaml (worker-owned / frozen).
- Maximum simplicity: prefer annotation-and-link over rewrites; do not invent new components, services, or tiers.
- Every finding must cite file+line/section evidence and, where a change is proposed, give exact replacement text conforming to documentation-rules (name-only principle citations, glossary terms used verbatim).
- Output format per fallback engine: Summary Position / Key Findings [severity] (subject refs) / Recommendations / Open Questions / Status / Escalation Reason.
- Critical findings require justification naming a concrete failure mode plus subject id.
