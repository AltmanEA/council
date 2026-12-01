# Session Task Brief — Opening v3 Consilium (also A1 validation council V1)

> `MODE: dev-engine` — движок v2.0.0 (Mode A: консилиум ведётся v2-движком; `draft/` — объект обсуждения, не регламент). Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-opening-consilium

### Session Goal
Определить **скоуп и приоритеты цикла разработки v3**: какие из кандидатов попадают в v3-цикл, в каком порядке, что необходимо для готовности к gate/switch-over. Итог — принятый план-дорожная карта v3 (набор action items / консенсус), а не реализация.

Эта сессия **одновременно засчитывается как валидационный консилиум Селектора V1** (action item A1, piggyback-схема, consensus `sess-selector-documenter-implementation-strategy`) — см. §A1 Validation Overlay ниже.

### Focus Areas
- Скоуп цикла: что входит в v3, что остаётся за скоупом (Maximum simplicity, «default = deletion»).
- Класс отказов crash-resume / атомарности мульти-фазного создания артефактов (BLG-sess-swi-1; skeleton A-2 из post-window fix plan).
- Класс «registered-not-enforced» (BLG-sess-swi-3) + остаточные gate-window medium/low находки + R#1 находки F1–F3 (brief-header `pin:` carrier, purpose-marker guard, pin-vs-brief coherence).
- Дефект engine-skeleton MODE/pin (BLG-sess-swi-2) — фикс vs приёмка как известной цены.
- code-based Moderator (§1.5) — входить ли в v3 или остаться в fallback-режиме; критерий «появился runtime-потребитель» (BLG-sess-sel-2).
- Соблюдение принципов: Maximum simplicity, Code over instruction, Evolution stance, never-gating.

