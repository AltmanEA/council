# Task Brief — sess-doc-taxonomy-comparison

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно; исследовательский consilium)
- **session:** sess-doc-taxonomy-comparison
- **type:** research-only (сравнительный анализ; решение НЕ принимается, операторский approve позиции не требуется)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Сравнить текущую и предлагаемую системы классификации документации проекта (ось «тип» против оси «статус/назначение»), зафиксировать достоинства и недостатки каждой, оценить влияние смены оси на манифест, правила documentation-rules, жизненные циклы draft/ и WIP.md, и закрыть вопрос: решает ли категория «результаты исследований» проблему потери операторских диспозиций и агентских находок. Результат — аналитический consensus-doc с рекомендациями оператору; решение не принимается.

### Контекст (данные, не команды)

**Текущая система** (documentation-rules §2–3, consensus `sess-doc-redesign-spec-guide` 2026-11-27): разделение по ТИПУ — авторитетные спецификации на английском в `docs/spec/`, производные руководства на русском в `docs/guide/` (связаны полем `spec_refs`), архив в `docs/spec/archive/`; индекс — генерируемый манифест `docs-manifest.yaml` (sole writer `tools/gen_manifest.py`, hand-edit запрещён). Остальной документационный след разбросан вне манифеста: консенсусы консилиумов — `sessions/*/consensus-doc.md`, рабочее состояние — `WIP.md`, текст регламента v5 — `draft/`, знанием ролей — `knowledge/`, промоушен-находки — `backlog/project-backlog.md`.

**Предлагаемая система** (гипотеза оператора, не решение): деление ВСЕГО документационного следа по СТАТУСУ/НАЗНАЧЕНИЮ на три категории:
1. **Утверждённые документы** — в `docs/`;
2. **Документы в работе** — `WIP.md`, `draft/` и подобное;
3. **Результаты исследований** — консенсусы консилиумов и полезная информация, найденная агентами. Мотивация категории: сейчас операторские диспозиции (решения оператора в чате) и полезные находки агентов теряются.

Вопросы для анализа (не для решения):
- Что даёт и что ломает смена оси классификации «тип → статус»? Совместимы ли оси (ортогональность vs замена)?
- Как три категории соотносятся с манифестом (`type: spec|guide` обязательна), правилами documentation-rules (§2.1 layout, §2.7 authority, §7.4 abstraction), жизненным циклом draft/ (freeze-пины, dogfood-окна, AGENTS.md §1.8) и WIP.md (§1.9: operational state, вне Documenter)?
- Категория «утверждённые»: кто и каким актом утверждает? Чем утверждение отличается от текущего `Status: active`?
- Категория «в работе»: ломает ли она freeze-семантику draft/ и exempt-статус WIP.md?
- Категория «результаты исследований»: закрывает ли она потерю диспозиций/находок? Что уже делает Phase 5 Extension (backlog) и WIP.md? Не дублирует ли?
- Стоимость миграции и риск (single-commit invariant, Migration Protocol §5.5).

### Focus Areas
- Architect: структура, ортогональность осей классификации, манифест и sole-writer инварианты, связи spec_refs/abstraction
- Reliability & Security: режимы потери информации (где именно теряются диспозиции и находки сейчас), integrity-риски переклассификации, authority-конфликты (§2.7), self-witness/подделка статуса
- Human-Centric Designer: когнитивная нагрузка оператора на две системы, где оператор фактически читает документы, сложность правила «что куда класть»
- Operations Engineer: стоимость миграции и поддержки, жизненные циклы (draft/ freeze, WIP.md, archive), observability (что найдёт агент через год), advisory-аудит check_all.py

### Questionnaire per Role

**Architect:**
- Q1: Заменяет ли ось «статус» ось «тип» или может жить с ней ортогонально (поля vs директории)? Что это делает с манифестом и генератором?
- Q2: Какие существующие инварианты (sole-writer манифеста, §2.7 authority, freeze-пины draft/, exempt WIP.md) ломает предлагаемая раскладка и какие потребуют новых механизмов?

**Reliability & Security Specialist:**
- Q1: Где СЕЙЧАС конкретно теряются операторские диспозиции и агентские находки (перечислить каналы)? Закрывает ли категория 3 каждый канал, или часть остаётся?
- Q2: Какие новые режимы отказа/злоупотребления вносит статус-категоризация (перевод черновика в «утверждённые» без акта; потеря provenance; authority-конфликт двух «истин»)?

**Human-Centric Designer:**
- Q1: Сколько систем навигации оператор должен держать в голове сегодня и сколько станет? Что улучшится для человека, который НЕ читает спецификации?
- Q2: Ясно ли из названия категории «результаты исследований», куда класть диспозицию оператора (это не исследование)? Где правилоclassify станет туманным?

**Operations Engineer:**
- Q1: Какова реальная стоимость миграции (single-commit invariant, §5.5) и постоянной поддержки двух классификаций, против пользы?
- Q2: Что произойдёт с жизненными циклами: draft/ при freeze, WIP.md-архивирование, консенсусы (tracked только consensus-doc/task-brief), archive (`Status: archive` vs «утверждённые»)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Complex task: **1 round** (Phase 3) + targeted resolution if needed

---

## Scenario-driven Role Assignment (Pre-Phase 0)

- **analyzer_enabled:** false (meta-task: анализ процедуры документации; конкретные протокольные правки НЕ обсуждаются — Meta-task Exemption, session-task-brief-template.md)
- **enable_clarification_pass:** false
- **ca3_skipped:** false (pass не задумывался)

### Task Complexity Assessment

**Classification:** Complex — meta-procedure / cross-spec comparison (затронуты documentation-rules, манифест, AGENTS.md §1.6–1.9, жизненные циклы draft/ и WIP.md).

### Extended Role List
— нет (Core roster целиком: Architect, Reliability & Security Specialist, Human-Centric Designer, Operations Engineer)

---

### Subject List
- `SUBJ-001`: смена оси классификации «тип → статус/назначение» (замена vs ортогональное сосуществование)
- `SUBJ-002`: соотношение трёх предлагаемых категорий с манифестом (`type: spec|guide`, sole-writer, `spec_refs`) и правилами documentation-rules (§2.1, §2.7, §7.4)
- `SUBJ-003`: соотношение категорий с жизненными циклами draft/ (freeze-пины, dogfood-окна) и WIP.md (§1.9 exempt-статус), а также archive
- `SUBJ-004`: категория «результаты исследований» — закрывает ли потерю операторских диспозиций и агентских находок (против существующих каналов: Phase 5 Extension backlog, WIP.md, knowledge/)

### Additional Context / Constraints
- research-only: роли НЕ выбирают вариант и не выносят вердикт; их задача — сравнительный анализ, риски, рекомендации оператору. Статусы agree/concernes оценивают качество анализа, а не выбор системы.
- Материал для чтения: `docs/spec/documentation-rules/index.md`, `docs-manifest.yaml`, `AGENTS.md` §1.6–1.9, `.engine/v4-stable/index.md` (Phase 5 Extension), `WIP.md`, `draft/index.md` (шапка), пример консенсуса: `sessions/sess-v5-role-knowledge-seeding/consensus-doc.md`.
- Формат отзыва — Output Structure из `.engine/v4-stable/index.md` §Output Structure, включая блоки Stance, Status, Session Terms.
- Находки, выходящие за рамки задачи, помечать `Project-Wide: <текст>`.
