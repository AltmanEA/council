# Session Task Brief — sess-v4-op-control

PRE-FLIGHT · sess-v4-op-control · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope
(orchestrator ritual, 2026-12-21: контрольная сессия switch-over шага 7.4 — операционный workspace `council/`, branch `main`; движок `.engine/v4.0.0` материализован `bash tools/gen_engine.sh v4.0.0` (источник — операционный `fallback/`), `check_engine_sync.py --engine-dir .engine/v4.0.0 --ref v4.0.0` OK (peel `5b6650fe`), `index.md` present, `engine-links: OK`)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council
- **MODE:** operational/v4.0.0
- **engine:** v4.0.0@5b6650f
- **arbiter:** n/a (операционная сессия, не gate-окно)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце — блок терминов ≤8 строк; норма `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Контрольная сессия switch-over (шаг 7.4 процедуры `switch-over-procedure.md`, replay v4): провести ОДНУ реальную операционную сессию на v4 из корня `council/`, чтобы подтвердить работоспособность операционного регламента v4.0.0 на себе (само-референсная проверка: сессия ведётся текстом `fallback/index.md` v4.0.0, баннер/хелперы/шапка которого — предмет проверки). Провал ⇒ решение оператора: точечный фикс + повтор или откат Appendix A (`switch-over-procedure.md`, якорь `33a926c` / `v3-stable`).

### Focus Areas
- [F1] Шапка и режим: канон `MODE: operational/v4.0.0` + `engine: v4.0.0@<sha>` — исполнимы ли предписания движка (`fallback/index.md` §Brief header, §Starter Ritual) без импровизации оркестратора в первом же operational-прогоне.
- [F2] Хелперы после переключения: `session-task-brief-template.md`, `session-consolidation-prompt.md`, `session-complexity-threshold.md`, `koda-execution-mode.md` — operational-строки (шаг 7.1) резолвятся, self-указатели не битые, COPY-ME-блок применим к operational-сессии (где арбитр не нужен).
- [F3] Регламент на себе: фазы 1–5, WAL-ритуал, лимиты отзыва — проходимы текстом v4.0.0 без обращений к dev-слою (`draft/`, `.engine/draft-freeze-4` недоступны/не релевантны).

### Questionnaire per Role

**Architect:**
- Q1: По F1/F2: образует ли операционный комплект (index + 4 хелпера, баннеры v4.0.0) единую непротиворечивую машину для operational-сессии? Где self-указатели/режимы разошлись после switch-over (banner-precedent `c245b92` v3 — эталон)?

**Reliability & Security Specialist:**
- Q1: По F1: failure mode operational-прогона: что сломается тихо (предикаты `tools/check_all.py` vs operational-шапка `arbiter: n/a`)? Критично ли для go-live или пачка v5?

**Human-Centric Designer:**
- Q1: По F2/F3: видит ли оркестратор-новичок из хелперов, как заполнить operational-шапку (COPY-ME vs n/a-арбитр) без чтения трёх сторонних файлов? Одна строка где?

### Output Limits
≤7 findings / ≤5 recommendations / ≤3 open questions / ~150 lines на роль.

### Expected Discussion Rounds
- Medium task: 1 round.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** `false` (meta-task exemption — самопроверка регламента, `session-complexity-threshold.md` §Meta-task Exemption)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — контрольная сессия регламента (прецедент `sess-v3-control-procfix` цикла v3).

### Task Complexity Assessment
**Classification:** Moderate — 1 раунд. Rationale: сверка операционного комплекта на живом прогоне, без изменений.

### Extended Role List
(пусто — base set Core)

---

### Subject List
- `SUBJ-001`: операционная шапка/режим (MODE operational/v4.0.0, engine pin, arbiter n/a)
- `SUBJ-002`: хелперы после шага 7.1 (operational-строки, самонаведение)
- `SUBJ-003`: проходимость фаз 1–5/WAL текстом v4.0.0

### Additional Context / Constraints
- Реестр находок — в consensus-doc; фиксы — только по подтверждённым дефектам (баннер v4.0.0), остальные — пачка v5 (`council-dev/sessions/sess-v4-zone1-modea/consensus-doc.md` T/D/C — соседняя пачка того же цикла, не трогать).
- Результат сессии записывается в `sessions/sess-v4-switch-over/consensus-doc.md` (слот шага 7.4) — после approve.
- Ведущий текст: `.engine/v4.0.0/` (замороженный снимок тега `v4.0.0`).
