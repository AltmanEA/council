# Session Task Brief — sess-v5-op-control

PRE-FLIGHT · sess-v5-op-control · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope
(orchestrator ritual, 2027-01-01: контрольная сессия switch-over шага 7.4 — операционный workspace `council/`, branch `main`; движок `.engine/v5.0.0` материализован `bash tools/gen_engine.sh v5.0.0` (источник — операционный `fallback/`), `check_engine_sync.py --engine-dir .engine/v5.0.0 --ref v5.0.0` → `engine-sync: OK | pin=v5.0.0@9205a99e current=9205a99e`, `engine-links: OK`; якорь отката зафиксирован ДО контрольной сессии: `v5.0.0` = `9205a99e13a6f7a7f32a4003129b7776537770fe`, live HEAD на входе = `8c1cf9d`)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** C:\workspace\council
- **MODE:** operational/v5.0.0
- **engine:** v5.0.0@9205a99
- **arbiter:** n/a (операционная сессия, не gate-окно)
- **rollback-anchor:** v5.0.0 = 9205a99e13a6f7a7f32a4003129b7776537770fe
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце — блок терминов ≤8 строк; норма `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Контрольная сессия switch-over (шаг 7.4 процедуры `switch-over-procedure.md`, replay v5; особое решение оператора 2027-01-01 — gate/dogfood/арбитр пропущены): провести ОДНУ реальную операционную сессию на v5 из корня `council/`, чтобы подтвердить работоспособность операционного регламента v5.0.0 на себе (само-референсная проверка: сессия ведётся текстом `fallback/index.md` v5.0.0, баннер/хелперы/шапка которого — предмет проверки). Провал ⇒ решение оператора: точечный фикс + повтор или откат (якорь `v5.0.0` @ `9205a99`).

### Focus Areas
- [F1] Шапка и режим: канон `MODE: operational/v5.0.0` + `engine: v5.0.0@9205a99` — исполнимы ли предписания движка (`fallback/index.md` §Brief header, §Starter Ritual, §Durable write contract) без импровизации оркестратора в первом же operational-прогоне; закрыты ли дефекты v4-контроля (routing-строка operational-шапки в хелперах, штамп §Mode dev-moderator, отсутствие operational COPY-ME).
- [F2] Хелперы после переключения: `session-task-brief-template.md`, `session-consolidation-prompt.md`, `session-complexity-threshold.md`, `koda-execution-mode.md` — operational-строки v5.0.0 резолвятся, self-указатели не битые, COPY-ME-блок применим к operational-сессии (где арбитр не нужен), нет остатков `draft/`-путей/версий после переименования `draft/` → `fallback/`.
- [F3] Регламент на себе: фазы 1–5, WAL-ритуал (включая Starter Ritual), лимиты отзыва — проходимы текстом v5.0.0 без обращений к dev-слою (`draft/` в workspace больше нет; `.engine/v5.0.0` — замороженный снимок тега).

### Questionnaire per Role

**Architect:**
- Q1: По F1/F2: образует ли операционный комплект v5 (index + 4 хелпера, баннеры/блоки v5.0.0, пути после `draft/`→`fallback/`) единую непротиворечивую машину для operational-сессии? Где self-указатели/режимы/строки COPY-ME разошлись после switch-over?

**Reliability & Security Specialist:**
- Q1: По F1/F3: failure modes operational-прогона v5: что сломается тихо (WAL-контракт/Starter Ritual/шапка task-brief, предикаты `tools/check_all.py` в т.ч. ca3-skipguard и проверка MODE)? Критично ли для go-live или follow-up?

**Human-Centric Designer:**
- Q1: По F2/F3: видит ли оркестратор-новичок из хелперов, как заполнить operational-шапку v5 (COPY-ME vs n/a-арбитр) и пройти WAL без чтения трёх сторонних файлов? Где минимальная форма?

### Output Limits
≤7 findings / ≤5 recommendations / ≤3 open questions / ~150 lines на роль.

### Expected Discussion Rounds
- Moderate task: 1 round.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** `false` (meta-task exemption — самопроверка регламента, `session-complexity-threshold.md` §Meta-task Exemption)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — контрольная сессия регламента (прецедент `sess-v4-op-control`, `sess-v3-control-procfix`).

### Task Complexity Assessment
**Classification:** Moderate — 1 раунд. Rationale: сверка операционного комплекта v5.0.0 на живом прогоне, без изменения документов.

### Extended Role List
(пусто — base set Core: Architect, Reliability & Security Specialist, Human-Centric Designer)

---

### Subject List
- `SUBJ-001`: операционная шапка/режим v5.0.0 (MODE operational/v5.0.0, engine pin v5.0.0@9205a99, arbiter n/a, якорь отката)
- `SUBJ-002`: хелперы после switch-over v5 (operational-строки v5.0.0, пути `fallback/`, самонаведение, COPY-ME)
- `SUBJ-003`: проходимость фаз 1–5 / WAL / Starter Ritual текстом v5.0.0

### Additional Context / Constraints
- Реестр находок — в consensus-doc; фиксы — только по подтверждённым дефектам операционного регламента v5.0.0, остальное — follow-up/backlog.
- Результат сессии записывается в `sessions/sess-v5-op-control/consensus-doc.md` и отмечается в `WIP.md` (шаг 4 раздела «Эксплуатационный релиз v5 особым решением — 2027-01-01»).
- Ведущий текст: `.engine/v5.0.0/` (замороженный снимок тега `v5.0.0` @ `9205a99`).
- Якорь отката зафиксирован ДО контрольной сессии (шаг 7.3): тег `v5.0.0` = `9205a99e13a6f7a7f32a4003129b7776537770fe`; live HEAD на входе = `8c1cf9d` (WIP-закрытие шага 3).
- Публикация (push) в origin — после вердикта контрольной сессии.
