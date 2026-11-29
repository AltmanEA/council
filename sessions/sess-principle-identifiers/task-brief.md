# Task Brief — Principle Identifiers (de-positionsing of Core Principles citations)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-25

## Task

The repository carries two families of principle identifiers with different representative strength:

- **OP-1/OP-2/OP-3** (operator principles, `documenter-service/index.md` §Principles): cited by stable acronym — `via OP-1`, `(OP-2)` — across 4–6 files. Meaning-bound identifiers.
- **Core Principles 1–6** (`project-concept/index.md` §Core Principles): cited **positionally** — "principles 5/6", `Principle 5 (Code over Instruction)`, `project-concept (#core-principles) 6` — in WIP plan, past task-briefs, project-reference (EN+RU), protocol-core (implicit П1.6), cleanup-plan, consensus docs.

This session decides the canonical named-identifier scheme for Core Principles and the remediation of positional citations in live artifacts.

## Why this is a defect, not cosmetics (operator's statement)

1. **Positional fragility.** A list position is not an identifier: inserting or deleting a principle silently shifts numbering and every "principles 5/6" citation becomes false with no error. OP-* has no such risk — OP-2 is bound to meaning, not list position.
2. **Ungovernable by §8 rule 3.** Documentation rules §8 rule 3 requires all domain terms to exist in the glossary; principles 1–6 cannot be "caught" because non-terms have no named form to control — only descriptive phrases every author paraphrases differently.
3. **Citation divergence.** The asymmetry produces exactly the prose-contract divergence class remediated by `sess-doc-consistency-review`: the same principle quoted in different files by number, by name, or by paraphrase.

## Evidence (verified 2026-11-25)

Live positional citations:
- `docs/en/project-reference/index.md` L15: "Under Principle 5 (Code over Instruction, project-concept)"; L71: "project-concept (#core-principles) 6"
- `docs/ru/project-reference/index-RU.md` L15: "Согласно Принципу 5 (Код над инструкцией...)"; L71: same positional "6"
- `docs/en/protocol-core/index.md` L40: "(П1.6)" — an ad-hoc third notation (Cyrillic П + position), no canonical definition anywhere
- `WIP.md` items 1, 5: "principles 5/6"
- Past artifacts: `sessions/sess-doc-consistency-review/task-brief.md` ("Principles 5 \"Code over instruction\", 6 \"Dynamic scenario formation\""), `cleanup-plan-project-reference-review.md`, `consensus-document-project-reference-review.md`, `sess-agents-md-wip-tracker/task-brief.md`

Canonical source (project-concept v0.4.0 §Core Principles, EN authoritative / RU mirror "Основные принципы"):
1. Multi-perspective evaluation
2. Consensus before commitment
3. Escalation capability
4. Iterative evolution
5. Code over instruction
6. Dynamic scenario formation

OP- family convention (reference model): acronym `OP-<n>` bound to meaning; glossary has (or is adding, pending operator approval of sess-glossary-update) dedicated OP-1/OP-2/OP-3 entries; RU uses transliteration convention «ОП-1».
Glossary currently has **zero** entries for any of the six principle names (verified by grep).

## Subject list

- SUBJ-001: Canonical identifier scheme for Core Principles 1–6. Options: (a) acronym per principle (e.g. `CP-1..CP-6` or `П-1..П-6`) defined in project-concept and citable everywhere; (b) name-only citation ("**Code over instruction**"); (c) acronym + name hybrid. Must specify: prefix choice, where identifiers are minted (project-concept heading? glossary entries?), RU form (transliteration like ОП-* or retained Latin), and how the numbering-in-source coexists with meaning-bound IDs.
- SUBJ-002: Citation rules for future documents (prose contract): which notation is required in new text (docs/, draft/, sessions/, WIP.md), whether positional citation is prohibited outright, and where this rule is normative (documentation-rules? glossary? project-concept preamble?). Consider §8 rule 3 enforceability (a named term is a hook `check_all.py` / `enforce_glossary` can match).
- SUBJ-003: Remediation scope for live artifacts: `docs/en+ru/project-reference` L15/L71, `docs/en/protocol-core` L40 (П1.6), `WIP.md` items 1/5. Which are semantic edits (version bumps per documentation-rules) vs mechanical? Do session artifacts (`sessions/*/task-brief.md`, consensus docs, cleanup-plan) get rewritten or are they immutable history? Note past consensus docs record decisions as ratified text — retro-editing history vs leaving stale citations.
- SUBJ-004: Glossary entries for the six principle names: add all six, add only cited ones (5/6), or rely on the SUBJ-001 mechanism alone? Interaction with the pending `sess-glossary-update` (OP-1/OP-2/OP-3 additions approved-pending) — same changeset or separate?

## Context

- Repository root: /home/pn/projects/council-dev (branch v2-dev). Authoritative docs: `docs/en/`; RU mirrors `docs/ru/`. Manifest: `docs-manifest.yaml`.
- Engine: `.engine/ab9ae1f` (v0.6.1 fallback), `check_engine_sync.py`: OK. Mode A dev-engine: draft/ is object of discussion, never the protocol.
- Governance: OP-1/OP-2/OP-3 (AGENTS.md §1.5); all doc writes via Documentation Worker after operator step-5 Approve (in-chat); single-commit invariant per logical update; `fallback/` and `.engine/` frozen; `sessions/` artifacts are operator-maintained, outside Documenter.
- Pending: `sess-glossary-update` (WIP item 8) consensus recorded, awaiting operator Approve — adds OP-1/OP-2/OP-3 glossary entries. Avoid decisions that collide with it; prefer designs that compose with it.
- Baseline noise (NOT for debate): check_all.py findings on `fallback/index.md` unresolved refs and vendor patch drift.

## Output limits

Each role: single structured review per fallback §Output Structure, ≤120 lines. Findings must name subject IDs. Critical findings require concrete failure mode + subject ID.

## Roles

Architect, Reliability & Security Specialist, Human-Centric Designer, Operations Engineer (Core tier, all four active).
