# Session Task Brief — Selector Non-Fallback Guarantee Contract (A4)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **backlog_id:** — (action item A4 из consensus `sess-selector-documenter-implementation-strategy`, не backlog-запись)

### Session Goal
Сформулировать и принять BLG-кандидат (project-wide finding): контракт machine-enforced гарантий Селектора для non-fallback runtime — чтобы запись прошла promotion gate (`tools/extract_project_findings.py`) и закрыла action item A4.

### Focus Areas
- Состав гарантий, подлежащих machine-enforcement в non-fallback runtime (бюджеты токенов/файлов, SHA-256 верификация манифеста, валидаторы формата audit-записей — см. A2/A3 уже реализованные в fallback-обвязке).
- Граница «Layer-2 adapter code»: что именно кодируется (адаптер поверх Layer-2 core), а что остаётся prose-политикой / LLM self-monitored.
- TBD-пункты из предыдущего консенсуса: контракт SHA-256 audit-модуля (вход/выход/хранение) — включать ли в формулировку BLG или оставить открытым вопросом записи.
- Формулировка находки для project-scope строки: summary ≤80, impact ≤60, severity, subjects — запись должна пережить validation в extract tool и дедуп-проверку против BLG-sess-sel-1/2 (не быть их near-duplicate ≥0.7 overlap).
- Соблюдение принципа BLG-sess-sel-2 («гарантия без вызывателя = sunk cost»): контракт регистрируется как обязательство на момент появления runtime-потребителя (code-Moderator), НЕ как приглашение писать код сейчас.

### Questionnaire per Role

**Architect:**
- Q1: Какие границы контракта (модуль/интерфейс/данные) должна задавать запись, чтобы контракт не превратился в спецификацию всей кодовой реализации до появления потребителя?
- Q2: Как соотносится этот контракт с отложенной специкой библиотечного интерфейса (A5) — дублирование или разделение ответственности?

**Reliability & Security Specialist:**
- Q1: Какие из гарантий A2/A3 (телеметрия, маркеры гарантий) без machine-enforcement в non-fallback runtime воспроизведут класс отказа «false enforcement claim» (BLG-sess-sel-1)?
- Q2: Достаточно ли формулировка BLG фиксирует stopping criterion (ссылка на критерий 3-консилиумов), или запись должна включать его текст?

**Human-Centric Designer:**
- Q1: Будет ли будущий реализатор (или арбитр) по одной строке BLG понимать, что именно от него требуется, без чтения двух консенсус-документов?
- Q2: Не создаёт ли регистрация контракта ложного ощущения «enforcement уже спроектирован» (риск доверия, тот же класс, что BLG-sess-sel-1)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Moderate task: **1 round**

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false` — расшинная роль (Operations Engineer) принята оператором по релевантности (runtime-потребитель, sunk-cost принцип BLG-sess-sel-2); полная analyzer-процедура опущена как избыточная для узкой задачи.
- **enable_clarification_pass:** `false` — бриф производен от уже уточнённого консенсуса (CA-3 проведён в родительской сессии).
- **ca3_skipped:** `false` (pass не предусматривался)

### Task Complexity Assessment

**Classification:** Moderate — один артефакт-находка; C1 частично (planned-architecture семантика), но нет C2 (нет необратимого sequencing) и нет полноценного C3 (позиции опираются на готовый консенсус).

Rationale: регистрация BLG-кандидата по ранее согласованному плану (шаг 1–2 принятого плана 4 шагов).

### Extended Role List

- `Operations Engineer`: контракт привязан к появлению runtime-вызывателя (code-Moderator); sunk-cost принцип BLG-sess-sel-2 — операционная перспектива обязательна (решение оператора, прецедент родительской сессии).

---

### Subject List
- `SUBJ-001`: состав и форма контракта machine-enforced гарантий Селектора для non-fallback runtime
- `SUBJ-002`: граница Layer-2 adapter code (что кодируется vs остаётся prose/self-monitored)
- `SUBJ-003`: SHA-256 audit-модуль (вход/выход/хранение) — включать в контракт записи или оставить TBD

### Additional Context / Constraints
- Предыдущий консенсус: `sessions/sess-selector-documenter-implementation-strategy/consensus-doc.md` (A4, Open Questions, stopping criterion, план 4 шагов).
- Активные BLG этой же сессии: BLG-sess-sel-1 (critical, маркировка гарантий — A3 уже выполнен), BLG-sess-sel-2 (high, sunk-cost принцип). Новая запись НЕ должна быть их near-duplicate.
- Селектор сегодня: skill + subagent + python Layer-2 core (`docs/spec/selector/index.md` v0.8.0, Guarantees matrix добавлена A3).
- Регистрируемая запись рождается как project-scope Action Item с provenance-run; валидируется `tools/extract_project_findings.py` (summary ≤80, impact ≤60, subjects 1–3 SUBJ-NNN, hash sha256:<64hex).
- Доля BLG-нумерации: префикс `sess-sel` продолжит нумерацию (следующий ID `BLG-sess-sel-3`).
- Запрет: не инициировать код Layer-2 adapter в рамках этой задачи — только регистрация обязательства (BLG-sess-sel-2).
