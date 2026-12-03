# Session Task Brief — sess-v3-debt-t7

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-t7

### Session Goal

Выбрать развилку WIP Debt task #7 («Advisory backlog predicates —
`superseded ⇒ superseded_by` + `annotation-date-format`», WIP строка 89):
подтвердить/отменить **defer**-решение из consensus sess-v3-debt-blhg D-4
(«Maximum simplicity: defer until ≥2 successful `superseded` samples exist»).
Определить: отложить дальше (порог ≥2 superseded-образцов) или активировать
advisory-предикаты сейчас. Сессия выбирает план; код исполняется implementation-циклом
после операторского approve.

### Verified Facts (фактчекинг оркестратора, 2026-12-03)

1. **Отложенный триггер — порог ≥2 superseded-образцов.** Дефолт D-4
   (consensus sess-v3-debt-blhg): «defer until ≥2 successful `superseded` samples
   exist». Фактический замер корпуса `backlog/project-backlog.md`: **ровно 1**
   запись со `status: superseded` — `BLG-sess-v3--1` (L115). Порог ещё НЕ достигнут
   (нужен 2-й успешный superseded). Запись `BLG-sess-v3--1` несёт `superseded_by`
   (L117, L127) — корректный образец.
2. **Форматы `annotation:`-дат смешаны.** В корпусе две формы:
   - ISO `YYYY-MM-DD` — англоязычные: `deferred 2026-12-02`, `resolved 2026-12-01`,
     `superseded 2026-12-02` (BLG-sess-v3--1, --4, sel-1/2/3, swi-3).
   - Русская длинная форма `D месяц YYYY г.` — `2 декабря 2026 г.` (BLG-sess-v3--5,
     L285). Предикат `annotation-date-format` (warn-low, ISO-only) **флагнул бы**
     русскую форму как не-ISO → риск false-positive на корректных русскоязычных
     записях (принцип двуязычия корпуса, AGENTS.md §language policy guides=RU).
3. **`check_all.py --rule backlog-schema`** — текущий замер **чисто (0 findings)**.
   Валидирует: status/severity enum, required fields (summary, origin,
   related_subjects, severity, impact, status, justification_hash), hash-format
   (`justification_hash: sha256:<64hex>`, `_HASH_RE` L768). НЕ проверяет:
   присутствие `superseded_by` при `superseded`, и формат дат в `annotation`.
4. **Название предикатов (Scope, WIP l.91):** advisory `backlog-schema` sub-predicates —
   `superseded ⇒ superseded_by present` (medium, never-gating) +
   `annotation-date-format` (warn-low, ISO `YYYY-MM-DD`).
5. **Прецеденты:** stub-then-activate (`guarantee-marker`, BLG-sess-sel-1); frozen-set
   `_KNOWN_PIN_ALIASES` (brief-header); governance = orchestrator bullet-edit
   (precedent d1d467e, extract tool append-only). OP-1 (execution только после approve),
   OP-3 (commit audit / revert), Maximum simplicity.
6. **Приёмка (WIP l.92):** `check_all.py --rule backlog-schema` флагует любой
   `superseded` без `superseded_by` и `annotation` с не-ISO датой; текущий корпус
   (`BLG-sess-v3--1` superseded WITH superseded_by) остаётся чистым; tools/README
   §Rule coverage строка — в том же коммите (§1.7 prose-contract).

### Focus Areas
- Настал ли порог отсрочки? Раз в корпусе 1 superseded-образец — корректно ли
 defer дальше, или порог ≥2 никогда не наступит сам (нет драйвера создать 2-й)?
- Активация предикатов сейчас vs defer: где порог Maximum simplicity (AGENTS.md)?
  Реальный риск unguarded-surface (superseded-без-provenance) vs стоимость 2 sub-predicates.
- Двуязычие дат: должен ли `annotation-date-format` принимать русскую длинную форму
  (`D месяц YYYY г.`) как валидную, или флагить её? (иначе false-positive на
  BLG-sess-v3--5 = ложная находка о корректной записи).
