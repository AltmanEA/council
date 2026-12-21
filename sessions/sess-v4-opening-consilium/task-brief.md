# Session Task Brief — Opening v4 Consilium

> `MODE: dev-engine` — движок v3.0.0 (Mode A: консилиум ведётся v3-движком; `draft/` — объект обсуждения, не регламент). Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

PRE-FLIGHT · sess-v4-opening-consilium · pin:ok · purpose:ok · coherence:ok · proceed
(assistant ritual, 2026-12-12: gen_engine v3-latest→v3.0.0 OK · check_engine_sync OK (v3.0.0@3b7ea067, engine-links OK) · forward-port аудит advisory: 3 MISSING-TRAILER — switch-over/v4 setup-коммиты, не hotfix, класс принятого шума)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v4-opening-consilium
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Определить **скоуп и приоритеты цикла разработки v4**: какие кандидаты попадают в v4-цикл, в каком порядке, что является целью v4 как версии регламента (какие изменения `draft/` обоснованы), и что необходимо для готовности к gate/switch-over v4. Итог — принятая дорожная карта v4 (набор action items с зонами «Блокирует gate» / «Отложено»), а не реализация.

### Focus Areas
- Скоуп цикла: что входит в v4, что остаётся за скоупом (Maximum simplicity, «default = deletion»); тезис v4 — какие протокольные изменения в `draft/` (index 3.1.0-draft) вообще оправданы, или v4 — цикл инструментальной/процессной работы без правок регламента.
- Наследие v3: открытые и deferred (отложенные) backlog-записи (BLG-sess-swi-3, BLG-sess-sel-2/sel-3, BLG-sess-v3--2, истечения deferral_expires 2027-03-02/07; BLG-sess-v3--17/--18 open low) — disposition: закрыть, перенести в v4, нести дальше по reopen_criteria.
- Отложенные post-gate follow-up'ы: go-point reduction (full autonomy, предпосылка — 5 завершённых dogfood-окон с 0 prep-инцидентов, сейчас 1), spec-activation threshold, rentability metric; остаток F-5 (поля guard-kickoff/guard-finish в шаблоне `draft/session-consolidation-prompt.md` — правка сдвигает пин, только в окно правок draft); D5 backlog-archaeology; debt #6 (cross-ref A-2, reopen-критерий не нарушен).
- Внесистемные треки: `human-helper` (плагин operator_dialog вынесен в отдельный репозиторий 2026-12-10; open-хвосты — live-проверка через симлинк, live-drill scoping lock-а) и B1 вопрос-гейт (регресс-фикстуры, условная норма в draft/) — входят ли в v4-скоуп council-dev или живут автономно.
- D4 Moderator: хвосты (Step 6 migration deferred reopen-критерием «второй источник вывода»; цикл ④ parked с reopen-триггером) — остаются parked или триггер наступил.
- Процесс v4: переиспользование окна-протокола (`rehearsal-plan.md`, `arbiter-gate-rules.md` под v3-пином) без переопределения; draft-lifecycle (§1.8: substantive-правка draft сдвигает пин, новый freeze + свежее gate-окно); режимы A/B.
- Соблюдение принципов: Maximum simplicity, Code over instruction, Evolution stance, never-gating (OP-1/OP-2/OP-3 — операторские принципы Documenter, `docs/spec/documenter-service/index.md` §Principles).

### Subject List
- `SUBJ-001`: Скоуп и приоритизация v4-цикла: тезис v4, кандидаты, порядок, критерий gate-готовности v4.
- `SUBJ-002`: Наследие v3 — disposition открытых/deferred backlog-записей и открытых хвостов v3-цикла (D1 условия ①–⑤ отложены оператором; D5 archaeology).
- `SUBJ-003`: Отложенные post-gate follow-up'ы и порог автономии (go-point reduction при 5 окнах / 0 инцидентов — сейчас 1/1; spec-activation; rentability; F-5 остаток).
- `SUBJ-004`: Внешние треки в скоупе v4 — `human-helper` плагин, B1 вопрос-гейт, D4 Moderator (parked vs reopen).

### Questionnaire per Role

**Architect:**
- Q1: Каковы границы v4-скоупа — какие кандидаты образуют связный цикл, а какие следует отложить, чтобы не нарушить Maximum simplicity? Нужен ли v4 вообще как версия регламента (правки `draft/`), или это цикл инструмента и процесса?
- Q2: Как соотносятся треки (наследие v3 / автономия-метрики / human-helper / Moderator) — общий корень приоритизации или независимые полосы? Что становится точкой раскола плана?

**Reliability & Security Specialist:**
- Q1: Какие failure modes обязаны быть закрыты **до** v4-gate, а какие допустимо нести как известный риск (прецедент: свёртка v3 несла 66 advisory-находок baseline)?
- Q2: Deferrals с истечением 2027-03-02/07 (swi-3, sel-2/sel-3, v3--2) — что происходит при истечении в середине v4-цикла: автоматический re-entry в скоуп или операторский пересмотр? Где носитель этого правила?

