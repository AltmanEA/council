# Debt cleanup — baseline triage report

Date: 2026-12-22 · Track: WIP «Debt cleanup — baseline triage and implementation-only batch», item 1
Mode: read-only triage (no docs/, draft/, .engine/ writes; no approvals consumed)
Raw data: `baseline-strict.jsonl` (484 JSON lines, `check_all.py --strict --json`, rc=1, high=0)

## Baseline

| Срез | Count |
|---|---|
| `check_all.py` (default, reported) | 465 |
| `check_all.py --strict` (включая hidden warnings) | **484** |
| high | 0 |

Классы (strict): 360 review-language-compliance · 32 wal-vs-guard · 29 ambiguous-section-reference ·
26 unresolved-reference · 19 engine-link-forbidden-form (warning) · 6 brief-header-mode ·
4 brief-header-alias · 3 guide-stale · 3 exempt-reference · 1 brief-header-pin-form · 1 tools-inventory-drift.

## (a) Implementation-правки — делать сейчас

| # | Finding | Файл | Правка |
|---|---|---|---|
| A1 | `tools-inventory-drift` (medium, 1) | `tools/README.md:30` | Строка `moderator_cli.py` имеет статус `retired`; предикат `check_tools_inventory` пропускает только статусы со словом `archived` («history row … top-level parity n/a»). Строка — ровно history-row (файл удалён D4-решением 2026-12-12, эталон тег `d4-closed-2026-12-12`). Правка: статус `retired → archived`. 1 строка. |

Итого Batch A: **1 finding / 1 строка** — порог implementation-цикла (>20 строк) не превышен, цикл не требуется.

## (a-owned) Operator-owned untracked сессии — НЕ трогать в этом batch