### Subject List
- `SUBJ-001`: Скоуп и приоритизация v3-цикла (какие кандидаты входят, порядок, критерий gate-готовности).
- `SUBJ-002`: Класс crash-resume / атомарности артефактов (BLG-sess-swi-1, skeleton A-2).
- `SUBJ-003`: Класс registered-vs-enforced (BLG-sess-swi-3, gate medium/low, R#1 F1–F3).
- `SUBJ-004`: code-based Moderator — объём в v3 vs продолжение fallback (BLG-sess-sel-2).

### Questionnaire per Role

**Architect:**
- Q1: Каковы границы v3-скоупа — какие кандидаты образуют связный цикл, а какие следует отложить, чтобы не нарушить Maximum simplicity?
- Q2: Как соотносятся классы swi-1/swi-3 — общий корень или независимые треки? Что становится точкой раскола плана?

**Reliability & Security Specialist:**
- Q1: Какие failure modes (crash-resume atomicity, registered-not-enforced) обязаны быть закрыты **до** gate, а какие допустимо нести как известный риск?
- Q2: Делает ли вхождение code-Moderator в v3 выигрыш по надёжности бо́льшим, чем риск преждевременного кода (BLG-sess-sel-2)?

**Human-Centric Designer:**
- Q1: Сможет ли оператор по дорожной карте v3 отличить «обязательное до gate» от «отложенного» без чтения исходных консенсусов?
- Q2: Не перегружает ли одновременное обсуждение четырёх классов находок процесс принятия решения?

**Operations Engineer:**
- Q1: Какова операционная цена держать v3 в fallback-режиме (замороженный Moderator) против включения кода?
- Q2: Достаточен ли piggyback-режим валидации Селектора (эта сессия = V1) или нужен отдельный стресс-контур (V3)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines**

### Expected Discussion Rounds
- Complex task: **до 2 раундов** + targeted resolution при необходимости.

---

## Analyzer Settings
- **analyzer_enabled:** true
- **enable_clarification_pass:** true
- **ca3_skipped:** false

### Task Complexity Assessment
**Classification:** Complex — C1 (семантика planned-architecture / скоупа цикла), C2 (приоритизация частично необратима: определяет, что кодится в v3), C3 (4 перспективы: scope, crash-класс, enforcement-класс, runtime).

Rationale: cycle-scoping decision across crash-resume, enforcement, and Moderator tracks.

### Extended Role List (from analyzer)
- **Operations Engineer**: fallback-vs-code运营成本, cadence dogfood/валидации, последствия frozen Moderator для v3.

---

## A1 Validation Overlay (this session = V1, piggyback)

Эта сессия проводится **штатно** (никакого отдельного «тест-режима»); Селектор выступает обычным ретривером контекста по brief. Сверх обычного протокола оркестратор **после** завершения сессии фиксирует evidence валидации:

1. **Телеметрия:** из audit-файлов Селектора секция `## Telemetry` — `tokens_used`, `files_read`, `audits_written`, `manifest_sha256_verified` по каждому вызову за сессию.
2. **Атрибуция фактов:** выборочная проверка фактов Селектора, попавших в brief/consensus; счётчик инцидентов класса `fabricated fact` / `wrong source attributed` (цель — **0**, критично).
3. **Аномалии:** budget overrun (>8K токенов или >40 файлов на вызов), дрейф манифеста между `discover()` и чтением, незаверенный `manifest_sha256`.
4. **Регистрация:** создать/дополнить ledger-запись `BLG-sess-selector-evidence` в `backlog/project-backlog.md` — **через штатный канал** (extract tool / Documentation Worker с операторским approve, как остальные BLG), не ручным редактированием. Поля: номер консилиума (V1), телеметрия, счётчик атрибуции, аномалии, промежуточный статус (валидация 1/3).

Критерий остановки (для справки, проверяется только после V3): 0 fabricated/wrong-source · нет unresolved medium+ за последние 2 сессии · V3 = стресс-тест.

## Operator Clarifications (CA-3, Brief v2 — authoritative)
- **brief_version:** 2 · **pre_phase_0:** complete · ca3 trace: `service-agents/ca3-clarify.jsonl`
- **Q1 (swi-1 ↔ swi-3):** ДВА НЕЗАВИСИМЫХ ТРЕКА — crash-атомарность записи артефактов (swi-1) и registered-vs-enforced (swi-3) не сводятся к общему корню; планируются как отдельные работы.
- **Q2 (BLG-sess-sel-2 runtime consumer):** триггер (a planned / b programmatic caller / c volume) не зафиксирован; факт: потребитель ПОКА НЕ ПРОИЗОШЛО ни по одному варианту → SUBJ-004 (code-Moderator / Layer-2 adapter) остаётся ОТЛОЖЕННЫМ (consumer-gated). Сам Селектор в fallback используется штатно — запрета нет.
- **Q3 (gate-критерии):** преждевременно — до завершения v3 далеко. Gate-критерии НЕ переопределяются (amendment правил не делаем). Тriage must-close-vs-defer по gate ОТЛОЖЕН; приоритет — наполнение скоупа новыми идеями и другая работа.
- **Q4 (форма roadmap):** a — размеченная карта: явные зоны «Блокирует gate» / «Отложено», каждая позиция с тегом, навигируемо без чтения исходных консенсусов.
- **Q5 (вес V1-валидации):** V1 подтверждает только базовую чистоту (0 fabricated/wrong-source + телеметрия в бюджете); право поднять A6-код даёт только V3 (стресс-тест).

## Additional Context / Constraints
- Предыдущий консенсус: `sessions/sess-selector-documenter-implementation-strategy/consensus-doc.md` (план 4 шагов, stopping criterion, piggyback-схема в `WIP.md` A1).
- Кандидаты v3 (из `WIP.md`): BLG-sess-swi-1/2/3, post-window fix plan (A-2/A-3, L31 manifest enrichment), gate-window medium/low class, R#1 F1–F3, code-based Moderator (§1.5).
- Активные BLG: BLG-sess-sel-1 (critical; A3 выполнен, закрытие за оператором), BLG-sess-sel-2 (high), BLG-sess-swi-1/2/3 (open), BLG-sess-fix-1..7.
- Mode A engine materialization перед стартом: `bash tools/gen_engine.sh v2-latest` затем `python3 tools/check_engine_sync.py`; forward-port аудит: `python3 tools/check_forward_port.py --base v2-stable --source HEAD --path fallback/ --branch v3-dev --against draft/`.
- Запрет: не инициировать code-Moderator / Layer-2 adapter код в этой сессии — только скоуп и обязательства (BLG-sess-sel-2).
