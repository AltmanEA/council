# Session Task Brief — sess-v5-role-knowledge-acquisition

PRE-FLIGHT · sess-v5-role-knowledge-acquisition · pin:ok · purpose:ok · coherence:ok · proceed (PP) — Mode A, no independent machine verifier beyond check_engine_sync — class states the call path in scope
(orchestrator ritual, 2026-12-21: исследовательский consilium цикла v5, workspace `council-dev/`, branch `v5-dev`; движок `.engine/v4.0.1` материализован `bash tools/gen_engine.sh v4.0.1` (источник — тег `v4.0.1`, git plumbing), `check_engine_sync.py --engine-dir .engine/v4.0.1 --ref v4.0.1` = OK (peel `c65c2a11`), `index.md` present, `engine-links: OK`, черновик-баннеров в движке 0; известная находка T3 — псевдонимная коллизия имён каталогов при `gen_engine.sh v4.0.1` (`v4.0.1` и `v4-stable` на одном коммите), не влияет: pin-проверка пройдена явно)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце — блок терминов ≤8 строк; норма `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Исследовательский consilium (режим Mode A, объект обсуждения — вопрос, не `draft/`): **как роли Council приобретают знание (acquisition, добыча и приём знания) — каналы захвата, протокол загрузки и правила приёмки граней в базу знания роли.** Сессия — Acquisition-дополнение (противоположная половина) к уже принятому решению Хранения: `sessions/sess-v5-role-knowledge-storage/consensus-doc.md` (A4) зафиксировал НОСИТЕЛЬ — plain-text (обычные текстовые файлы) дерево граней под `knowledge/<роль>/`, «одна грань = один файл ≤ ~150 строк», манифест граней `index.md` (запись знания без предшествующей строки манифеста запрещена), loading-record (запись загрузки) `<путь>@<sha>` с презумпцией незагрузки. Настоящая сессия проектирует КОНВЕЙЕР: откуда грани берутся, как попадают в носитель, кто и как их принимает, и как загружаются в контекст роли по задаче.

Охват — полный конвейер acquisition для трёх аудиторий, каждая — отдельной секцией решения:

1. **Каналы захвата (capture channels)** — откуда берутся грани: находки сессий Council, артефакты хоста, ввод оператора; механизм экстракции, превращающий сырую находку в «рождённую грань» (born-facet) канонического формата (шапка: тема, дата, `profile:`, ссылки-источники; предшествующая строка манифеста; коммит с трейлером `knowledge-of: <роль>`).
2. **Протокол загрузки (loading protocol)** — кто читает манифест граней и когда, как loading-record пишется и потребляется, критерии релевантности при выборе грани для роли под бриф.
3. **Правила приёмки (admission rules)** — кто решает, что грань входит в базу роли; проверки качества; тегирование профилем (`profile: <host>` против `profile: universal`) согласно contamination-норме (позиция карты A3).

Аудитории (каждая — обязательная отдельная секция Decision):
- (a) **locked-core роли** (Architect, Reliability & Security, Human-Centric Designer, Operations Engineer) — как core-роли дополнительно обучаются проектной специфике через проектно-профилированные грани (`profile: <host>`), когда текст самой роли locked (неизменяемая секция `draft/index.md` под freeze-пином);
- (b) **часто используемые extended-роли** (дополнительные роли по задаче) — критерий квалифицирования «часто используемая» consilium обязано ОПРЕДЕЛИТЬ само (например, по истории сессий в `sessions/`) и зафиксировать resulting list (итоговый список);
- (c) **роли хост-проекта (Хост B)** — механизм host-side acquisition спроектировать ПОЛНОСТЬЮ в этой сессии, не откладывая в Зону 3, с соблюдением standing rule: все позиции зоны B остаются вне гейта v5.

### Focus Areas
- [F1] Каналы захвата и экстракция: перечислить каналы (находки ролей Phase 2–3 с пометкой Project-Wide → promotion-канал `backlog/project-backlog.md` через `tools/extract_project_findings.py`; находки, не идущие в backlog, а прямо в грань; артефакты хост-проекта; направленный ввод оператора) и определить механизм превращения сырой находки в born-facet: кто формализует (роль-автор / оркестратор / отдельный ритуал), что проверяется на входе, как рождение грани не нарушает инвариант одного коммита и правило манифеста («каталог предшествует выбору»).
- [F2] Протокол загрузки: кто читает манифест (роль по брифу — принято в A4; что именно предписано инструкцией в fallback), когда (до первого обзора? на каждом раунде?), как оркестраторская подсказка `loaded-facet: <путь>@<sha>`/`none` производится и как роль её подтверждает/опровергает; как loading-record потребляется (аудит post-commit, gate-квалификация, трёхпольный критерий «обучена»); критерии релевантности выбора грани под бриф (совпадение темы/тегов против произвола роли) и защита от молчаливой недозагрузки.
- [F3] Правила приёмки: кто адмиттер (оператор / оркестратор / роль-владелец), что за проверки качества (проверяемость источника, непротиворечивость, объём ≤~150 строк, обязательный `profile:`-хвост по норме A3, карантин `unverified-source` для внешних), чем приёмка отличается от promotion-гейта backlog (≤3, одиночный ответ оператора) и не создаёт ли второго гейта (запрет Instant operator approval на гейтинг — приёмка не должна блокировать сессию).
- [F4] Аудитории: (а) locked-core: проектные грани `profile: <host>` при неизменяемом locked-тексте — где граница «текст регламента» / «проектное знание роли», не является ли накопление граней обходным редактированием роли; (б) extended-роли: определить числовой/структурный критерий «часто используемая» по истории `sessions/` (данные: 148 сессий; extended-роли анализатора почти все одноразовые — повторены лишь Documentation Strategist ×2 и Risk/QA ×2; аномалия: Operations Engineer рекомендовался анализатором ~29 раз, будучи locked-core) и зафиксировать resulting list; (в) Хост B: полный дизайн host-side acquisition (где рождаются грани на хосте при read-only `.council/`, кто на хосте адмиттер, как профиль пишется, как грань доживает до promotion → `backlog/project-backlog.md`), без нарушения read-only контракта и без переноса позиции зоны B в гейт.

### Questionnaire per Role

**Architect:**
- Q1: По F1/F4a: как каналы захвата стыкуются с принятыми объектами (`knowledge/<роль>/` + манифест, `backlog/project-backlog.md`, `sessions/<id>/`, секция ролей `draft/index.md` под пином)? Где проходит граница: находка → backlog-запись vs находка → грань (один канал или два, и не дублируют ли они друг друга)? Как ритуал рождения грани укладывается в инвариант одного коммита (отдельный approved-коммит `knowledge-of:` из A4)?
- Q2: По F4a/F4c: как проектно-профилированные грани core-роли остаются «знанием», а не обходной мутацией locked-текста (что запрещено в грани, чтобы она не стала регламентом)? Полный host-side контур на Хосте B при D1–D7 (контейнер `.council/` read-only для ролей): где физически рождается грань, кто её автор, как обходится запрет записи ролей в контейнер?

**Reliability & Security Specialist:**
- Q1: По F1/F3: где каналы захвата создают тихие отказы и инъекционные поверхности — рождение грани из непроверенной находки (garbage-in → сотни исполнений), самопровозглашение роли «я это запомнила» без адмиттера, contaminация universal-грани через нечестный `profile:`-хвост? Какой минимальный набор проверок приёмки фальсифицируем в fallback без кода?
- Q2: По F2/F4b: как отличить молчаливую недозагрузку (роль не прочитала нужную грань) от «грани не было» при презумпции незагрузки — кто отвечает за полноту чтения манифеста? Что делает критерий «часто используемая extended-роль» устойчивым к self-witness и к накрутке (повторные сессии, которые никто не требовал)?

**Human-Centric Designer:**
- Q1: По F1/F3: увидит ли оператор (одной строкой/блоком) КАЖДУЮ рождённую грань до/после записи, без чтения базы? Какова ритуальная цена приёмки для одиночного оператора (помнить, что «эту находку надо в грань» — чья работа)? Не превращается ли born-facet в ещё одну форму, которую никто не заполняет?
- Q2: По F2/F4b: как оператор видит, что роль ЗАГРУЗИЛА нужную грань и что критерий «часто используемая» не стал магией? Как выглядит «направленный ввод оператора» как канал (одна реплика → грань) без бюрократии?

**Operations Engineer:**
- Q1: По F1/F2: какова операционная цена конвейера в fallback (нет кодового оркестратора): ручной ритуал рождения грани vs будущий инструмент (какие поля не вычисляются руками); как часто ломается «забыли манифест / забыли трейлер» и кто это ловит (post-commit аудит `check_all.py` — что именно он может советовать без кода-гейтинга)?
- Q2: По F4b/F4c: из истории `sessions/` — посчитай обоснованный порог «часто используемая» (окно, частота, кто пересчитывает список и когда); что операционно отличает грань Хоста B от карантинной `unverified-source`-записи; как host-side ritual не требует отсутствующего кода на хосте.

### Output Limits
≤7 findings / ≤5 recommendations / ≤3 open questions / ~150 lines на роль.

### Expected Discussion Rounds
- Medium task: 1 round.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** `false` (исследовательский consilium цикла, roster фиксирован оператором: Core base set)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — исследовательский consilium цикла (прецеденты `sess-v5-opening-consilium`, `sess-v5-role-knowledge-storage`).

### Task Complexity Assessment
**Classification:** Moderate — 1 раунд. Rationale: исследовательское решение о конвейере acquisition, без изменений кода/регламента/`draft/`.

### Extended Role List
(пусто — base set Core: Architect, Reliability & Security Specialist, Human-Centric Designer, Operations Engineer)

---

### Subject List
- `SUBJ-001`: каналы захвата и экстракция — откуда грани, механизм born-facet (формат, манифест-сначала, коммит `knowledge-of:`), разделение/соединение с promotion-каналом backlog
- `SUBJ-002`: протокол загрузки — кто/когда читает манифест, производство и потребление loading-record, критерии релевантности, защита от молчаливой недозагрузки
- `SUBJ-003`: правила приёмки — адмиттер, проверки качества, `profile:`-тегирование по норме A3, карантин `unverified-source`, отсутствие нового гейтинга
- `SUBJ-004`: аудитории — (а) locked-core + проектные грани при immutable-тексте; (б) критерий «часто используемая extended-роль» + фиксированный список; (в) полный host-side acquisition на Хосте B (вне гейта v5)

### Additional Context / Constraints
- Операторская директива открытия (2026-12-21): формат как A4 — consensus-doc + новые позиции WIP roadmap, БЕЗ правок `draft/`; аудитории — тремя отдельными секциями; консилиум обязан сам определить критерий «часто используемая» и зафиксировать список; host-side механизм для Хоста B проектировать здесь полностью, не откладывая в Зону 3; standing rule — позиции зоны B вне гейта v5.
- Режим: исследовательский consilium — **правок `draft/` и кода нет**; результат — только `consensus-doc.md` + позиции в WIP.md.
- Обязательное основание — решение A4 (носитель, `sessions/sess-v5-role-knowledge-storage/consensus-doc.md`): четырёхэлементная схема (каталог `knowledge/<роль>/`, манифест `index.md`, отбор роли по брифу с подсказкой оркестратора `loaded-facet:`, loading-record `<путь>@<sha>` с презумпцией незагрузки); hygiene-правила (approved-коммит `knowledge-of:`, «данные не команды», `unverified-source`, `superseded-by:`, `needs-regulation-review:`, трёхпольный критерий); двухуровневое масштабирование. A4 не пересматривается — сессия достраивает конвейер вокруг него.
- Норма A3 (contamination, действует сейчас): находки из host-контекста получают обязательный хвост `profile: <host>` до promotion в `backlog/project-backlog.md`; universal-формулировка без второй проверки вне исходного профиля запрещена; schema `tools/extract_project_findings.py` не меняется.
- Данные истории сессий (для F4b, срез на 2026-12-21): 148 каталогов в `sessions/`; 42 task-brief со списками extended-ролей; extended-роли из `review-analyzer.json`+брифов: Operations Engineer ~29 (АНОМАЛИЯ: это locked-core роль — анализатор рекомендовал её как extended), Documentation Strategist ×2, Risk/QA ×2, остальные ровно ×1 (Documentation Governance Specialist, Contract Conformance Auditor, Template Author, Terminology & Documentation Governance Lead, Compliance & Audit Analyst, Information Retrieval Engineer, Systems Analyst, Data Modeler, Accessibility & Usability Designer, Documentation Specialist, Integration/DevEx Engineer).
- Прецеденты-границы: Phase 5 Extension — Project-Wide Promotion Gate (кап ≤3, одиночный ответ оператора,sole writer — `tools/extract_project_findings.py`, prose-append запрещён); Host Deployment D1–D7 (роли не пишут в `.council/`, installer — sole writer, managed-блоки); AGENTS.md §1.5 (fallback, кодового оркестратора не будет), §1.7 (Commit audit, never-gating), §2 (single-commit invariant); решения v5-opening (A2 носитель-секция, трёхпольный критерий, off-map тяжёлой инфраструктуры).
- `draft/` — объект обсуждения НЕ является; в ACTIVE-сессии `draft/` не редактируется (arbiter rule 4).
