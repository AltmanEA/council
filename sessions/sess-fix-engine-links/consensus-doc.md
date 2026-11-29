# Consensus Document — Fix #3: Broken Cross-Links in Engine after Spec+Guide Migration

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-4 (связан; граница решена в C-4)
- **session:** sess-fix-engine-links, 2026-11-28
- **roster:** Core 4 (Architect, R&S, HCD, Operations Engineer); analyzer: extended none
- **CA-3:** 5 questions, 5 answers (Q1=A, Q2/Q4/Q5=оркестратор-рекомендации, Q3=v1 не трогать)
- **rounds:** Phase 2 (4 reviews) + Phase 3 (1 discussion round), 4/4 agree, no disagreements

## Decision

Устранить класс битых перекрёстных ссылок в движке (SUBJ-001, critical, третий срабатывающий
класс серии): переписать ссылки в источниках `draft/` на двухканон notation, закрепить
конвенцию одним нормативным разделом, добавить advisory-покрытие обоих точек жизненного
цикла движка. v1 frozen fallback не трогается.

### C-1 (SUBJ-001/002). Канон нотации ссылок в источниках движка
- **Intra-engine ссылки** (между файлами движка) — sibling-форма: просто имя файла
  (`index.md`, `session-complexity-threshold.md`). Работает в обоих контекстах потребления,
  потому что `gen_engine.sh` срезает префикс источника и файлы оказываются рядом.
- **Spec-ссылки** (на документы проекта) — от корня репозитория: `docs/spec/<...>/index.md`.
- **Base-URI = корень репозитория, неявный**: пути `docs/spec/…` сами являются своим base
  (consumer знает корень). Парсинговое `base-uri:` поле в DIST-SOURCE НЕ вводится
  (Maximum simplicity, консенсус раунда 1); максимум — человекочитаемый комментарий в
  DIST-SOURCE-шаблоне `gen_engine.sh`.
- Внешние анкоры `koda-execution-mode.md` (пути в соседние воркспейсы) — осознанные, не канонизируются.

### C-2 (SUBJ-001/002). Правки источников `draft/`
- `draft/index.md`: 5 мест `../docs/protocol-core/index.md` → `docs/spec/protocol-core/index.md`,
  `../docs/glossary/index.md` → `docs/spec/glossary/index.md` (L18, 307, 317, 336, 342);
  `draft/session-task-brief-template.md` (L107) → sibling-форма.
- `draft/session-consolidation-prompt.md` L109, L118: `draft/index.md` → `index.md`.
- `draft/session-task-brief-template.md` L21, L60, L70: `draft/index.md` → `index.md`;
  L81: `draft/session-complexity-threshold.md` → `session-complexity-threshold.md`.
- В каждый материализуемый файл движка — одна pointer-строка blockquote под MODE-аннотацией,
  указывающая на нормативный раздел конвенции (discoverability, позиция HCD; притекает в
  `.engine/` автоматически, zero maintenance).

### C-3 (SUBJ-005). Нормативный дом конвенции
- Новый раздел `docs/spec/documentation-rules` §7.9 «Engine Artifact Link Conventions»
  (единственный нормативный текст; прочие документы только ссылается на него);
  version 0.10.1 → 0.11.0 (minor, аддитивная секция); guide-пины синхронизируются.
- Классификация бампов — `classify_bump.py`; changelog-записи по §7.6.

### C-4 (SUBJ-003). Advisory-покрытие двух точек жизненного цикла
- **check_engine_sync.py:** аддитивный advisory link-check pass (~30 строк): проход-1 по
  материализованному `.engine/<pin>/`, проход-2 по рабочей копии `draft/*.md`; флаги
  битых `../docs/…`/`draft/…`-форм и нерезолвимых sibling-ссылок; exit-код-дисциплина
  сохранена (всегда 0, never-gating); размещается после `gen_engine.sh`, перед открытием окна.
- **check_all.py:** комплементарный forbidden-form advisory паттерн, сканирующий
  engine-исходники: `draft/**/*.md` + материализованные деревья движков, пиннутых на draft
  (по `tag=` из DIST-SOURCE), БЕЗ изменения трёхкорневой границы `_Corpus`
  (`_DOC_ROOTS` не трогается — аудит спеков и аудит операционных артефактов не смешиваются,
  позиция R&S); v1-frozen движок (пин origin/master) исключён из сканирования — Q3/frozen §1.5;
  severity `warning`/`low` (block-хук, грепающий `severity=high`, не задевается).
- **Блокирующий pre-gate валидатор — ВНЕ этого фикса**, остаётся BLG-sess-doc-4
  (решение Q2; gate-размещение по rehearsal-plan.md).

### C-5 (SUBJ-004). Forward-port
- v1 frozen fallback (`../council/`) НЕ трогается (AGENTS.md §1.5 frozen; оператор Q3).
- `premise-shift: none`. Парный hotfix-коммит не требуется.

### C-6. Prose-contract sync (§1.7)
- `tools/README.md`: строки `gen_engine.sh` (неявный base-URI = корень репо; DIST-SOURCE
  комментарий) и `check_engine_sync.py` (advisory link-check pass, exit 0).
- SKILL.md — только если меняется wrapper-контракт (по итогам: нет изменений, vacuous).
- Тесты: негативные фикстуры для обеих новых проверок (битые `../docs/…`, `draft/…`,
  нерезолвимый sibling) + позитивные (sibling-канон резолвится в обоих деревьях).

## Subjects Outcomes
- SUBJ-001 canonical spec-link notation + base-URI — **agreed** (C-1)
- SUBJ-002 sibling-reference form — **agreed** (C-1, C-2)
- SUBJ-003 boundary with BLG-sess-doc-4 — **agreed** (C-4)
- SUBJ-004 v1 forward-port — **agreed** (C-5)
- SUBJ-005 normative home + prose sync — **agreed** (C-3, C-6)

## Role Reservations
- R&S (residual, принят осознанно): окно edit→rebuild остаётся без блокирующей проверки
  до BLG-sess-doc-4; advisory-only в этом окне — принятый риск dogfood-фазы.
- HCD (выполнено в C-2): pointer-строки обязательны, иначе конвенция недостижима глазами
  агента, правящего `draft/index.md`.

## Open Questions
- none

## Action Items
- [ ] Исполнить C-1…C-6 одним атомарным коммитом через Документатора после approve оператора
      (draft/ + tools/ + docs/spec/documentation-rules + guide-пины + README + тесты + CHANGELOGS + манифест).
- [ ] Перематериализовать рабочие `.engine/` копии из перепиненного draft (новые пины;
      `draft-rehearsal-1` остаётся историей).
- scope: task

- [ ] BLG-sess-doc-4 (blocking pre-gate link validation на gate) остаётся открытым в бэклоге.
- scope: task

## Critical Findings Downgraded
- none
