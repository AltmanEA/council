# Session Task Brief — sess-v3-debt-sel5

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine/v2.0.0
- **engine:** v2-latest@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-sel5
- **backlog_id:** BLG-sess-v3--5

### Session Goal

Определить план закрытия WIP Debt task #2 / BLG-sess-v3--5 (dead metadata) по развилкам:
объём зачистки; судьба `has_translation` в `docmeta.KNOWN_KEYS`; судьба `description`
мёртвых путей в `rank()` / `discoverable`; маршрутизация находки «problem statement
находки опровергнут кодом». Сессия выбирает план, не пишет код.

### Verified Facts (фактчекинг оркестратора, 2026-12-02)

1. Утверждение находки ложно: в `.agents/skills/selector/runtime/selector_runtime.py`
   нет ни `KNOWN_KEYS`, ни `has_translation`. Находка (ops-engineer, promotion 1/3,
   sess-v3-dogfood-v3) свалила в кучу schema-validator и Selector runtime — паттерн
   «consolidated finding with falsified locus».
2. Реальные локусы мёртвых метаданных:
   - `tools/docmeta.py` KNOWN_KEYS содержит `has_translation`. Validator используется
     `tools/check_all.py` (unknown-key, low) и `tools/gen_manifest.py`. Manifest всё ещё
     отслеживает 12 archived-документов с `has_translation:` во frontmatter (25 файлов
     repo-wide, вкл. `docs/archive/ru-legacy/`). Удаление ключа → ~25 low unknown-key
     findngs на архивах (advisory, never gating).
   - Prose-контракты Selector перечисляют `has_translation` и `description` как поля
     manifest: `.agents/skills/selector/SKILL.md` (2 места), `roles/selector.md`.
     Поле `description` не эмитится `gen_manifest.py` с Spec+Guide миграции — мертво и в
     prose. AGENTS.md §1.7: prose-контракт синхронизируется обязателен.
   - Runtime `rank()`: `description` даёт +3 совпадение и +1 базовый бонус (всегда пусты);
     `discoverable = "yes" if description` → константа `"no"` при том, что `discoverable`
     — поле Layer 1 output-контракта, видимое вызывающему.
   - `tests/test_selector_layer2_runtime.py` пишет опциональные `has_translation` строки
     в fixture-генераторе.
3. Кандидат-развилки решения:
   - F1: объём — одна правка docmeta vs полный комплект (docmeta + SKILL/roles prose +
     rank() + fixture test) vs минимальный (только prose).
   - F2: docmeta `has_translation` — (a) удалить (шум ~25 low на архивах); (b) оставить
     с комментарием «archived-only legacy key»; (c) удалить + exemption-предикат для
     archive-путей; (d) status quo.
   - F3: `description` в rank()/discoverable — (a) удалить мёртвые ветки, discoverable
     вывести из непустых полей (title/id) или приравнять "yes" константой с правкой
     схемы; (b) удалить мёртвые ветки, discoverable оставить константой "no" и
     задокументировать; (c) reintroduce `description` в gen_manifest (против Maximum
     simplicity?); (d) status quo.
   - F4: маршрут находки «locus falsified, underlying smell real» — аннотация
     BLG-sess-v3--5 (sole writer — extraction tool на Phase 5 gate) vs новая находка
     vs поправка WIP-текста (WIP exempt, правится оркестратором).
4. Критерий приёмкиoriginal'а («check_all clean; selector loads manifest») писался под
   опровергнутый scope — подлежит переформулировке.

### Focus Areas
- Какой минимальный комплект правок закрывает фактический дефект (dead metadata + falsified
  prose contract) без нового drift-surface.
