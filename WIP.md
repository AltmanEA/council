# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## Translation duty (pending — blocked on translator update)

- Lift §3.3 RU-synchronization suspension (documentation-rules 0.9.0): update `techdoc-translator` upstream (glossary-list-parser + translate.sh fixes), re-vendor via `tools/sync_translator.sh`, remove `# patched:` annotations + patch artifacts, restore ADR-012 conditional-lift regime (docs §3.3 + SKILL.md block), then schedule RU resync: operator-ingress (RU 1.3.1 vs EN 1.4.0), decisions mirror (RU 0.3.1 vs EN 0.17.1), full corpus drift sweep in auto mode.
BLOCKER: upstream `techdoc-translator` release with the recorded fixes (see documenter/artifacts/translation/patches/README.md).

## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
2026-11-25: Prose-contract: check_drift --validate-glossary flag missing (closed as obsolete by sess-document-state-check — `--validate-glossary` is implemented, contract matches CLI)
2026-11-25: Batch: operator-ingress reconciliation (sess-operator-ingress-reconciliation, EN 1.4.0, RU mirror sync deferred)
2026-11-25: Batch: cross-ref and audit hygiene (consensus sess-document-state-check)
2026-11-26: Batch: metadata normalization — `id:` policy resolved (required per §7.2), `project-reference` 0.5.1-draft → 0.5.1, RU offenders normalized
2026-11-26: Vendor patch provenance — `translate-sh-deviation` recorded via a87641c precedent (SHA256SUMS + lock annotation)
2026-11-26: AGENTS.md §1.7 stale `check_parity.py` listing removed (3.4.0→3.4.1, WIP batch 5)
