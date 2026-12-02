# Session Task Brief — sess-v3-debt-fix4

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-fix4
- **backlog_id:** BLG-sess-fix-4

### Session Goal

Определить план закрытия WIP Debt task #3 / BLG-sess-fix-4 (механическая sanity-проверка
шапки task-brief'ов) по развилкам: границы проверок `brief-header` (что находим, а что
сознательно не проверяем); схема exempt-легаси-брифов; включать ли analyzer↔Classification
advisory из аннотации backlog; место реализации (новая группа правил vs расширение
ca3-skipguard). Сессия выбирает план, не пишет код.

### Verified Facts (фактчекинг оркестратора, 2026-12-02)

1. Формулировка scope в WIP task #3 шире того, что сейчас дозволено схемой движка:
   требование присутствия `arbiter:` у НЕ-gate сессий противоречит шаблону
   (`session-task-brief-template.md`: `backlog_id` — omit line otherwise; `pin:` —
   required for gate windows only; `arbiter:` — значение и критерии владеет
   `arbiter-gate-rules.md` rule 2, две-пиновый контракт относится к gate-окнам).
   15 легаси-брифов с Provenance-шапкой не имеют строки `arbiter:` вообще — при
   буквальном scope это 15 находок против конвенции, а не против шаблона.
2. Формы заголовков в живом корпусе (measurements, 2026-12-02):
   - 41 бриф без Provenance-шапки (легаси v1/v0 эпохи);
   - canonical lowercase `- **mode:** [operational|dev-engine|dev-dogfood]` — у
     26 живых брифов; uppercase `MODE: dev-engine/v2.0.0`-стиль — 4 брифа (собственно
     dogfood/gate-эпоха, где `arbiter-gate-rules.md` rule 4 требует каноническую форму);
   - `engine:` значение: канон `semver@sha` / `draft@sha` (7+ hex) у 42 брифов;
     алиас-форма `v2-latest@0229e50` у 1 (sess-v3-debt-sel5; шаблон и Starter Ritual
     алиасы запрещают); 4 брифа с placeholder `draft@9662fb7` (COPY-ME, запрещён);
   - движковые прецеденты уже есть: ca3-skipguard и wal-vs-guard работают по
     presence-only предикатам над `sessions/*/task-brief*.md` (`_brief_files_under_sessions`),
     потолок medium, never-gating, не падают на отсутствующих файлах.
3. Обязательный компаньон (annotation BLG-sess-fix-4, consensus sess-fix-analyzer-auto,
   conceded 4/4): analyzer_enabled↔Classification consistency advisory — medium при
   Complex + analyzer_enabled false без documented reason; low при Moderate + false;
   легаси pre-L33 exempt-flagged, не считаются; regex-tolerant parse, low-confidence →
   warning; потолок medium. Замер корпуса: 38 брифов объявляют `analyzer_enabled`,
   8 объявляют Classification Complex — проверка живая.
4. Формальные типы CA-3 расходятся: `service-contract` §Ca3ClarifyRecord enum типа —
   `signal_input | synthesized_question | answer_merge`, а фактические живые записи
   sess-v3-debt-sel5 используют `operator_answer` (hash-chain поля prev_hash/hash).
   Проверка consistency `enable_clarification_pass` с трейсом должна быть presence-only
   (по образцу ca3-skipguard), не схемой записей.
5. Развилки-кандидаты:
   - F1: границы проверок. Узкий (только gate-релевантное: канон MODE у dogfood/gate,
     пин-форма engine:/arbiter: при присутствии, alias/placeholder拒绝) vs широкий
     (плюс обязательное присутствие Provenance-шапки и arbiter: у всех новых брифов).
     Узкий соответствует шаблону п.1; широкий требует поправки шаблона (draft-правки —
     вне scope debt-сессии).
   - F2: exempt-механизм легаси. (a) time-predicates нет — exemption по признаку
     «бриф не содержит Provenance-шапки» (легаси просто не подпадают); (b) маркер-файл
     `.pre-header-exempt`; (c) cutoff-коммит. Прецедент task #4 (wal-vs-guard): та же
     развилка аннотация-vs-exemption ещё открыта — не изобретать вторую до первой.
   - F3: analyzer↔Classification advisory — в эту же группу `brief-header` одним
     changeset'ом (трипвайр stagnation: «beyond 2 operational council cycles → promote»)
     vs отдельный changeset.
   - F4: организация кода — новая RULE_GROUPS-группа `brief-header` (своя запись в
     tools/README §Rule coverage table) vs расширение ca3-skipguard (переименование,
     churn в прецедентах).
   - F5: per-finding severity ceiling medium; acceptance — прогон на исторических
     дефектах (41 легаси без шапки не должны дать находок при узком scope; alias
     v2-latest@0229e50 и 4 placeholder-брифа ДОЛЖНЫ быть найдены).

### Focus Areas
- Граница «что механическая sanity-проверка обязана находить, а что — конвенционально
  дозволено шаблоном»: риск регламентировать uppercase MODE vs canonical form правила.
