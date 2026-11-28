# Session Task Brief — Fix #2: Silent Routing Failure Class (BLG-sess-doc-6)

> **purpose:** исправление находки #2 fix-плана серии догфуд (BLG-sess-doc-6, critical,
> оператор APPROVE в run 3): класс тихих сбоев маршрутизации не отслеживается.

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-6

### Session Goal
Закрыть класс тихих сбоев маршрутизации (run 3, F1/SUBJ-001+SUBJ-003, severity
critical, оператор APPROVE 2026-11-28, BLG-sess-doc-6): добавить в `tools/`
детектор «manifest ↔ frontmatter ↔ файл» расхождений и устаревания, работающий в
режиме **verify-and-signal** (advisory, никогда не блокирует — принцип
commit-audit-as-error-control). Реализацию landed через Документатора + коммит;
здесь — дизайн + changeset proposal.

### Background (verified at pin, 2026-11-28)
- Манифест (`docs-manifest.yaml`, 445 строк) — единственный генерируемый индекс;
 sole writer — `tools/gen_manifest.py`. Его `--check` уже делает byte-compare
  сгенерированного текста с файлом на диске (exit 0/1/2), т.е. ловит DRIFT ГЕНЕРАЦИИ
  (манифест не перегенерирован). Он НЕ ловит тихий сбой: агент читает манифест,
  запись указывает на документ, чей источник (frontmatter) изменился/бит, и агент
  об этом не узнаёт.
- `check_all.py` (1907 строк, 1907 строк, advisory) имеет группы: line-count,
  changelog, cross-ref, manifest-parity, naming, schema, link-integrity,
  vendor-integrity, backlog-schema, guide-stale. `manifest-parity` (rule 6) сверяет
  presence/паритет записей, но НЕ сверяет хеш/свежесть источника каждой записи.
  `guide-stale` — единственный «сигнал устаревания», advisory low.
- Selector (`docs/spec/selector/index.md` L33–34, L81) требует pre-call/read-time
  `sha256` манифеста для auditability и gap-отчёт (`error_kind`), но в fallback
  subagent-форме SHA-256 не может быть машино-принудительным (policy-level).
- Прецедент fix #1 (`sess-fix-ca3-trace-schema`): consumer (код-Модератор) не
  существует → claim-vs-truth де-кламят, а не реализуют, под consumer-gating;
  Maximum simplicity; advisory forever.

### Focus Areas
- [ ] Граница класса: что именно считается «тихим сбоем маршрутизации» для ЭТОЙ
      находки vs уже покрытое (`gen_manifest --check` = drift генерации; ghost
      cross-links = BLG-sess-doc-4). Гипотеза ядра: отсутствие per-entry hash источника
      + отсутствия сигнала устаревания в записях манифеста.
- [ ] Граница с отложенным F3/BLG-sess-doc-8 (DEFER оператора): волна обогащения
      манифеста (`summary` + `content_hash` + `guide_ref`) отложена. Механический
      `content_hash` — часть пакета F3. Фикс F1 должен дать hash-проверку ИСТОЧНИКА
      записи, НЕ вводя отложенные смысловые поля. Нужен вариант, не нарушающий DEFER.
- [ ] Форма сигнала: where/how advisory surfaces (строка в `check_all.py`; хук
      `gen_manifest.py --check`; отдельный advisory-режим). NEVER gating; exit
      codes 0/1/2 остаются информационными.
- [ ] Что в записях манифеста: нужен ли хеш-филд в схеме манифеста, или хеш
      считается на лету при проверке и НЕ хранится (не меняя схему/sole-writer
      контракт). Связь с `manifest_schema_version` (отложен Q2 оператора).
- [ ] Просят ли живые спеки правок: documentation-rules §2.2 (контрактsole-writer /
      содержимое манифеста), claim Selector о sha256, tools/README prose-контракт.
- [ ] Forward-port: что-то из этого в v1 (`../council`)? gen_manifest/check_all
      есть в v1? premise-shift?

### Subject List
- `SUBJ-001`: определение границы тихого сбоя маршрутизации, покрываемое фиксом, vs
  уже покрытое существующими инструментами и отдельными находками
- `SUBJ-002`: механизм детекции — где живёт хеш источника, меняется ли схема манифеста,
  как это не конфликтует с DEFER F3/BLG-sess-doc-8 и `manifest_schema_version`
- `SUBJ-003`: форма и носитель verify-and-signal сигнала при нерушимом never-gating;
  exit-code семантика; где это читает агент (проза AGENTS.md vs инструмент)
- `SUBJ-004`: синхронизация prose-контрактов и затронутых живых спеков
  (documentation-rules §2.2, claim Selector о sha256, tools/README)
- `SUBJ-005`: forward-port / versioning path (draft+tools+docs/spec only vs v1 hotfix)

### Additional Context / Constraints
- Conducted by the v1 engine (dev-engine, Mode A): `draft/` — объект обсуждения,
  не протокол. Engine materialized: `.engine/ab9ae1f` (engine-sync OK).
- Сессия = дизайн + changeset proposal; фактическая правка живых спеков идёт через
  операторское step-(5) approve и Документатора (§2 write rule), один атомарный коммит.
- Правки `tools/` — это implementation files (AGENTS.md §1.6), вне Документатора, но
  prose-контракты (`tools/README.md`) обязаны синхронизироваться в том же changeset (§1.7).
- Operator directive (run 1, authoritative): оператор-facing блоки — по-русски, с
  сущностью.
- Subagents launch via `general` agent; `force-subagent-model` plugin pins модель.
- Never-gating — операторский принцип (commit-audit-as-error-control). Никаких
  блокирующих гейтов/хуков, отклоняющих коммит или обрывающих чтение.

### Pre-Phase 0 fields
- **analyzer_enabled:** `true` (complex task)
- **enable_clarification_pass:** `true`

### Brief Amendments (CA-3, operator answers 2026-11-28 — authoritative)
- **Q1 (граница класса): A** — детектор ловит ТОЛЬКО расхождение «запись манифеста ↔
  фактический frontmatter/файл источника» (version/status/title drift, ghost-path),
  считаемое на лету. Drift генерации покрыт `gen_manifest.py --check`; битые
  cross-links — BLG-sess-doc-4 (отдельная находка, сюда не входит).
- **Q2 (схема манифеста): A** — схема манифеста НЕ меняется; хеш источника
  вычисляется на лету при проверке и НЕ хранится в записях. DEFER F3
  (BLG-sess-doc-8) и `manifest_schema_version` не затронуты. → Data Modeler не
  требуется; ростер = Core-4.
- **Q3 (форма сигнала): A** — единственный код-дом: новый advisory-режим/флаг
  внутри `check_all.py` (exit 0/1/2 информационные, never-gating).
- **Q4 (спеки): A** — синхронизация затронутых живых спеков (documentation-rules
  §2.2, claim Selector о sha256) + `tools/README.md` prose-контракт в одном
  changeset (§1.7).
- **Q5 (forward-port): A** — draft+tools+docs/spec только; `premise-shift: none`
  (прецедент fix #1).
- `brief_version: 2` · `pre_phase_0: {state: complete, analyzer: accepted (extended
  0, Core-4 roster), clari_pass: complete, answers_merged: 5, dismissed: 0}` → Phase 1.
