# tools/ — детерминированный инструментарий Council

Операционные скрипты и инструменты Council. Канонический инвентарь
инструментов Council (инвентарь документного дома — `tools/README.md`
репозитория `council-docs`). Правила границы — в
`docs/spec/project-boundaries/index.md` §4.

## Инструменты

| Tool | Purpose | Status | Contract |
| --- | --- | --- | --- |
| `check_protocol.py` | Протокольный аудит-движок Council (`boundary:audit-engine`; тонкий фасад над приватным `tools/check_protocol_lib/`). Группы: `backlog-schema` (advisory-валидация `backlog/project-backlog.md`), `engine-links` (advisory warning — запрещённые формы ссылок `../docs/…`/`draft/…` в `draft/` и draft-pinned `.engine/`; замороженный v1 exempt), `tools-inventory` (advisory medium — таблица `tools/README.md` против диска: ghost rows / unlisted executables), `ca3-skipguard` (advisory medium — бриф с `enable_clarification_pass: true` без следа CA-3), `wal-vs-guard` (advisory medium — стартовый ритуал/closure/hash anchor/kickoff-hash), `guarantee-marker` (advisory presence-only — маркеры классов `(PP)`/`(ME)`/`(LS)`), `brief-header` (advisory medium — заголовок происхождения `sessions/<id>/task-brief*.md`), `review-language-compliance` (advisory low — `sessions/*/review-*.md`), `knowledge-parity` (advisory medium/low — `knowledge/*` и `web-queue.md`), `host-boundary` (advisory — пять предикатов над `<root>/.council/`), `backlog-evidence-exists` (advisory low — носители доказательств бэклога). Флаги: `--root`, `--json`, `--severity`, `--rule`, `--strict`. Коды выхода: 0 чисто (молча), 1 находки без high, 2 критическая находка/внутренняя ошибка/неизвестный `--rule` (различаются на выводе `check_protocol: INTERNAL ERROR` / `ERROR:`). Никогда не блокирует. Документные группы (line-count, changelog, cross-ref, manifest-parity, naming, schema, link-integrity, guide-stale, manifest-source-drift, controlled-file-deletion, audit-invariants) владеет документный движок `boundary:document-audit-engine` (`council-docs` `tools/check_docs.py`), доставляемый пином. | operational | `tools/check_protocol.py` (CLI contract) |
| `classify_bump.py` | Read-only diff→bump классификатор («AI proposes — algorithm records»): предлагает `patch`/`minor`/`major` для полного кандидата документа; никогда не пишет документы, changelog-и и манифест — только собственный JSONL-журнал решений `tools/state/classify_log.jsonl`. Переиспользует §-резолвер документного движка (`check_docs._Corpus`) и `gen_manifest.build_entries`; неоднозначность → minor с §7.5 warning; эскалации печатаются в формате §6; `--report` gate: escalation rate > 20% → `classifier requires redesign`, exit 3. Коды выхода: 0 классификация/identical/report-в-пределах-gate, 2 usage/refusal, 3 gate превышен. Тонкий фасад `tools/classify_bump.py` над приватным `tools/classify_bump_lib/`; поведение не изменено. | operational (Stage C) | `tools/classify_bump.py` (CLI contract) |
| `hooks/pre-commit` | Versioned pre-commit hook, запускающий ОБА движка: документный `check_docs.py` и протокольный `check_protocol.py` (warn-only по умолчанию; block-режим — маркер `tools/hooks/block-mode.flag`). Резолвит движки от файла хука (`../check_docs.py`, `../check_protocol.py`), fallback — `<repo-root>/tools/`. Root selection: корень — родитель каталога инструментов; на изолированном хосте (`.council/`) аудит корня хоста, документный движок с `--core-root .council`. Block-режим блокирует при любой критической находке или внутренней ошибке любого движка; warn-режим печатает всё и всегда выходит 0. | operational, warn-only | `tools/hooks/pre-commit` |
| `install-hooks.sh` | One-time setup per clone: sets `core.hooksPath <hooks-dir>` and self-checks. Optional first argument sets the hooks dir (default `tools/hooks`; hosts pass `.council/tools/hooks`). | operational (Stage B) | `tools/install-hooks.sh` |
| `gen_engine.sh` | Materialize the engine: extracts the source subtree of a git ref into `.engine/<version>/` (default source `fallback/`; `--path draft/` extracts the draft subtree for dogfood engines). Version = exact semver-shaped tag, else short commit sha; moving/anchor aliases resolve to the short commit sha and are recorded in `DIST-SOURCE`; prepends the `COUNCIL GENERATED` marker; idempotent; exit 2 on missing arg/unknown ref/ref without source path. | operational (Phase 0) | `tools/gen_engine.sh` (CLI contract) |
| `prune_engines.py` | Deterministic dev-prune of stale materialized engines under `<root>/.engine/` (consensus `sess-v4-docsep` D6 / AI-5): candidates carry a `DIST-SOURCE` record; keeps `--keep-name` names, newest `--keep N`, and tag-named dirs; dry-run by default; `--apply` appends a journal line to `.engine/.prune.log` before deleting; missing `.engine/` → silent exit 0; never gating. Тонкий фасад над `tools/prune_engines_lib/`. | operational (AI-5) | consensus `sess-v4-docsep` D6 |
| `check_engine_sync.py` | Advisory engine-pin consistency check: reads `DIST-SOURCE`, resolves expected commit from git ref (`--ref`). Verdict `engine-sync: OK|MISMATCH|STALE|MISSING`; STALE = generated > 14 days old and commit differs. Always exit 0 (warn-only); exit 2 on usage error. Second advisory line `engine-links:`. Тонкий фасад над `tools/check_engine_sync_lib/`. | operational (Phase 0) | `tools/check_engine_sync.py` (CLI contract) |
| `check_gate_preflight.py` | Blocking gate-workflow pre-flight link check: scans ONLY the materialized pin engine (`--engine-dir`) for §7.9 forbidden forms and unresolvable `docs/spec/…` refs. Single-line verdict `preflight-links:`; exit 0 `OK` / `SKIPPED \| v1 exempt`, exit 1 `BROKEN` / `MISSING`. Тонкий фасад над `tools/check_gate_preflight_lib/`. | operational | `tools/check_gate_preflight.py` (CLI contract + verdict table) |
| `check_forward_port.py` | Forward-port / premise-shift audit CLI: backport-commits on a development branch have `backport-of:` / `premise-shift:` trailers and content parity with source-side fix commits. Always exit 0 for audit findings; exit 2 usage. Тонкий фасад над `tools/check_forward_port_lib/`. | operational | `tools/check_forward_port.py` (CLI contract) |
| `extract_project_findings.py` | Out-of-scope findings channel: parse → validate → dedup → patch project-scope Action Items from a session's `consensus-doc.md` into `backlog/project-backlog.md` (sole-writer tool, C-7). Exit 0 clean, 1 candidates await operator resolution, 2 usage/validation error. Тонкий фасад над `tools/extract_project_findings_lib/`. | operational | consensus `sess-out-of-scope-findings-channel` |
| `sync_docshome.sh` | Reverse pin delivery: materializes the pinned document-home subset (documentation skill + four corpus writer modules + document audit engine `check_docs.py` + shared text helpers `tests_helpers.py` and their `_lib`) from the sibling `council-docs` tag recorded in `dist/bundle.lock` into gitignored workspace paths `tools/` and `.agents/skills/documentation/`. `--check` verifies the pin and the materialized bytes without writing. Env `COUNCIL_DOCS_REPO` (default `../council-docs`). Exit 0 ok / 1 verification or I/O failure / 2 usage. | operational | `tools/sync_docshome.sh` (pin contract: `dist/bundle.lock`) |
| `sync_implhome.sh` | Reverse pin delivery: materializes the pinned implementation-home subset (implementation + decomposition skills, as-is) from the sibling `council-impl` tag recorded in `dist/bundle.lock` into gitignored `.agents/skills/implementation/` and `.agents/skills/decomposition/`. `--check` verifies without writing. Env `COUNCIL_IMPL_REPO` (default `../council-impl`). Exit 0 ok / 1 verification or I/O failure / 2 usage. | operational | `tools/sync_implhome.sh` (pin contract: `dist/bundle.lock`) |
| `collect_telemetry.sh` | Local opt-in diagnostics collector: reads JSONL from stdin, redacts sensitive data, bundles to gzip-tar. Manual, no network, no daemon. | operational | `dist/RUNBOOK.md` §Telemetry |
| `archive/check_drift.py` | **RETIRED 2026-11-27** (Spec+Guide migration): archived under `tools/archive/`. | archived | history only |
| `archive/translation_status.py` | **RETIRED 2026-11-27** (Spec+Guide migration): archived under `tools/archive/`. | archived | history only |
| `archive/sync_translator.sh` | **RETIRED 2026-11-27** (Spec+Guide migration): archived under `tools/archive/`. | archived | history only |

