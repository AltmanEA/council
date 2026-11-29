# RU Legacy Mirror Tree (retired)

This folder is the retired **1:1 EN↔RU translation mirror** (`docs/ru/`) of the
Council specifications, retired by consensus `sess-doc-redesign-spec-guide`
(2026-11-27). It is **observational history, not a manifest-tracked corpus** and
not authority: the Spec + Guide model replaced it — formal specs under
`docs/spec/` (English) and human guides under `docs/guide/` (Russian, derivative
via `spec_refs`), which are **not** translations of each other
(`documentation-rules` §2.1, §3).

## Provenance

- **Origin:** the whole `docs/ru/` subtree, mechanically mirrored from
  `docs/en/` by the external Translation Project (`techdoc-translator`, ADR-014)
  and the Documentation Worker `create_ru` workflow.
- **Relocated:** 2026-11-27, migration step M2 (commit series under this
  consensus), from `docs/ru/` to `docs/archive/ru-legacy/` via `git mv` (history
  preserved). No date stamp was added (operator decision, C-9).
- **Retired machinery:** the translation engine, `has_translation` manifest
  fields, RU synchronization, and the Phase 4 translation write-gates were
  retired in the same migration. The consumer contract lives at
  `docs/spec/archive/translation-project/`; drift tools live at
  `tools/archive/`; the engine lock at `defaults/archive/translation.lock`.
- **Not migrated:** these files were **not** carried into `docs/guide/`. Guides
  are authored fresh from the specs; where a guide reuses prior RU prose, its
  `spec_refs` pin the governing spec version, not this tree.

## Status of the contents

The mirrors were mid-drift at retirement (several lagged their English
sources; see `documenter/artifacts/translation/STATUS.md`, git-tracked
provenance). They carry no `Status:` guarantee individually and are **not**
held to the live documentation rules (excluded from the audit corpus: they are
outside `docs/spec/` and `docs/guide/`).

## Recovery / reference

Read them only as history of what the Russian renderings said before the
redesign. For authoritative content use `docs/spec/` (English); for human
Russian guidance use `docs/guide/`. Terminology source of truth for Russian is
`docs/spec/glossary/index.md`. Git history (pre-M2 `docs/ru/`) is the recovery
path.
