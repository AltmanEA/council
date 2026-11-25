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
10. [x] document state check and planning of further edits (incl. deferred: full reconciliation of `docs/en/operator-ingress/index.md` mixed live/dormant content — per sess-planned-architecture-alignment) — sess-document-state-check 2026-11-25

## Post-alignment edit queue (plan from sess-document-state-check 2026-11-25)

Batches per consensus (doc-group = one operator approval; sub-items pluggable per Doc Worker session). depends-on: none.

1. [ ] Batch: operator-ingress reconciliation — extract dormant ADR-013 Tier 2+ content to `archive/documenter-service/tier2-workflow.md` (id decision at execution); condense live doc ≤200 content lines (§7.3); consolidate duplicated verb tables into one source of truth (Verb | Caller Scope | Owner | Status); machine-readable dormancy via `<!-- DORMANT: rationale -->` comment directives (no frontmatter schema change); then RU mirror sync (EN 1.3.2 / RU 1.3.1 gap)
2. [ ] Batch: cross-ref and audit hygiene — manifest `execution-runtime` references `operator-surface` → `operator-ingress`; `check_all.py` rule-4: `_impl_files()`-resolved refs capped LOW `exempt-reference` + manifest-id resolution for doc→doc links; `check_drift.py` usage line `ERROR:` prefix
3. [ ] Batch: metadata normalization — `project-reference` `Version: 0.5.1-draft` → `0.5.1`; `id:` frontmatter field policy (operator decision pending); normalize offenders after decision
4. [ ] Vendor patch provenance — `python3 tools/record_vendor_patch.py translate-sh-deviation`, update lock file annotation (tooling, no doc approval)
5. [ ] AGENTS.md §1.7 vs `check_parity.py` absence — root-cause via git history; remove listing or schedule tool

## Prose-contract: check_drift --validate-glossary flag missing

CLOSED as obsolete by sess-document-state-check (2026-11-25): `--validate-glossary` is implemented (`check_drift.py` L771/L535); the original finding was based on a stale CLI observation (usage error piped, exit code misread as 0). Contract in `docs/en/translation-project/contract.md` matches implementation.

1. [x] reconcile contract vs CLI (resolved/obsolete — no implementation needed)

## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