## Moved to the document home (`council-docs`)

The following tools are owned by `council-docs` and delivered into Council's
gitignored `tools/` by the pinned subset (`tools/sync_docshome.sh`,
`dist/bundle.lock` group `council_docs_*`). Their canonical inventory is
`council-docs/tools/README.md`; the rows below keep the Council inventory
advisory disk-true after materialization. The Documenter audit-contract
inventory validator (`check_documenter_audit_contract_inventory.py` +
inventory JSON) is a home-only tool as well; it is not materialized in Council.

| Tool | Status | Owner |
| --- | --- | --- |
| `header_geometry.py` | moved | council-docs (pinned) |
| `docmeta.py` | moved | council-docs (pinned) |
| `gen_manifest.py` | moved | council-docs (pinned) |
| `bump_version.py` | moved | council-docs (pinned) |
| `tests_helpers.py` | moved | council-docs (pinned) |
| `check_docs.py` | moved | council-docs (pinned) |

## Scope and boundaries (canonical inventory)

This tool table is the **single canonical inventory** of Council project
tooling (consensus `sess-fix-tool-inventories`, 2026-11-28; step 2 boundary
refactor, 2027-01-01). `AGENTS.md` §1.7 carries only a non-exhaustive recall
list with a pointer here.

- **In:** operational `tools/*.py` / `tools/*.sh` executables — one table row
  each (home-owned tools are `moved` rows: they appear under `tools/` only as
  pin-delivered, gitignored files).
- **Row, not executable:** `hooks/pre-commit` (warn-only hook) has a table row;
  the `tools/hooks/` directory itself is not a separate inventory item.
- **Not in:** `tools/archive/` — retired tools, history rows in the table are
  exempt from disk parity; `tools/tests/` — fixture area; `tools/state/` —
  tool-written runtime state.
- **Out of scope (project/dev tooling, not inventory):** the repository root
  `tests/` suite, `dist/` packaging scripts, and workspace shell helpers
  outside `tools/`.

The `tools-inventory` advisory group in `tools/check_protocol.py` mechanically
verifies table↔disk parity (ghost rows, unlisted executables) at a medium
severity ceiling — verify-and-signal, never gating.

## Телеметрия

`collect_telemetry.sh` — локальный opt-in сборщик диагностики: читает JSONL
со стандартного входа, редактирует чувствительные поля и упаковывает в
gzip-tar. Работает только вручную, без сети и демона; `.git/` не читается и
не собирается, данные не покидают хост автоматически.
