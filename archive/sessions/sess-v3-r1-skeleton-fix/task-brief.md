# Session Task Brief — R1 Skeleton Fix Design (A-2 / swi-2 closure)

> `brief_version: 2` (CA-3 amendment 2026-12-01; v1 archived at `service-agents/brief-archive/v1.md`)

## Clarification Amendments (CA-3, operator-authoritative)
- **A1 (Q1):** перечень SUBJ-002 — компактная таблица «артефакт → фаза входа/выхода» с жёстким лимитом строк прямо в consolidation-скелете.
- **A2 (Q2):** скелет R1 явно резервирует именованные «слоты атомарности» на каждом фазовом переходе, куда R2 впишет WAL/rename-маркеры.
- **Q3 dismissed:** sanction-semantics остаётся как написано в rule 2 / ADJUDICATION-1, в скелет не привносится.
- **A4 (Q4):** скелет строго копирует текущий канон rule 2 (`dev-dogfood/...`); кандидат R-1 остаётся pending-freeze, в R1 не применяется (SUBJ-003 → решение: pending-freeze).
- **A5 (Q5):** копируемый сниппет — конкретное пример-значение + форматная пометка (не сырой `<pin>`-плейсхолдер).

> `MODE: dev-engine` — движок v2.0.0 ведёт консилиум; `draft/` — объект обсуждения, не регламент. Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-r1-skeleton-fix
- **roster:** Core-only (Architect, Reliability & Security Specialist, Human-Centric Designer); Operations Engineer не активирован (analyzer advisory, operator accepted)

### Session Goal
Спроектировать правки скелета генерируемых артефактов v3 (R1 из roadmap, консенсус `sess-v3-opening-consilium`; закрывает BLG-sess-swi-2). Итог — оператором утверждённый проект change-коммита в `draft/` (формулировки diff-уровня), НЕ сам коммит. Реализация durable-механики (WAL + atomic rename) — вне скоупа (это R2).

### Focus Areas
- Канонические копируемые сниппеты в скелетах: MODE-строка (формы `dev-dogfood/v3@<pin>` и `operational/v2.x.y@*` — применить ли зарегистрированный кандидат R-1 из `rehearsal-plan.md` сейчас), `engine:`, `arbiter:`, `pin:`, `purpose:`.
- Фазовый перечень артефактов: обязательный список «что существует на входе и выходе каждой фазы» (Pre-Phase 0 trace, `ca3-clarify.jsonl`, `review-<role>.md`, `discussion-round-N.md`, `consensus-doc.md`, `brief-archive`, `dedup-candidates.md`) — как скелет диктует структуру фазовых переходов, на которую R2 навесит атомарность.
- Согласование с `arbiter-gate-rules.md` rule 2 (два пина), ADJUDICATION-1 (form-gap remediable), `session-task-brief-template.md` (поля `pin:`/`purpose:`).
- Граница R1/R2: что именно остаётся R2 (порядок fsync/rename, crash-resume правила — только ссылкой).

### Subject List
- `SUBJ-001`: канон MODE/pin/purpose сниппеты в скелетах (`session-consolidation-prompt.md`, `session-task-brief-template.md`).
- `SUBJ-002`: фазовый артефактный перечень (вход/выход фаз) в consolidation-скелете.
- `SUBJ-003`: судьба кандидата R-1 (расширение канона MODE) — применить сейчас / оставить pending-freeze.

### Questionnaire per Role

**Architect:**
- Q1: Как сформулировать фазовый перечень, чтобы R2 вписался без переписывания скелета?
- Q2: Один источник канона MODE (один файл — все скелеты ссылкой) или дублирование сниппетов?

**Reliability & Security Specialist:**
- Q1: Какие формы MODE/pin должны становиться non-countable по rule 2 (граница form-gap vs wholly-absent)?
- Q2: Достаточно ли фазового перечня как prose-контракта до R2?

**Human-Centric Designer:**
- Q1: Увидит ли оператор неканонический MODE, скопировав сниппет из скелета, без чтения правил?
- Q2: Не разрастётся ли скелет до нечитаемого?

**Operations Engineer (анализатор решит):**
- Q1: Цена поддержки канона при `gen_engine.sh` регенерации.
- Q2: Smoke-проверка приёмки — минимальный ритуал.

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
**Classification:** Complex — C1 (семантика скелета/канона режима), C2 (канон MODE определит форму всех будущих артефактов и gate-пинов), C3 (4 перспективы: структура скелета, gate-счётность, читаемость, регенерация).

Rationale: skeleton-canon decision conditioning R2 and gate-window countability.

---

## Additional Context / Constraints
- Roadmap-позиции R1/R2: `WIP.md` §v3 Roadmap (consensus `sess-v3-opening-consilium`); R1 — предпосылка R2 (swi-1 WAL + atomic rename).
- BLG-sess-swi-2 (medium): skeleton MODE/pin defect live; закрытие → `resolved` на operator approve change-коммита.
- Кандидат R-1 (`rehearsal-plan.md` §Pending-freeze amendment candidates): расширение канона MODE до `dev-dogfood/*` ∪ `operational/v2.x.y@*`; SUBJ-003 решает — применить сейчас или оставить pending-freeze.
- НЕ менять: `../council/fallback/`, `.engine/` (read-only), `tools/` (при необходимости — отдельный changeset); пины/теги не двигать (общий тег — после R1–R3, под V2/gate-окно).
- Правки `draft/` исполняются отдельным утверждённым change-коммитом ПОСЛЕ сессии; consensus-doc фиксирует текст правок (diff-описания) как результат сессии.
- Приёмка будущего change-коммита (зафиксировать в consensus-doc): `gen_engine.sh` + `check_engine_sync.py` + engine-links чисты; `check_gate_preflight.py` OK; smoke-consensus по новому скелету даёт каноническую MODE/pin-форму; BLG-sess-swi-2 → resolved на operator approve.
- R2 (swi-1) стартует только после approve R1-коммита.
- Pre-flight перед стартом (Mode A): `bash tools/gen_engine.sh v2-latest`; `python3 tools/check_engine_sync.py`; forward-port аудит `python3 tools/check_forward_port.py --base v2-stable --source HEAD --path fallback/ --branch v3-dev --against draft/`.
