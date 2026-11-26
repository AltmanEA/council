# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## Post-alignment edit queue (plan from sess-document-state-check 2026-11-25)

Batches per consensus (doc-group = one operator approval; sub-items pluggable per Doc Worker session). depends-on: none.

1. [x] Batch: operator-ingress reconciliation — extract dormant ADR-013 Tier 2+ content to `archive/documenter-service/tier2-workflow.md` (id decision at execution); condense live doc ≤200 content lines (§7.3); consolidate duplicated verb tables into one source of truth (Verb | Caller Scope | Owner | Status); machine-readable dormancy via `<!-- DORMANT: rationale -->` comment directives (no frontmatter schema change)
   1. [x] EN reconciliation landed (sess-operator-ingress-reconciliation, EN 1.4.0, archive file + verb-table consolidation + banner dedup + RU staleness note)
2. [x] Batch: cross-ref and audit hygiene — manifest `execution-runtime` references `operator-surface` → `operator-ingress`; `check_all.py` rule-4: `_impl_files()`-resolved refs capped LOW `exempt-reference` + manifest-id resolution for doc→doc links; `check_drift.py` usage line `ERROR:` prefix
   1. [x] manifest `operator-surface` → `operator-ingress` (EN 0.5.0 → 0.5.1, RU mirror synced, manifest regenerated)
   2. [x] rule-4 impl-territory cap LOW `exempt-reference` (territory-based per AGENTS.md §1.6/§1.8 — `fallback/` absent in dev workspace; tests + README prose contract synced)
   3. [x] manifest-id resolution for doc→doc links — closed as obsolete: bare kebab-id cross-refs already resolve against `manifest_ids() | core_doc_ids()` (check_all.py rule-4 (c)); `operator-surface`-class doc→doc id drift covered by sub-item 1 + gen_manifest parity
   4. [x] `check_drift.py` usage line `ERROR:` prefix (all three usage-error paths; docstring + README contracts synced)
3. [ ] Batch: metadata normalization — `project-reference` `Version: 0.5.1-draft` → `0.5.1`; `id:` frontmatter field policy (operator decision pending); normalize offenders after decision
   1. [x] `id:` policy resolved (operator decision 2026-11-26): required per §7.2 + `docmeta.REQUIRED_KEYS`; review round-1 premise "most EN docs lack id" falsified (31/31 EN compliant, also at session time per git)
   2. [x] `project-reference` Version `0.5.1-draft` → `0.5.1` (EN + RU, changelog entry, manifest regen); archive docs keep `-draft` (audit-exempt history); no tool change (operator chose minimal)
   3. [x] RU offenders normalized: `decisions/index-RU.md` gained `id: planned-architecture-decisions`, deprecated `Last Modified:` dropped (`Source:` kept — body-level note, EN counterpart carries it); `docs/ru/index.md` exempt (navigation cheat sheet, not a manifest doc or mirror); RU version resync of decisions mirror (0.3.1 vs 0.17.1) remains with RU parity work
4. [x] Vendor patch provenance — `python3 tools/record_vendor_patch.py translate-sh-deviation`, update lock file annotation (tooling, no doc approval)
   1. [x] Landed (2026-11-26): root cause — commit `6a16e8c` edited `translate.sh` directly in-tree (preflight Authorization header + auto-inject `--allow-cloud`) without a recorded patch and left vendor `SHA256SUMS` stale; `record_vendor_patch.py` refused (exit 2: deviation was committed, not working-tree). Legalized via the `a87641c` precedent: artifact patch `documenter/artifacts/translation/patches/translate-sh-deviation.patch` (from `git diff 6a16e8c^ 6a16e8c`), `SHA256SUMS` self-consistent, `# patched:` lock annotation, patches README entry; `vendor-integrity` clean
5. [x] AGENTS.md §1.7 vs `check_parity.py` absence — root-cause via git history; remove listing or schedule tool
   1. [x] Landed (2026-11-26, operator approve: remove listing): root cause — commit `2de4c69` (reconstruction Commit A) re-wrote §1.7 from pre-reconstruction text, re-introducing `check_parity.py` after `19cba34` had displaced it (`phase4-parity` + `gen_manifest --check`) and `4c1ba84` had synced the `documenter-service` inventory; §1.7 missed. Inventory fixed in place (AGENTS.md 3.4.0→3.4.1, trace note); no tool scheduled — coverage complete, `tests/test_check_drift.py` forbids the file's existence

## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
2026-11-25: Prose-contract: check_drift --validate-glossary flag missing (closed as obsolete by sess-document-state-check — `--validate-glossary` is implemented, contract matches CLI)