- Archive-корпус: платим ли ~25 low findings за чистоту схемы, или legacy-ключ — часть
  contract для архивов (см. прецедент wal-vs-guard task #4: exemption vs annotation).
- discoverable: контрактное поле, ставшее константой — honesty-framing vs redesign.
- Процессуальная развилка: что делает система с находкой, чей locus проверкой опровергнут.

### Questionnaire per Role

**Architect:**
- Q1: docmeta.KNOWN_KEYS — единый schema-validator для живого и archived корпусов.
  Где должен жить «legacy-ключ архивов»: в KNOWN_KEYS с комментарием, в exemption-
  предикате, или архивы вообще выводятся из-под unknown-key проверки?
- Q2: `discoverable` в Layer 1 контракте — переопределение источника (без смены формы
  схемы) допустимо или схема требует версии?

**Reliability & Security Specialist:**
- Q1: Constant "no" discoverable — false signal вызывающему. Какой failure mode
  хуже: ложное «документ недостижим» или ложное «достигается»? Что честнее как дефолт?
- Q2: Удалив `has_translation` из KNOWN_KEYS, мы делаем будущий случайный возврат поля
    в архиве находкой. Нужен ли guard, или advisory-аудит достаточен?

**Human-Centric Designer:**
- Q1: Оператор solo, перегружен intake (BLG-sess-v3--1). Какой из четырёх комплектов
  правок минимизирует будущие касания (один commit vs серия)?
- Q2: Находка с опровергнутым locus — как её закрыть, чтобы читатель backlog не унаследовал
  ложную карту системы?

**Operations Engineer:**
- Q1: ~25 low unknown-key на архивах — это шум в приёмке «check_all clean»? Сколько
  окон стоит exemption-предикат vs аннотация «expected findings»?
- Q2: Переформулировка acceptance criterion — в WIP (оркестратор) или как amended brief
  этой сессии?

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

- **analyzer_enabled:** false (advisory analyzer опущен, операторский lightweight-протокол)
- **enable_clarification_pass:** true

### Task Complexity Assessment

**Classification:** Moderate

Rationale: развилки плана закрытия одной debt-задачи; чтение нескольких файлов, без нового
компонента, обратимо.

### Analyzer Artifacts

- CA-3 signals вместо analyzer: см. ca3-clarify.jsonl

### Extended Role List

- (базовый ростер Core: Architect, Reliability & Security Specialist, Human-Centric Designer)
- `Operations Engineer` (extended): экономика правок и окон — прямо релевантен.

---

### Subject List
- `SUBJ-001`: объём зачистки (какие локусы правим в закрытии задачи)
- `SUBJ-002`: судьба `has_translation` в `docmeta.KNOWN_KEYS` vs archived-корпус
- `SUBJ-003`: судьба `description`-мертвых путей в `rank()` и контрактного `discoverable`
- `SUBJ-004`: маршрут находки с опровергнутым locus (backlog/WIP-аннотации)

### Additional Context / Constraints
- Режим: Mode A dev-engine, движок `.engine/v2-latest/` (v2.0.0@0229e50, engine-sync OK).
  `draft/` — не объект правки; правки между сессиями — обычные коммиты.
- Сессия lightweight (signal-gathering + один раунд + consensus), оператор решает развилки.
- Ключевые файлы: `tools/docmeta.py`, `tools/gen_manifest.py`, `tools/check_all.py`,
  `.agents/skills/selector/runtime/selector_runtime.py`, `.agents/skills/selector/SKILL.md`,
  `.agents/skills/selector/roles/selector.md`, `tests/test_selector_layer2_runtime.py`,
  `backlog/project-backlog.md`, `WIP.md`.
- Maximum simplicity; commit audit as primary error control; prose-контракты binding (§1.7).

---

## Brief v2 (CA-3 amendment, operator answers merged, brief_version=2)

- **Q1 → (c):** удалить `has_translation` из `docmeta.KNOWN_KEYS` + exemption-предикат
  для archive-путей (`docs/archive/`, `docs/spec/archive/`) в unknown-key проверке.
- **Q2 → (a):** удалить мёртвые `description`-ветки в `rank()`; `discoverable` выводить
  из реального свойства записи манифеста (путь резолвится / title непустой).
- **Q3 → (a):** один атомарный коммит — полный комплект (prose + docmeta + runtime +
  fixture + tools/README prose-sync, §1.7).
- **Q4 → (b):** BLG-sess-v3--5 → resolved с аннотацией «primary locus falsified» +
  новая запись через Phase 5 gate на фактический scope.
- **Q5:** критерий приёмки переформулирован оркестратором в WIP.md под фактическийChangeset.