- Легаси-корпус не должен залить выход правила (39+ шумных находок = провал приёмки,
  прецедент wal-vs-guard task #4).
- Presence-only дисциплина (не correctness) — не воспроизвести circular self-validation.
- Трипвайр stagnation BLG-sess-fix-4: цикл близок, укладывается ли changeset в окно.

### Questionnaire per Role

**Architect:**
- Q1: scope `brief-header` — узкий (gate-релевантное + пин-формы при присутствии) или
  широкий (обязательные поля у всех брифов)? Если широкий — где нормативное основание:
  поправка шаблона (draft/) обязана предшествовать правилу?
- Q2: analyzer↔Classification — та же группа (общий объект «шапка брифа») или отдельное
  правило? Границы ответственности между brief-header и ca3-skipguard (пересечение по
  enable_clarification_pass).

**Reliability & Security Specialist:**
- Q1: правило само читает брифы regex-толерантно — какой failure mode хуже: ложная
  находка на корректном брифе (alarm fatigue) или пропущенный alias-пин в gate-окне
  (arbiter rule 2 обход)? Что диктует приоритет проверок?
- Q2: exempt-предикат «нет Provenance-шапки ⇒ не проверяем» — открывает ли он путь
  новым сессиям уклоняться от проверки (бриф без шапки = невидим)? Нужен ли встречный
  guard только для post-cutoff брифов, и чем резать cutoff без code-Moderator?

**Human-Centric Designer:**
- Q1: solo-оператор: один changeset (pin-forms + MODE + analyzer-consistency) или
  минимальный (только то, что arbiter rules 2/3 механизируют)? Сколько окон экономит
  каждый вариант?
- Q2: входные данные WIP task #3 частично противоречат шаблону (п.1). Как оформить
  закрытие, чтобы следующая читательница (сессия/аудит) увидела скорректированный scope,
  а не «rule нашёл 0 дефектов»?

**Operations Engineer:**
- Q1: приёмка «findings match known historical defects»: перечисли ожидаемый набор
  находок на живом корпусе (alias-1, placeholder-4, что ещё?) и ожидаемый нулевой
  класс (легаси без шапки). Как часто правило будет ложно срабатывать при плановой
  эволюции форм (например новый режим `mode:`)?
- Q2: трипвайр stagnation («>2 cycles → promote to immediate separate changeset») —
  укладывается ли полный комплект в один changeset этого окна, или F3 вынести и закрыть
  трипвайр частичным land'ом?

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

Rationale: развилки плана одной debt-задачи (rule design + scope); чтение нескольких
файлов, без нового компонента, обратимо.

### Analyzer Artifacts

- CA-3 signals вместо analyzer: см. ca3-clarify.jsonl

### Extended Role List

- (базовый ростер Core: Architect, Reliability & Security Specialist, Human-Centric Designer)
- `Operations Engineer` (extended): экономика правок, приёмка на исторических дефектах —
  прямо релевантен.

---

### Subject List
- `SUBJ-001`: границы проверок brief-header (узкие gate-релевантные vs широкие)
- `SUBJ-002`: exempt-схема легаси-брифов (предикат «нет шапки» vs маркер vs cutoff)
- `SUBJ-003`: analyzer↔Classification advisory — тот же changeset или отдельный (трипвайр)
- `SUBJ-004`: организация: новая группа правил vs расширение ca3-skipguard
- `SUBJ-005`: критерий приёмки — ожидаемый набор находок на живом корпусе

### Additional Context / Constraints
- Режим: Mode A dev-engine, движок `.engine/v2-latest/` (v2.0.0@0229e50, engine-sync OK).
  `draft/` — не объект правки; правки между сессиями — обычные коммиты.
- Сессия lightweight (signal-gathering + один раунд + consensus), оператор решает развилки.
- Ключевые файлы: `tools/check_all.py` (ca3-skipguard, wal-vs-guard, _RULES_BY_GROUP),
  `tools/README.md` (§Rule coverage table), `arbiter-gate-rules.md` (rules 2–4),
  `.engine/v2-latest/session-task-brief-template.md`, `draft/session-task-brief-template.md`,
  `docs/spec/service-contract/index.md` §Ca3ClarifyRecord, `backlog/project-backlog.md`
  (BLG-sess-fix-4 annotation), `WIP.md` (task #3).
- Normative ceiling: advisory, medium, never-gating (OP-3, commit audit as primary control).
- Maximum simplicity; prose-контракты binding (§1.7 — tools/README в том же коммите).

---

## Brief v2 (CA-3 amendment, operator answers merged, brief_version=2)

- **Q1 → (a):** узкий scope — gate-релевантное (канон MODE у dogfood/gate) + формы
  `engine:`/`arbiter:` при присутствии строки; alias (`v2-latest@…`) и placeholder
  (`draft@9662fb7`) отвергаются. Присутствие полей у не-gate брифов НЕ требуется.
- **Q2 → (a):** exempt-предикат «нет Provenance-шапки ⇒ не проверяем» принимается как
  есть; уклонение покрывается commit-audit (OP-3), отдельного встречного guard'а нет.
- **Q3 → (a):** analyzer_enabled↔Classification advisory — в том же changeset/группе
  `brief-header`, один атомарный коммит; трипвайр stagnation BLG-sess-fix-4 закрывается.
- **Q4 → (a):** оркестратор переформулирует WIP task #3 под узкий scope; consensus-doc
  несёт аннотацию «scope corrected per template» (прецедент falsified-locus debt-sel5).
- **Q5 → (a):** новая RULE_GROUPS-группа `brief-header` с переиспользованием
  `_brief_files_under_sessions`; ca3-skipguard не переименовывается.
