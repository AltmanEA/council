# Session Task Brief — sess-v5-opening-consilium

PRE-FLIGHT · sess-v5-opening-consilium · pin:ok · purpose:ok · coherence:ok · proceed (PP) — Mode A, no independent machine verifier beyond check_engine_sync — class states the call path in scope
(orchestrator ritual, 2026-12-21: открывающий consilium цикла v5, workspace `council-dev/`, branch `v5-dev`; движок `.engine/v4.0.1` материализован `bash tools/gen_engine.sh v4.0.1 <dir>` (источник — тег `v4.0.1`, git plumbing), `check_engine_sync.py --engine-dir .engine/v4.0.1 --ref v4.0.1` = OK (peel `c65c2a11`), `index.md` present, `engine-links: OK`, черновик-баннеров в движке 0)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце — блок терминов ≤8 строк; норма `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Открыть цикл v5 операторским тезисом (declare 2026-12-21, verbatim-смысл): **«сделать роли Council обучаемыми» — ядро ролей обучается внутри самого проекта Council, остальные роли обучаются по мере работы хост-проекта, части цикла реализации обучаются на хост-проекте тоже.** Задача consilium — превратить тезис в размеченную трёхзонную дорожную карту цикла (носитель — секция WIP.md, прецедент consilium v4) с приоритетами, cap-ами и gate-готовностью; решения, конфликтующие с унаследованным планом, не наследуются автоматически (disposition R2: пост-gate пачка T/D/C цикла v4 снята с плана; консенсус-доки gate-сессий — история, из которой consilium вправе re-adoptировать отдельные находки явным решением).

### Focus Areas
- [F1] Декомпозиция тезиса на зоны: что значит «обучаемость роли» операционально (критерий наблюдаемого результата обучения роли), чем отличается обучение core-ролей внутри Council от обучения extended-ролей (расширенные роли, tier из `protocol-core/index.md`) на хост-проекте, и что именно из цикла реализации (implementation cycle, скилл `.agents/skills/implementation/`) переносится на хост-проект.
- [F2] Наследие и допускные границы: что из реестров цикла v4 (gate-сессии `sessions/sess-v4-gate-*`, арбитр `sessions/sess-v4-gate-arbiter/consensus-doc.md`, 7 рекомендаций оператору) заслуживает явного re-adopt в карту v5; что остаётся историей. Наследие BLG-sess-swi-3 (deferral_expires 2027-03-07) и dist-канал (пересборка `v4.0.1` под RUNBOOK) — disposition-строки карты.
- [F3] Приёмка цикла: объект gate-приёмки v5 (по прецеденту v4 — вердикт арбитра по оконному пробегу, не diff сам по себе) и достаточный объём карты (cap позиций, формат строки `позиция · тег/путь · основание`, прецедент consilium v4).

### Questionnaire per Role

**Architect:**
- Q1: По F1: образует ли тезис «обучаемые роли» целостную архитектуру цикла (три зоны не пересекаются и покрывают тезис)? Где граница «внутри Council» / «на хост-проекте» проходит по объектам (role cards, скилл-реестр, WAL-артефакты), а не по намерениям?

**Reliability & Security Specialist:**
- Q1: По F1/F2: где «обучение на хост-проекте» создаёт тихий риск (роль, «обученная» на одном хост-проекте, деградирует на другом; contaminация реестров находок); какой минимальный проверочный критерий делает утверждение «роль обучена» фальсифицируемым до gate?

**Human-Centric Designer:**
- Q1: По F1/F3: увидит ли оператор из карты WIP.md (одна строка на позицию) разницу «роль обучается / обучена / не обучается здесь» без чтения протоколов? Где нужен критерий видимости, где достаточно ссылки на артефакт?

**Operations Engineer:**
- Q1: По F2/F3: какова операционная цена трёхзонного цикла (окна, freeze, движки на каждый пачка-цикл — «налог на цикл», прецедент возражения Ops в consilium v4) и что из инфраструктуры (dist-пересборка `v4.0.1`, host-установка по RUNBOOK) обязано войти в карту, а что остаётся off-map?

### Output Limits
≤7 findings / ≤5 recommendations / ≤3 open questions / ~150 lines на роль.

### Expected Discussion Rounds
- Medium task: 1 round.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** `false` (планирующая сессия открытия цикла, roster фиксирован оператором: Core base set)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — открывающий consilium цикла (прецедент `sess-v4-opening-consilium`).

### Task Complexity Assessment
**Classification:** Moderate — 1 раунд. Rationale: проектирование карты цикла по заданному тезису, без изменений кода/регламента.

### Extended Role List
(пусто — base set Core: Architect, Reliability & Security Specialist, Human-Centric Designer, Operations Engineer)

---

### Subject List
- `SUBJ-001`: декомпозиция тезиса «обучаемые роли» на три зоны (core внутри Council / extended на хосте / части implementation cycle на хосте) — операциональные критерии
- `SUBJ-002`: карта цикла v5 в WIP.md (позиции, cap, формат строки, disposition наследия: BLG-sess-swi-3, dist-канал, re-adopt находок v4)
- `SUBJ-003`: объект gate-приёмки v5 и достаточность карты для открытия окон

### Additional Context / Constraints
- Операторские диспозиции открытия (2026-12-21, verbatim-смысл): R1 тезис цикла (выше); R2 пост-gate пачка T/D/C НЕ переносится — чистый старт от `v4.0.1`, gate-доки остаются историей с правом явного re-adopt; R3 ничего не пушится в origin.
- Якоря цикла: `v4-stable` (peel `v4.0.1` = `c65c2a11`), `v5-pre-dev` (tip открывающего коммита `0e1b179`); операционный источник — `../council/` (main, `v4.0.1`-линия, hotfix-flow через `v4-latest`).
- `draft/` — объект обсуждения (черновик v5, `5.0.0-draft`), протокол — движок `.engine/v4.0.1/`. В ACTIVE-сессии `draft/` не редактируется (arbiter rule 4).
- Карта пишется оркестратором в WIP.md по итоговому approve (единый approved-коммит этапа 4), роли карту не пишут.