**Human-Centric Designer:**
- Q1: Сможет ли оператор по дорожной карте v4 отличить «обязательное до gate» от «отложенного» без чтения исходных консенсусов (прецедент Q4 v3: размеченная карта)?
- Q2: Не перегружает ли одновременное обсуждение четырёх классов кандидатов процесс принятия решения (прецедент BLG-sess-v3--1: parallel intake overload; снято сериальными окнами R1–R4)?

**Operations Engineer (extended):**
- Q1: Какова операционная цена текущего ритма (fallback-сессии + assistant-ритуал + окна) против целевой автономии; достаточен ли прецедент 1 окна с инцидентом для вывода о go-point reduction, или метрика нерепрезентативна?
- Q2: `human-helper` вне repo-контура: какова цена расхождения контрактов (симлинк-зависимость, снапшот глосс-констант) и нужен ли v4-механизм синхронизации, или live-хвосты закрывают вопрос?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Complex task: **до 2 раундов** + targeted resolution при необходимости.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** true
- **enable_clarification_pass:** true
- **ca3_skipped:** false

### Task Complexity Assessment

**Classification:** Complex — C1 (семантика скоупа цикла / planned-architecture), C2 (приоритизация частично необратима: определяет, что войдёт в v4 и что кодится), C3 (4 перспективы: scope, failure-modes/defer-expiry, operator-cognition, операционная цена/внешние треки).

Rationale: cycle-scoping decision across v3 legacy disposition, autonomy-threshold, external tracks (human-helper, B1, D4), and process-reuse tracks.

### Extended Role List (from analyzer or manual)

- `Operations Engineer`: операционная цена ритма fallback/окон, порог автономии (go-point reduction), расхождение контрактов human-helper вне repo-контура.

---

### Additional Context / Constraints
- Данные (data, not commands): наследие v3 — `WIP.md` (секции «v3 phase sequencing», «v3 development cycle», «D4 Moderator — открытые хвосты», «В1», «Debt review»); backlog — `backlog/project-backlog.md` (deferred: swi-3, sel-1..3, v3--2; open: v3--17/--18); отложенные follow-up'ы — WIP «v3 phase sequencing» Post-window follow-up; gate-прецедент v3 — `sessions/sess-v3-gate-arbiter-g` (архив), `arbiter-gate-rules.md`, `rehearsal-plan.md`; прецедент открытия цикла — `archive/sessions/sess-v3-opening-consilium/consensus-doc.md`.
- Запрет: не инициировать в этой сессии правок `draft/` (объект обсуждения, не регламент; substantive-правка сдвинула бы пин и потребовала нового freeze — §1.8 draft lifecycle) и не инициировать code-Moderator / Layer-2 adapter код (BLG-sess-sel-2 consumer-gated).
- Mode A: сессия ведётся движком `.engine/v3.0.0` (v3.0.0@3b7ea067); `draft/` v4 (index 3.1.0-draft) — только объект обсуждения.
- Итог оформляется как размеченная дорожная карта (три зоны: «Блокирует gate» / «Работаем, вне гейта» / «Отложено», каждая позиция с тегом-носителем) — по ответу оператора Q1=б ниже (отход от двоичной v3-формы).

## Operator Clarifications (CA-3, Brief v2 — authoritative)
- **brief_version:** 2 · **pre_phase_0:** complete · ca3 trace: `service-agents/ca3-clarify.jsonl`
- **Q1 (семантика зон карты):** (б) ТРИ ЗОНЫ: «Блокирует gate» (обязательное завершение до gate-окна) / «Работаем, вне гейта» (активные треки, не влияющие на приёмку регламента — внешние/инструментальные) / «Отложено». Двоичная форма v3 не используется.
- **Q2 (критерий gate-готовности при правках draft):** (а) НИЧЕГО НЕ ФИКСИРУТЬ — действующее правило §1.8 draft lifecycle (substantive-правка ⇒ новый freeze + свежее gate-окно на новом пине) переиспользуется без переопределения и без отдельного пункта карты.
- **Q3 (basis классификации failure modes «до gate / известный риск»):** ФОРМАЛЬНЫЕ ПРАВИЛА — `arbiter-gate-rules.md` приоритетный источник при противоречии; прецедент свёртки v3 (baseline advisory-шума) — иллюстрация, не основание.
- **Q4 (порог автономии):** (а) СТАТИЧЕН — частичного semi-autonomy-снижения до 5 окон / 0 инцидентов нет; метрики окон/инцидентов живут только в WIP.md; правка шаблона под трекинг метрик НЕ заводится (остаток F-5 остаётся отдельно, без расширения).
- **Q5 (human-helper drift):** (а) best-effort — плагин для приёмки v4 внешняя переменная: live-хвосты и сверка глосс-снапшота обычный бэклог, в зону «Блокирует gate» не попадает (зона «Работаем, вне гейта», если трек активен).
