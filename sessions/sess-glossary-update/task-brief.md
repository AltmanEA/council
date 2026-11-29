# Task Brief — Glossary Update (WIP plan item 8)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-25

## Task

Audit `docs/en/glossary/index.md` (v0.24.0) against project documents under `docs/en/` (excluding `archive/`) for controlled-terminology gaps and grammar compliance, per `documentation-rules/index.md` §4 (Glossary Management) and §8 (compliance rule 3: all domain terms exist in glossary). Decide which candidate terms are operator-facing (controlled, must enter the glossary) and which remain tooling-internal (excluded, anchored in their spec). Produce term proposals ready for the Documentation Worker changeset.

## Context

- Repository root: /home/pn/projects/council-dev. Authoritative docs: docs/en/. Glossary: docs/en/glossary/index.md (v0.24.0). RU mirror: docs/ru/glossary/index-RU.md.
- Prior ratified decisions (NOT for reopening): sess-doc-consistency-review SUBJ-005 — Service Agent, Context Collector (CA-1), Task Analyzer (CA-2), Scenario Preview, Locked-Core Invariant already added (v0.24.0); **capability statuses `[draft]/[tried]/[code]` deliberately stay anchored in protocol-core §Capability Lifecycle, no glossary schema change** (that part is closed; only the umbrella term "Capability Lifecycle" itself is open below as SUBJ-001).
- Grammar norm (documentation-rules §4.2, translation-project/contract.md §Glossary Input Format): `**English** (Russian) — definition`; parentheses contain ONLY the Russian equivalent; annotations go after the closing parenthesis.
- Governance: OP-1/OP-2/OP-3 (AGENTS.md §1.5); fallback/ and .engine/ frozen; all writes go through Documentation Worker after operator step-5 Approve.
- Known baseline noise (NOT for debate): check_all.py findings on `fallback/index.md` unresolved refs (fallback absent in dev workspace by design, §1.8) and vendor patch drift.
- Mechanical candidate (NOT for debate, execute in changeset): glossary footer line still reads "Aligned ... Glossary v0.20.0 ... 2026-11-21" while version is 0.24.0 — stale alignment footer must be refreshed.

## Subject list

- SUBJ-001: "Capability Lifecycle" umbrella term. protocol-core §Capability Lifecycle (v0.8.0) defines the lifecycle and statuses; the term is cited by name from 3+ files (glossary's own Service Agent entry says "See also ... §Capability Lifecycle") but has no entry. Given the ratified decision that the *statuses* stay protocol-anchored, does the *term* need a glossary entry (one-line pointer definition) or is the §-reference sufficient?
- SUBJ-002: "Pre-Phase 0" as a standalone term. Used as protocol vocabulary in 6 docs (protocol-core §Pre-Phase 0, scenario, glossary entries inline) but defined only inside other entries and in protocol-core. Candidate definition: the operator-approved service-agent phase before Phase 1 (CA-1/CA-2, scenario formation). Operator-facing?
- SUBJ-003: SessionManifest wire-field terms — `excluded_core_roles`, `operator_approval`, `core_locked`. Used across scenario, service-contract, protocol-core, execution-runtime, layer-0 (6 files). Controlled glossary entries (with RU equivalents for translation control) or tooling-internal wire identifiers exempt from glossary control?
- SUBJ-004: OP-1/OP-2/OP-3 (operator principles) and "Documenter approval circuit". Referenced in 4+ docs as normative shorthand (documenter-service spec, glossary Documenter entry, documentation-rules) but the three principles have no glossary entries. Operator-facing terms? If yes: one entry per principle or one collective entry?
- SUBJ-005: Remaining candidates: "Protocol Defaults" (protocol-core §Protocol Defaults + defaults/policy.yaml), "Scenario Catalog" (scenario §Scenario Catalog, 3 files), "session economy" (protocol-core, 1 file). Which, if any, are controlled terms?

## Constraints

- Do not propose edits to fallback/, .engine/, draft/ (frozen).
- Do not reopen SUBJ-005 (v0.24.0 additions) or ratified D1–D11 decisions from sess-service-contract-review.
- Respect OP-2 (no new machinery; glossary is a flat reference doc, entries are one paragraph each).
- Proposals must cite file+section for every term's usage evidence and give the exact proposed entry text conforming to §4.2 grammar.
- Output format per fallback engine: Summary Position / Key Findings [severity] (subject refs) / Recommendations / Open Questions / Status / Escalation Reason.
- Critical findings require justification naming a concrete failure mode plus subject id.
