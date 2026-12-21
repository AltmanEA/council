# Session Task Brief — sess-v4-zone1-modea

PRE-FLIGHT · sess-v4-zone1-modea · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope
(orchestrator ritual, 2026-12-21: Mode A — council conducted BY the v3 engine .engine/v3.0.0 (gen_engine.sh v3-latest, check_engine_sync OK v3.0.0@3b7ea067) · engine index.md present · gate preflight не требуется (не gate-окно) · draft-guard b31ab46abe45685d стабилен, draft/ чист; draft/ — объект обсуждения, не правится)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (сессия не gate-окна; вердикт засчитывания окна — за отдельной gate-сессией арбитра)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Закрыть Mode A-зону протокольного догфуд-пробега Зоны 1 (WIP): провести совет, **ведомый движком v3** (`.engine/v3.0.0/index.md` — операционная редакция протокола), где **объектом обсуждения** выступает консолидированное пост-gate расписание: три реестра окна G (1–9, 10–15, поправки [A10]–[A15] + класс G3-R1…R4) должны быть сведены в **единый план пачки правок `draft/` после PASS арбитра** — со слоем-разметкой (draft-пачка / implementation / tools-контур), зависимостями (что обязано идти до freeze-5) и кандидатами на отбрасывание. Сессия демонстрирует работоспособность Mode A (совет на v3-движке о черновике) и даёт оператору отсортированный план; правки `draft/` запрещены (окно заморожено до вердикта арбитра; пачка — только после).

### Focus Areas
- [F1] **Сведение реестров в пачку**: позиции 1–9 (реестр согласованности, consensus-doc сессии 1), 10–15 (догфуд хелперов, сессия 2), [A10]–[A15]+G3-R1…R4 (трение, сессия 3; stale-часть П.0 уже исполнена коммитом `c4f7c5a`). Убрать дубли (например, cross-reference гниль встречается в 1–9 п.6 и в отзывах сессии 2), разметить слой каждого фикса, проставить порядок: что должно войти в freeze-5 пачку, что — отдельным tools-циклом, что — операторской правкой implementation-слоя.
- [F2] **Зависимости и порядок**: pattern-set предикат (A11) должен ПРЕДШЕСТВОВАТЬ легитимизации ручной подстановки в прозе (конвергенция R&S сессии 3); секция «Ритуальные команды и формы» в COPY-ME обоих шаблонов — один синхронный коммит; guard_hash.sh и presence-предикат — tools-контур вне draft-пачки. Есть ли скрытые зависимости (например, таблица WAL-словаря в index.md ← реестр 10 ← порядок starter-ritual G3-R2)?
- [F3] **Mode A-демонстрация**: ведёт ли текст v3-движка (operational протокол v3.0.0) эту сессию без импровизаций оркестратора (шапка `MODE: dev-engine`, `arbiter: n/a (reason)` — легальны ли по v3-канону)? Где v3-текст не покрывает usage «совет о черновике v4» (bridge-места для цикла v4)?
- [F4] **Кандидаты на отбрасывание**: какие позиции реестров не стоят места в пачке (косметика, уже закрытая, или «фикс ради фикса»)? Аргументированный cut с сохранением traceability (арбитр видит cut).

### Questionnaire per Role

**Architect:**
- Q1: По F1/F2: дай разрез пачки по слоям (draft/freeze-5 · tools-контур · implementation) с зависимостями — в каком порядке коммиты сохраняют инварианты (синхронность COPY-ME, sole-owner словаря WAL)?
- Q2: По F3: покрывает ли v3-протокол usage «dev-engine совет о draft v4»? Какие bridge-дефекты v3-текста увидеть в Mode A-прогоне (для будущего v4-текста)?

**Reliability & Security Specialist:**
- Q1: По F1/F4: какие позиции пачки при неверном порядке починки создают new failure modes (легитимизация подстановки до предиката; носитель форм до словаря)? Минимальный безопасный порядок — назови.
- Q2: По F2: presence-предикат и guard_hash.sh — где ложная уверенность (predicate green ≠ truth)? Какие позиции честнее оставить оговоркой, чем предикатом?

**Human-Centric Designer:**
- Q1: По F3: где новичок-оркестратор в Mode A (только v3-движок) спотыкается о v3-терминологию/шапку при обсуждении v4-объекта? Одна строка-мост где?
- Q2: По F4: какие позиции реестров для живого оператора — шум (отбросить сtrace), а какие — «мелкие, но болючие» (оставить первыми)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Medium task: **1 round**

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false` (meta-task exemption — совет о регламенте/пачке регламентных правок, `session-complexity-threshold.md` §Meta-task Exemption; ролей не меняем)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — совет о регламентной пачке (meta-task exemption; прецедент сессий 1–3 окна G).

### Task Complexity Assessment

**Classification:** Moderate — 1 раунд обсуждения. Rationale: сведение трёх готовых реестров в план с разметкой слоёв, без изменений.

### Extended Role List
(пусто — base set Core)

---

### Subject List
- `SUBJ-001`: единая пачка пост-gate правок (сведение 1–9 / 10–15 / [A]+[G3-R]) — слой-разметка и порядок
- `SUBJ-002`: зависимости коммитов (предикат до прозы; синхронный COPY-ME; tools vs draft слои)
- `SUBJ-003`: Mode A-прогон на v3-движке (шапка dev-engine/arbiter n/a; bridge-дефекты v3-текста)
- `SUBJ-004`: cut-лист (отбрасываемые позиции с traceability)

### Additional Context / Constraints
- Черновик заморожен на пине `draft-freeze-4 @ 1759b5ba327db6ce84bb3c0ac5f4d6f1ecc8aeb0`; правки `draft/` запрещены до вердикта арбитра (правила 3/4 `arbiter-gate-rules.md`); эта сессия — НЕ gate-окно (вне квоты), Mode A по AGENTS.md §1.8.
- Ведущий текст сессии — `.engine/v3.0.0/index.md` (операционный v3); `draft/` — объект обсуждения (данные).
- Реестры (данные): `sessions/sess-v4-gate-1-docsep/consensus-doc.md` (1–9), `sessions/sess-v4-gate-2-dogfood/consensus-doc.md` (10–15), `sessions/sess-v4-gate-3-friction/consensus-doc.md` ([A10]–[A15], G3-R1…R4, носитель-раздел).
- Исполнено заранее (не вносить в пачку повторно): реплей `rehearsal-plan.md` v2.2.0 (коммит `c4f7c5a`, G3-R1/R4).
- Режим: оркестратор — резервный модератор; вердикт засчитывания gate-окна — за арбитром (правило 9); эта сессия засчитывается в закрытие Mode A-зоны Зоны 1 (WIP), не в квоту окна.
