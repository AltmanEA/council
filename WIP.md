# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## Post-alignment edit queue (plan from sess-document-state-check 2026-11-25)

Batches per consensus (doc-group = one operator approval; sub-items pluggable per Doc Worker session). depends-on: none.

1. [ ] Batch: operator-ingress reconciliation — extract dormant ADR-013 Tier 2+ content to `archive/documenter-service/tier2-workflow.md` (id decision at execution); condense live doc ≤200 content lines (§7.3); consolidate duplicated verb tables into one source of truth (Verb | Caller Scope | Owner | Status); machine-readable dormancy via `<!-- DORMANT: rationale -->` comment directives (no frontmatter schema change); then RU mirror sync (EN 1.3.2 / RU 1.3.1 gap)
   - [x] EN reconciliation landed (sess-operator-ingress-reconciliation, EN 1.4.0, archive file + verb-table consolidation + banner dedup + RU staleness note)
   - [ ] RU mirror sync: retranslate operator-ingress to EN 1.4.0 via techdoc-translator (remove staleness note)
2. [ ] Batch: cross-ref and audit hygiene — manifest `execution-runtime` references `operator-surface` → `operator-ingress`; `check_all.py` rule-4: `_impl_files()`-resolved refs capped LOW `exempt-reference` + manifest-id resolution for doc→doc links; `check_drift.py` usage line `ERROR:` prefix
3. [ ] Batch: metadata normalization — `project-reference` `Version: 0.5.1-draft` → `0.5.1`; `id:` frontmatter field policy (operator decision pending); normalize offenders after decision
4. [ ] Vendor patch provenance — `python3 tools/record_vendor_patch.py translate-sh-deviation`, update lock file annotation (tooling, no doc approval)
5. [ ] AGENTS.md §1.7 vs `check_parity.py` absence — root-cause via git history; remove listing or schedule tool

## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
2026-11-25: Prose-contract: check_drift --validate-glossary flag missing (closed as obsolete by sess-document-state-check — `--validate-glossary` is implemented, contract matches CLI)
