# Session Task Brief — sess-imp7-host-a-coding-rules

PRE-FLIGHT — заполняется оркестратором при запуске (PP) — Mode A,
research-only, вне окон v5; движок `.engine/v4.0.1` материализован
`bash tools/gen_engine.sh v4.0.1`, `check_engine_sync.py --engine-dir
.engine/v4.0.1 --ref v4.0.1` (peel `c65c2a11`) — OK, `index.md` present.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце — блок терминов ≤8 строк; норма `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Исследовательский consilium (Mode A, объект обсуждения — вопрос, не `draft/`):
**генерация host-owned правил написания кода для Хоста A (council-dev)** —
WIP-позиция IMP-7 (открыта диспозицией оператора 2026-12-25 in-chat: «для
текущего проекта нужно продумать и сгенерировать правила, можно запустить
отдельный консилиум»).

Механизм готов (IMP-2/IMP-6): Pre-gate навыка реализации читает указатель
`host_rules:` в корневом `council.local.yaml`, детерминированное ядро
`helpers/host_rules.py` проверяет файл (закрытые заголовки, кап, слои);
до исполнения позиции `host_rules` = не-ноль не подтверждён (Q5(а): cycles
хоста дают карточку setup).

Выход: `consensus-doc.md` + **готовый текст файла правил** (английский,
закрытые заголовки `## For all` / `## Code Author` / `## Test Author` /
`## Reviewer` — поправка оператора 2026-12-24 к IMP-2 Q2), принимаемый ядром
без `HOST_RULES_INVALID`, с указанием: куда ложить файл, как править
`council.local.yaml`, что вносить в приёмку (кап-тест, грепы, инъекционный
набор D6 без ложных конфликтов на файле Хоста A).

Кодекс решений оператора (носитель, кап, формат) зафиксирован ниже и советом
НЕ пересматривается; работа совета — спроектировать СОДЕРЖАНИЕ правил для
конкретного репозитория и закрыть остатки.

### Операторские решения (входные данные; НЕ пересматриваются)

