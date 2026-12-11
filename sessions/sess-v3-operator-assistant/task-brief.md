# Session Task Brief — sess-v3-operator-assistant

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-operator-assistant

### Session Goal

Спроектировать новый сервисный элемент проекта — **Операторский Ассистент**
(operator's Assistant): определить его форму (skill / subagent / связка),
функции, границы полномочий и место в существующей архитектуре сервисных
агентов; зафиксировать, какие обязанности переходят к нему и как это
согласуется с уже существующими правилами единственного владельца
(backlog, WIP, Documentation Worker) и с будущим code-Moderator.

### Предмет обсуждения (формулировка оператора)

> Нами добавляется еще один сервисный элемент — Ассистент оператора. Его задача —
> вести учет задач проекта (backlog и WIP, необходимость обновить guide и др.),
> помогать запускать (готовить) решения задач с помощью Консилиума или навыка
> Реализации. Также в него вынесем правила по работе с оператором (просто, на
> русском, с расшифровкой терминов), которые он будет передавать Консилиуму в промте.

### Subjects (канонический список)

- `SUBJ-001` — **Форма элемента**: skill (`.agents/skills/operator-assistant/SKILL.md`),
  зарегистрированный subagent (`.opencode/agents/`), или связка (прецедент Selector:
  skill-обёртка + subagent); где живёт определение.
- `SUBJ-002` — **Учёт задач**: ведение `WIP.md` (§1.9: plan-items, `depends-on`,
  `BLOCKER:`,归档 в `## Archived`) и `backlog/project-backlog.md` (sole-writer =
  оркестратор, единственный писатель — `tools/extract_project_findings.py`).
  Кто становится «оркестратором» этих файлов, если учёт вынесен в Ассистента?
- `SUBJ-003` — **Подготовка запусков**: генерация task-brief'ов и kickoff-промптов
  (образцы: `sessions/sess-v3-dogfood-v3-kickoff.md`, `session-task-brief-template.md`),
  выбор режима (Mode A/B), материализация движка (`tools/gen_engine.sh`),
  маршрутизация задачи в Консилиум или в `skill("implementation")` (триггеры
  activation-matrix: Trivial/Moderate/Complex).
- `SUBJ-004` — **Правила работы с оператором**: действующий канон —
  `docs/spec/documentation-rules/index.md` §6.1 (русский, простой язык,
  плюсы/минусы вариантов, расшифровка идентификаторов и дат при первом упоминании).
  Вынос правил «в Ассистента» vs сохранение единого владельца текста; как Ассистент
  передаёт их Консилиуму в промте (инъекция в роли / в бриф / только в операторские
  точки) и как избежать доктринального дублирования (прецедент
  `sess-fix-doctrine-duplication`, BLG-sess-doc-7).
- `SUBJ-005` — **Свежесть документации**: триггеры «пора обновить guide»
  (advisory `guide-stale` в `tools/check_all.py` — low, never-gating), периодический
  аудит, очередь операторских решений (deferred-записи с
  `deferral_expires`, reopen_criteria).
- `SUBJ-006` — **Границы и сосуществование**: с Documentation Worker (§2 Write Rule —
  единственный писатель `docs/`), с будущим code-Moderator (D4, consumer-gated DEFER),
  с CA-1/CA-2/CA-3 (§Service Agents, `docs/spec/protocol-core/index.md`);
  права на запись (read-only vs writer), запрет подмены ролей и самовольных коммитов.
- `SUBJ-007` — **Носитель определения**: нужен ли формальный спецификационный
  документ (`docs/spec/operator-assistant/index.md`, EN, через Documentation Worker)
  + guide (RU), или достаточно implementation-артефакта (skill + строка AGENTS.md §1.7).

### Verified Facts (фактчекинг оркестратора, 2026-12-03)

1. **Сервисные агенты сегодня определены в трёх местах.** CA-1 (Context Collector),
   CA-2 (Task/Role Analyzer), CA-3 (Task Clarifier) — `docs/spec/protocol-core/index.md`
   §Service Agents (EN, авторитетно) + операционная реализация Pre-Phase 0 в движке
   `.engine/v2-latest/index.md` §Pre-Phase 0. Следы — `sessions/<id>/service-agents/`.
   Протокольная фраза: «Service agents operate **before** the base protocol phases».
2. **Правила общения с оператором уже имеют канон.** `docs/spec/documentation-rules/index.md`
   §6.1 Operator Communication: весь вывод для оператора — на русском, простым
   языком; каждый вариант с плюсами и минусами; идентификаторы и даты
   (`sess-…`, `BLG-…`, `v2.0.0@0229e50`, дедлайны) расшифровываются при первом
   упоминании. Дублирование доктрины в другие носители — уже исправлявшийся дефект
   (консенсус `sess-fix-doctrine-duplication`, BLG-sess-doc-7; AGENTS.md §2
   «Canonical sources (sole owners)»).
3. **Sole-writer правила конфликтуют с выносом учёта.** `backlog/project-backlog.md`:
   «sole writer is the orchestrating agent, and only via
   `tools/extract_project_findings.py`»; ручной prose-append запрещён. `WIP.md`
   (AGENTS.md §1.9): обновляется **оркестрирующим агентом** в том же атомарном
   коммите, что и сессия; «Subagents do not write to `WIP.md` directly».
4. **Порог guide-staleness уже машинизирован частично.** `tools/check_all.py`
   правило `guide-stale` (advisory low): версия pinned-спеки в `spec_refs` guide
   выше записанной → находка. Всего в baseline аудита сейчас 66 находок
   (5 medium brief-header + 57 low структурный cross-ref шум) — см. WIP
   «Debt cleanup — post-Stage A remediation CLOSED».
5. **Реализация Консилиума сейчас fallback** (AGENTS.md §1.5, frozen).
   code-Moderator не построен; D4 — consumer-gated DEFER с трипвайром
   (≤2 council-цикла от `sess-v3-opening-consilium`). Любые обязанности
   Ассистента не должны присваивать себе функции Moderator'а.
6. **Реализация скиллов в репо:** `.agents/skills/documentation/SKILL.md`
   (v3.0.2, единственный писатель `docs/`), `.agents/skills/implementation/SKILL.md`
   (v1.0.1, TDD-цикл из 4 subagent'ов, `agent=general` + локальная модель,
   activation matrix Trivial/Moderate/Complex), `.agents/skills/selector/SKILL.md`
   (v1.2.0) + зарегистрированный subagent `.opencode/agents/selector.md`
   (правила 8–9: hash-fabrication / citation-verification guards).
   Прецедент «skill-обёртка + subagent» = Selector.
7. **Инфраструктура запусков:** `tools/gen_engine.sh`, `tools/check_engine_sync.py`,
   `tools/check_gate_preflight.py`, `tools/check_all.py` (+ `--rule`),
   `tools/extract_project_findings.py`, `tools/gen_manifest.py`,
   `tools/bump_version.py`, `tools/classify_bump.py`.
   Канонический inventory — таблица в `tools/README.md` (advisory `tools-inventory`).

### Focus Areas

- Форма элемента (SUBJ-001): skill vs subagent vs связка — с опорой на требование
  прав записи (subagent в этой конфигурации не пишет `WIP.md`, §1.9) и на то, что
  Ассистент по природе — оркестратор, а не источник знаний.
- Разрешение sole-writer конфликтов (SUBJ-002): как совместить «учёт ведёт
  Ассистент» с «sole writer = оркестратор» без создания второго писателя и без
  обхода append-only инструмента.
- Граница с CA-1/CA-2/CA-3 (SUBJ-006): Ассистент готовит бриф и сценарий —
  не подменяет же ли он Role Analyzer (CA-2) и Clarifier (CA-3)?
- Правила оператора (SUBJ-004): вынос vs ссылка по-канону; механизм передачи в
  промт Консилиума без нарушения single-owner и без доктринального дублирования.
- Экономия и простота (Maximum simplicity, AGENTS.md §2): какие функции реально
  нужны сегодня и что остаётся у оркестратора; не является ли элемент преждевременной
  машинизацией отсутствующего code-Moderator'а.
- Носитель определения (SUBJ-007): spec+guide vs implementation-only; стоимость
  поддержки и аудит (`check_all.py`).
- Приёмка: что именно должно измениться в репозитории после реализации
  (файлы, секции AGENTS.md, инструменты) и как это проверяется.

### Questionnaire per Role

**Architect:**
- Q1: SUBJ-001 — skill, subagent или связка? Обоснуй выбором точки
  «кто держит контекст и права записи», ссылаясь на прецедент Selector
  (skill-обёртка + subagent) и на запрет subagent-записи в `WIP.md`.
- Q2: SUBJ-002/006 — как вписать Ассистента в модель «оркестратор ↔ сервисные
  агенты ↔ Moderator», не создавая второй центр управления и не размывая
  sole-writer правила (backlog — только `extract_project_findings.py`)?
- Q3: SUBJ-007 — где канонический дом определения (spec vs skill vs AGENTS.md)
  по правилу sole owner?

**Reliability & Security Specialist:**
- Q1: SUBJ-003 — failure modes подготовки запусков: бриф с неверным пином,
  запуск без материализации движка, правка `draft/` внутри активной dogfood-сессии
  (arbiter rules 3/4), потеря WAL-пара. Какие проверки Ассистент обязан выполнять
  как guard, а какие — только advisory?
- Q2: SUBJ-004 — риск «своего» промта оператора-правил: рассинхрон с §6.1
  (доктринальное дублирование) и prompt-injection вектор через содержимое backlog/WIP,
  которое Ассистент читает и пересказывает ролям. Нужен ли карантин/класс доверия?
- Q3: SUBJ-002 — риск phantom-progress и fabricated-учёта (закрытая задача без
  коммита, «обновлено» без изменений). Какой детерминированный контроль применим
  (прецеденты: guarantee-marker, brief-header, wal-vs-guard)?

**Human-Centric Designer:**
- Q1: SUBJ-003/005 — когнитивная нагрузка оператора: что Ассистент должен
  приносить готовым (одна строка pre-flight? еженедельная сводка?), а что
  оператор должен решать сам; как избежать «ещё одного окна, которое надо читать».
- Q2: SUBJ-004 — как должны выглядеть правила оператора на выходе: нужен ли
  единый формат статус-строки и расшифровки идентификаторов; что делать, когда
  Ассистент и роли говорят с оператором по-разному.
- Q3: SUBJ-007 — сколько документации нужно оператору по Ассистенту (guide-строка?
  отдельный guide?) против стоимости её поддержки.

**Operations Engineer:**
- Q1: SUBJ-002/005 — какой минимальный рабочий набор функций рентабелен сегодня
  (учёт WIP/backlog, очередь `deferral_expires`/reopen_criteria, guide-stale
  сводка, prep-брифов) и что приносит убыток от сложности (Maximum simplicity).
- Q2: SUBJ-006 — что делать, если Ассистент доступен не во всех сессиях
  (частичная доступность skill'а); нужна ли деградация «как сегодня» (оркестратор
  сам ведёт учёт) и как обнаружить, что Ассистент не сработал.
- Q3: SUBJ-003/006 — наблюдаемость и стоимость: телеметрия вызовов Ассистента
  (прецедент счётчиков `tokens_used`/`files_read` у Selector), связь с R4
  cost-baseline строкой в consensus-doc.

### Output Limits
- Maximum findings per role: **[5–7]**
- Maximum recommendations per role: **[3–5]**
- Maximum open questions per role: **[2–3]**
- Total output: **[~150 lines]** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Классификация Moderate → **1 round** (оператор может продлить до 2 при появлении
  новых позиций).

### Analyzer Settings

- **analyzer_enabled:** true
- **enable_clarification_pass:** false
- **ca3_skipped:** false
  (pass не задумывался → строка skip не требуется; trace не нужен)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: проектирование нового сервисного элемента, затрагивающего 3+ носителя
(`protocol-core` §Service Agents, `documentation-rules` §6.1, AGENTS.md §1.6/§1.7/§1.9,
`tools/` inventory), с явнымиsole-writer конфликциями, но без изменения
операционного регламента и без правки `fallback/` (frozen).

### Extended Role List (from analyzer or manual)

- **Operations Engineer** — эксплуатационная рентабельность набора функций,
  деградация при недоступности элемента, наблюдаемость и стоимость
  (обоснование: `review-analyzer.md`).