28 из 32 `wal-vs-guard` (medium) сидят в **untracked** каталогах: `sessions/sess-docassist-pilot/` (26 = task-brief.md + task-brief-amended.md ×13 каждый — двойной учёт двух brief'ов одного пилота), `sessions/sess-doc-documenter-adoption/` (1), `sessions/sess-doc-documenter-fundamental/` (1). Это незакоммиченный WIP оператора — неприкосновенен (решение текущего трека). Диспозиция оператору: закрыть brief'ы / дописать starter-ritual пары в wal.jsonl / принять как есть (medium, never-gating). Отдельно: `task-brief-amended.md` удваивает находки на brief — кандидат в backlog как шум предиката `_brief_files_under_sessions` (amended-вариант сканируется наравне с основным).

## (b) Docs-территория — route к Documentation Worker (item 4)

| Класс | Count | Файлы | Характер |
|---|---|---|---|
| `unresolved-reference` (medium) | 10 | `docs/spec/documenter-service/index.md` ×6, `impl-guide.md` ×4 | ссылки §-заголовки на ушедшие в архив цели (operator-ingress/error-management/удалённые семейства) —活 active-документы архивной семьи documenter-service; требует Worker-карты |
| `unresolved-reference` (medium) | 3 | `docs/spec/planned-architecture/decisions/index.md` | §-цитаты истории ADR (вкл. §'Clarification Presentation', добавлена changeset'ом архивации сегодня); класс по дизайну допускает false positives |
| `unresolved-reference` (medium) | 13 | guides (index ×3, version-workflow ×2, architecture-principles, getting-started, operator-workflow, session-scenarios), `glossary/index.md` ×3, `scenario/index.md` | §-ссылки без file-bound |
| `guide-stale` (low, advisory) | 3 | `docs/guide/{operator-workflow,troubleshooting,version-workflow}/index.md` | механическое: `spec_refs` пинят `documentation-rules` 0.16.0, спека 0.16.1 — bump spec_refs.version |

Итого Worker-карта: **29 находок** (≤30 ops — одна карточка помещается).

## (c) Structural noise — accept + annotated deferral (`deferral_expires 2027-03-02`)

| Класс | Count | Обоснование deferral |
|---|---|---|
| `review-language-compliance` (low) | 360 | presence-only scan `sessions/*/review-*.md`, все 360 — исторические review-файлы закрытых сессий; токены легитимны по смыслу (SUBJ 86, AGENTS 36, PASS/FAIL/SKILL/JSON… — глоссирование задним числом = косметика поверх исторических артефактов). Прецедент: 2026-12-03 принято 57 low той же природы. reopen_criteria: новые review-файлы (post-baseline) обязаны глоссировать — enforcement на future, не retroactive. |
| `ambiguous-section-reference` (low) | 29 | rule-4 без file-bound; false-positive class by design, never-gating. Концентрировано в protocol-core ×8, decisions ×7, service-contract ×7. Прецедент 2026-12-03. |
| `exempt-reference` (low) | 3 | canonical identifier в implementation-territory — правило само помечает exempt (AGENTS.md §1.6), informational. |
| `brief-header-mode` (medium) | 6 | исторические v3-sessions c режимом `dev-moderator/v3@…`; режим выведен из `_KNOWN_MODES` D4-решением 2026-12-12 **после** закрытия сессий (2026-12-04..05) — pre-dates класс. Переписывать исторические brief'ы = фальсификация следов. |
| `brief-header-alias` (low) | 4 | исторические v3-sessions с алиасом `v2-latest@…` (2026-12-08..11) — до введения canonical-pin-требования. pre-dates. |
| `brief-header-pin-form` (low) | 1 | `sess-v4-opassistant-rework` `v3-latest@3b7ea06` (2026-12-19) — аналогично; граница применимости правила требует операторского суждения. |
| `wal-vs-guard` (medium) | 4 | исторические закрытые v3 (tracked): `sess-v3-d4-lock-contract` ×3 (2026-12-04, unclosed pre-records closure-контракта F-5/REC-4), `sess-v3-control-procfix` ×1 (нет wal.jsonl, 2026-12-11). Остальные 28 — untracked operator WIP, см. (a-owned). |
| `engine-link-forbidden-form` (warning) | 19 | materialized-деревья `.engine/draft-rehearsal-1/` ×12 и `.engine/3d29792/` ×7 (gitignored scratch, read-only по workspace routing). Формы `../docs/…` — в материализованном fallback-тексте старых пинов; **текущий `draft/index.md` чист** (находок нет) — дефект уже исправлен в источнике. Устранение потребовало бы правки замороженных пинов (запрещено) или регенерации rehearsal-деревьев (исказит rehearsal-доказательства). |

Итого (c): **426 находок** → annotated deferral (прецедент 2026-12-03: reopen_criteria + `deferral_expires 2027-03-02`).

## Итоговый баланс

- (a) implementation сейчас: 1 (tools/README.md, 1 строка) — Batch A без implementation-цикла
- (a-owned) операторский untracked WIP: 28 (wal-vs-guard: docassist-pilot ×26, documenter-adoption ×1, documenter-fundamental ×1) — вне batch, диспозиция оператора
- (b) Worker-карта: 29 (unresolved-reference 26 + guide-stale 3)
- (c) deferral: 426 = 360 review + 29 ambiguous + 3 exempt + 11 brief-header + 4 wal-historical + 19 engine-link (484 − 1 − 28 − 29)
- high = 0 во всех классах; rc baseline = 1

## Аддендум исполнения (2026-12-22, post-triage)

- Batch A: ghost-row `moderator_cli.py` исправлен (`retired→archived`), коммит `c7a7ccc`; re-baseline default-срез 465→464; регресс 773 passed / 27 skipped.
- Worker-карта (approve «Worker-карта residual — guide-stale + ADR-citations, numeric принять (3b)»): guide-stale 3→0 (spec_refs 0.16.0→0.16.1, прецедент `2140387`), ADR-цитат ×2 file-bound к `archive/operator-ingress/index.md` (medium 2→0), numeric 24 low приняты accept-as-convention (3b) → перенесены в (c) deferral.
- **Финальный baseline трека: default-срез 459** (465 → 464 → 459), high 0, manifest parity rc=0, docassist reindex чист (65 docs). Deferral-реестр: 450 находок (426 + 24 numeric) с reopen_criteria/deferral_expires 2027-03-02; вне реестра — 28 (a-owned untracked WIP, диспозиция оператора при коммите сессий).