1. **Носитель:** `HOST-CODING-RULES.md` в корне хоста + указатель `host_rules:
   HOST-CODING-RULES.md` (плоский ключ) в корневом `council.local.yaml`
   (консенсусы 6a/6b, диспозиции 2026-12-24). На Хосте A файл — файл репозитория
   (git-tracked), владелец текста — оператор через диспозицию; Council его
   никогда не перезаписывает (copy-once/never-overwrite — для установщика;
   на Хосте A он засевается вручную этим changeset'ом).
2. **Кап:** 50 строк на секцию — константа текста SKILL.md (не параметр брифа);
   превышение ⇒ `HOST_RULES_INVALID`, обрезка запрещена. Бюджет universal-основы:
   `For all` 37, `Code Author` 28, `Test Author` 9, `Reviewer` 8 (из 50);
   собранный docassist 46/37/16/15 — узкое место `For all` (остаток 4).
3. **Формат:** весь текст правил и закрытые заголовки — английский; маркер
   первой строки — HTML-комментарий seeded-происхождения (как в
   `dist/host-rules/hosts/docassist.md`); без версии в маркере.
4. **Основа:** `dist/host-rules/universal.md` — обязательная база; хост-файл =
   universal + хост-дополнения (один собранный файл). Хост вправе именованно
   переопределить числа universal (named override wins).
5. **Приёмка пересечений (6a D2.4):** правила хоста НЕ дублируют и НЕ ослабляют
   гейт-реестр SKILL.md (8 имён) и правила навыка; тексты, уже покрытые
   SKILL.md/карточками ролей, в файл хоста не пишутся.

### Mandatory Scope (обязательный охват)

1. **[F1] Профиль Хоста A в правилах.** Что уникально для этого репозитория и
   НЕ покрыто universal: стек `tools/` — Python 3.12, только стандартная
   библиотека, тесты — `unittest` (`tests/test_*.py`, запуск
   `python3 -m unittest ...`), bash-скрипты (`tools/*.sh`), markdown-центральность
   репозитория. Какие конкретные директивы (Test Author — формат фикстур/запуск;
   Code Author — переиспользование `tests_helpers.py`, стиль CLI/exit-кодов;
   Reviewer — что проверять сверх universal) — проект каждой секции с
   готовым английским текстом.
2. **[F2] Кап-бюджет.** Посчёт строк каждой секции собранного файла (cap
   считается по строкам секции, `helpers/host_rules.py`); что входит, что
   режется при превышении; допустимо ли переопределение чисел universal ради
   экономии строк; как приёмочный кап-тест фиксирует финальные числа
   (прецедент docassist 46/37/16/15 — WIP IMP-6).
3. **[F3] Нормы эксплуатации репозитория vs гейт-реестр.** Кандидаты-правила из
   практики репозитория:sole-writer-каналы (`docs/`/манифест — только
   Documentation Worker и `gen_manifest.py`; `backlog/` — только
   `extract_project_findings.py`), prose-contract sync (изменение поведения
   инструмента ⇒ обновление `tools/README.md` тем же changeset'ом), advisory-стиль
   инструментов (exit 0/1/2, never-gating — см. AGENTS.md §1.7), read-only git
   в `tools/` (DOC-M-02), tests-first / anti-reversed-baseline, субагентская
   shell-гигиена (репро только в `mktemp -d` — находка 2026-12-25,
   `chat-findings.md`). Для каждой: правило хоста / уже покрыто (ссылка) /
   вне зоны (гейт-реестр, регламент) — чтобы не нарушить 6a D2.4 и не создать
   creep гейт-реестра.
4. **[F4] Инсталляция на Хосте A.** Точный changeset: создание
   `HOST-CODING-RULES.md` (готовый текст) + строка `host_rules:` в
   `council.local.yaml`; кто писатель (оркестратор по диспозиции после approve);
   что проверяется до закрытия позиции: `python3 .agents/skills/implementation/
   helpers/host_rules.py --host-root .` ⇒ `status: ok`; инъекционный набор D6
   (четыре инъекции) останавливается, чистый файл — ложных конфликтов нет.
5. **[F5] Живучесть файла.** Кто и как эволюционирует файл Хоста A (рост по мере
   находок — прецедент 6b «что ещё добавить»); чем фиксируется легальность
   правок (диспозиция оператора, именованный approve); чего файл делать НЕ
   должен (не становится вторым SKILL.md / backlog / WIP).

### Questionnaire per Role

**Architect:**
- Q1: По F1/F3: где проходит граница «правило хоста» vs «правило навыка/реестра»
  для каждого кандидата F3 — не плодит ли файл второго владельца норм
  (precedent `sess-fix-doctrine-duplication`)? Что из sole-writer-каналов —
  данные хоста (правило Reviewer: «нарушение sole-writer-канала = finding»), а
  что — гейт, который хост-правило не вправе ни вводить, ни ослаблять?
- Q2: По F2: как уложить содержательное ядро в кап `For all` (остаток 13
  строк над universal 37) без потери universal-смыслов; допустимо ли сжатие
  хост-дополнений ценой детализации?

**Reliability & Security Specialist:**
- Q1: По F3: какие правила из практики репозитория закрывают реальные прошлые
  отказы (ложный коммит субагента 2026-12-25; красные baseline, которые «починили»
  удалением теста; правка глоссария мимо Worker'а) — и формулируются ли они
  фальсифицируемо для Reviewer?
- Q2: По F4/F5: что мешает файлу Хоста A дрейфовать в самоподдерживающуюся
  доктрину (разрастание к капу, дублирование SKILL.md после его правок,
  инъекция через «правило требует shell»)? Проверка наInjection-наборе D6
  (четыре вербатим-инъекции) + creep-гейт реестра — достаточны?

**Human-Centric Designer:**
- Q1: По F1/F2: читает ли НЕ-автор (оператор, новый Reviewer-субагент) собранный
  файл без внешних справок; достаточно ли 4-секционной структуры для
  распределения новых норм или нужна иная гранулярность внутри разрешённых
  заголовков?
- Q2: По F5: как выглядит минимальный ритуал «добавить правило» (карточка?
  строка в consensus-doc? сразу правка файла по approve?), чтобы рост файла не
  требовал полной сессии каждый раз и не был тихой правкой?

**Operations Engineer:**
- Q1: По F2/F4: механика приёмки — кап-тест (фиксация финальных чисел секций),
  прогон `host_rules.py` (0/1/2), инъекционный набор на файле Хоста A, греп
  host-нейтральности (council-словарь не запрещён Хосту A, но проверяется
  отсутствие дублей SKILL.md-гейтов); что исполняется автоматом, что —
  ручной прогон (прецедент: инъекционный набор D6 — ручной, WIP IMP-2)?
- Q2: По F5: жизненный цикл файла при правках SKILL.md и universal (апстрим
  изменился — перебазируется ли файл Хоста A, кто меряет расхождение, при каком
  триггере)?

### Output Limits
≤7 findings / ≤5 recommendations / ≤3 open questions / ~150 lines на роль.

### Expected Discussion Rounds
- Medium task: 1 round.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** `false` (исследовательский consilium, roster фиксирован оператором: Core base set)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — исследовательский consilium цикла (прецеденты `sess-imp2/4/6-*`).

### Task Complexity Assessment
**Classification:** Moderate — 1 раунд. Rationale: проектирование содержания
host-файла правил + приёмочного контракта, без изменений кода/регламента/`draft/`.

### Extended Role List
(пусто — base set Core: Architect, Reliability & Security Specialist,
Human-Centric Designer, Operations Engineer)

---

### Subject List
- `SUBJ-001`: профиль Хоста A — стек/фреймворк/bash/markdown ⇒ секции `Code Author` / `Test Author` / `Reviewer` [F1]
- `SUBJ-002`: кап-бюджет секций (50) и посчёт финальных чисел ⇒ приёмочный кап-тест [F2]
- `SUBJ-003`: нормы эксплуатации (sole-writer, prose-sync, exit-коды, git read-only, tests-first, shell-гигиена) vs 6a D2.4 и гейт-реестр [F3]
- `SUBJ-004`: changeset засева (файл + `host_rules:` в `council.local.yaml`) + приёмка (ядро 0/1/2, D6-набор, кап-тест) [F4]
- `SUBJ-005`: эволюция файла (кто/как/триггеры; защита от дрейфа и дублирования SKILL.md) [F5]

### Additional Context / Constraints
- Формат: research-only — consensus-doc БЕЗ правок `council.local.yaml`, файла
  правил, кода; оконный кап не тратится (вне окон v5); засев — следующая
  позиция после approve (позиция «Реализация/Засев» IMP-7).
- Операторские решения 1–5 — фиксированный вход; совет доводит до контракта и
  готового текста. ИСКЛЮЧЕНИЕ: при обнаружении серьёзного недостатка решения —
  отдельный именованный пункт (finding + recommendation или open question) с
  указанием пункта, дефекта, доказательства, альтернативы; силы до approve не имеет.
- Обязательные основания:
  - `dist/host-rules/universal.md` (база, 37/28/9/8) и собранный
    `dist/host-rules/hosts/docassist.md` (прецедент 46/37/16/15 — WIMP IMP-6,
    `sessions/sess-imp6-host-coding-rules/consensus-doc.md`,
    `sessions/sess-imp6-host-coding-additions/consensus-doc.md`);
  - Pre-gate-контракт: `.agents/skills/implementation/SKILL.md` §Pre-gate шаг 5,
    гейт-реестр 5+3=8, инъекционный набор D6;
  - `tests/test_host_rules_artifacts.py`, `tests/test_host_rules_mechanism.py`
    (приёмочная механика цикла A/B IMP-2/IMP-6);
  - профиль репозитория: `tools/README.md` (инвентарь), `AGENTS.md` §1.7/§1.6,
    тесты `tests/` (unittest, 51 файл), `chat-findings.md` (находки эксплуатации,
    в т.ч. субагентская shell-гигиена 2026-12-25);
  - WIP-позиция IMP-7 (`WIP.md`).
- `draft/` объектом обсуждения НЕ является; в ACTIVE-сессии не редактируется
  (arbiter rule 4).