- Форма активации: stub-then-activate vs immediate-activate (прецедент guarantee-marker
  vs живой 1-образец). Нужны ли оба предиката в одном коммите или раздельно.
- Acceptance invariant: как гарантировать «текущий корпус остаётся чистым» при
  двуязычных датах (тест-фикстуры на обе формы).

### Questionnaire per Role

**Architect:**
- Q1: Порог «≥2 superseded-образца» — измеримое состояние или self-referential deadlock
  (нет драйвера создать 2-й, пока предикат не активен)? Корректна ли отсрочка?
- Q2: Два sub-predicates в одном advisory rule group `backlog-schema` vs отдельная
  группа — coupling/observability (per-rule `--rule` filtering)?

**Reliability & Security Specialist:**
- Q1: Реальный failure-mode от `superseded`-без-`superseded_by` (phantom supersession,
  потеря provenance)? Обоснован ли medium-ceiling или хватит warn-low?
- Q2: `annotation-date-format` warn-low: риск, что false-positive на русских датах
  «размоет» сигнал (alert fatigue)? Нужен ли whitelist рус. формата, чтобы предупреждать
  только реально битые даты?

**Human-Centric Designer:**
- Q1: Когнитивная нагрузка на оператора-читателя: активировать сейчас (2 предиката
  в stdout) vs defer (0). Что читает оператор как «шум» vs «сигнал»?
- Q2: Двуязычие: оператор RU-корпус — будет ли ISO-only-предикат читаться как
  «система ругается на правильные записи»? Доверие к audit-контуру.

**Operations Engineer:**
- Q1: Стоимость: 2 sub-predicates + frozen-set месяцев + тесты на обе языковые формы
  vs порог Maximum simplicity для advisory never-gating. Активировать/отложить?
- Q2: Маршрут кода: implementation-skill цикл (трипвайр) vs inline. Нужен ли новый
  трипвайр/BLG при активации или задача уже зарегистрирована (WIP #7 = carrier)?

### Output Limits
- Maximum findings per role: **5**
- Maximum recommendations per role: **3**
- Maximum open questions per role: **2**
- Total output: **~120 lines** — shorter is acceptable.

### Expected Discussion Rounds
- **1 round** (до 2 при необходимости)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** false (advisory analyzer опущен, операторский lightweight-протокол,
  прецедент sess-v3-debt-sel5 / sess-v3-debt-tests / sess-v3-debt-wal4 / sess-v3-debt-blhg / sess-v3-debt-xref)
- **enable_clarification_pass:** true
- **ca3_skipped:** true
- **ca3_skip_reason:** operator (лёгкий протокол; уточнения через Post-Council Clarifications)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: развилка defer/activate для двух advisory sub-predicates в существующем
rule group; чтение backlog + check_all.py, без нового компонента; код — малый
(2 предиката + frozen-set месяцев + тесты), полностью обратим (revert / rule-off).

### Analyzer Artifacts

- Analyzer опущен (см. Analyzer Settings); сигналы CA-3 не собирались (skip documented).

### Extended Role List

- Operations Engineer (стоимость приёмки advisory-предиката, маршрут implementation-цикла;
  прецедент долг-сессий #1–#6)

### Subjects

- `SUBJ-001`: развилка defer-vs-activate (порог ≥2 superseded-образцов: наступил ли /
  наступит ли сам) — центральная развилка строки 89
- `SUBJ-002`: предикат `superseded ⇒ superseded_by present` (ceiling medium vs warn-low,
  реальный failure-mode)
- `SUBJ-003`: предикат `annotation-date-format` + обработка двуязычия (ISO + русская
  длинная форма) — риск false-positive на RU-корпусе
- `SUBJ-004`: форма активации (stub-then-activate vs immediate), объём changeset'а
  (check_all.py + README + тесты), маршрут (implementation-цикл vs inline), приёмка
