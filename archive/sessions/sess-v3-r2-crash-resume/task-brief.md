# Session Task Brief — R2 Crash-Resume Atomicity (swi-1 closure)

> `MODE: dev-engine` — движок v2.0.0@0229e50 ведёт консилиум; `draft/` — объект обсуждения, не регламент. Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-r2-crash-resume
- **backlog_id:** BLG-sess-swi-1

### Session Goal
Спроектировать durable-механику записи фазовых артефактов fallback-сессий: WAL + atomic rename на каждом фазовом переходе поверх слотов `<!-- ATOMICITY-SLOT: … -->`, зарезервированных R1 (consensus `sess-v3-r1-skeleton-fix`, коммит 9793f18). Итог — оператором утверждённый проект change-коммита в `draft/` (формулировки diff-уровня: prose-контракт + wrapper-ритуал), НЕ сам коммит. Родственный трек swi-3 — НЕ здесь (отдельный DEFERRED, D1).

### Focus Areas
- Семантика WAL: структура журнала (какой файл, где живёт в `sessions/<id>/`, записи до/после фазового перехода, monotonic sequence), правила crash-resume («что уже есть на диске ⇒ не пересобирать»), сопоставимость с уже канонизированным CA-3 crash-resume (`index.md` §Clarification Pass: signals present → never re-collect; synthesized persisted → re-present verbatim).
- Atomic rename: `<artifact>.tmp` → fsync → rename → fsync(dir); порядок относительно WAL-записей (commit-point); что считается «записанным артефактом» для инвентаря `## Phase Artifact Inventory`.
- Популяризация слотов: как R2 заполняет 6 `ATOMICITY-SLOT` в `draft/session-consolidation-prompt.md` (шаги 0–4) + переходы Pre-Phase 0/CA-3/Phase 1–5; контракт: слот = место WAL/rename-правила, формулировка одна на все переходы + исключения.
- Wrapper/prose-контракт: ритуал оркестратора при каждом фазовом переходе (проверяемый, без кодового принуждения — fallback, §1.5 AGENTS.md); где живёт контракт (скелеты vs `index.md` §Session workspace convention); синхронность prose-контрактов (обязательна в том же changeset).
- Граница скоупа: tools/ — НЕ менять (при необходимости отдельный changeset); `../council/fallback/`, `.engine/` — не трогать; пины/теги не двигать; V2 валидационный слот (dogfood на draft) — отдельная сессия, не эта.

### Subject List
- `SUBJ-001`: WAL-контракт (формат журнала, записи, crash-resume правила) для fallback-артефактов.
- `SUBJ-002`: atomic-rename ритуал и порядок относительно WAL (commit-point, tmp+fsync+rename).
- `SUBJ-003`: популяризация ATOMICITY-SLOT в consolidation-скелете и фазовых переходах index.md.
- `SUBJ-004`: prose-контракт/wrapper оркестратора: минимальный проверяемый ритуал перехода (и его связь с ca3-skipguard-подобными advisory-правилами check_all.py — ссылкой, без реализации).

### Questionnaire per Role

**Architect:**
- Q1: Один общий WAL-файл сессии vs per-artifact sidecar — что устойчивее к обрыву на середине перехода и проще в wrapper-ритуале?
- Q2: Как сформулировать правила crash-resume, чтобы они были выводимы из состояния диска без обращения к «памяти» оркестратора?

**Reliability & Security Specialist:**
- Q1: Полный перечень частичных сбоев (сбой до WAL-записи / после WAL до rename / после rename до WAL-close / порча самого WAL) и ожидаемое поведение resume на каждом.
- Q2: Где граница honest-failure: когда resume должен остановиться с эскалацией к оператору, а не дописывать?

**Human-Centric Designer:**
- Q1: Остаётся ли ритуал wrapper-а однострочным на переход (рабочая память: бюджет скелета ≤22 строк задан R1 — не сломать)?
- Q2: Понятно ли из артефакта/журнала оператору после обрыва, на каком переходе всё встало и что делать?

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
**Classification:** Complex — C1 (семантика durable-записи: порядок fsync/rename/WAL), C2 (контракт определит все будущие фазовые переходы и приёмку dogfood-V2), C3 (4 перспективы: структура журнала, частичные сбои, рабочая память оркестратора, prose-синхронность).

Rationale: crash-resume contract conditioning gate-window artifact countability and R1 slots' first real consumer.

---

## Additional Context / Constraints
- Roadmap: `WIP.md` §v3 Roadmap (GATE-зона R2; консенсус `sess-v3-opening-consilium`); предпосылка R1 исполнена (consensus `sess-v3-r1-skeleton-fix`; слоты `<!-- ATOMICITY-SLOT: <граница> | reserved (R2: WAL+rename) -->` — 6 шт. в `draft/session-consolidation-prompt.md`, L~17–160).
- BLG-sess-swi-1 (open, high): закрытие → `resolved` на operator approve change-коммита (после сессии).
- Прецеденты durable-семантики в текущем черновике: CA-3 (`ca3-clarify.jsonl` append-only, monotonic `sequence_id`, persist-before-present), brief-archive (copy → fsync → atomic overwrite → brief_version++), Phase 5 write-path (один атомарный коммит, validation exit 2 → ничего частично не коммитится). R2 обязан согласоваться с ними, не дублировать.
- Fallback-экземпция: SessionManifest/phase-*.json/events.jsonl НЕ вводить (plain-text layout, `index.md` §Session workspace convention); durable-механика — prose+конвенция файлов, кодового принуждения нет (регистрация enforcement-долга — при необходимости в Project-Wide Findings).
- Приёмка будущего change-коммита (зафиксировать в consensus-doc): `gen_engine.sh` + `check_engine_sync.py` + engine-links чисты; `check_gate_preflight.py` OK; smoke-обрыв (имитация: удалить half-written артефакт + сверить WAL-резюме по новому контракту) даёт корректный resume; BLG-sess-swi-1 → resolved на operator approve.
- Правки `draft/` — отдельным утверждённым change-коммитом ПОСЛЕ сессии; consensus-doc фиксирует diff-описания.

## CA-3 Clarification Supplement (brief v2, authoritative)
- brief_version: 2 · `pre_phase_0: {state: complete}` · archive: `service-agents/brief-archive/v1.md`
- **Q1 RESOLVED (operator):** topology = **single session-WAL** per `sessions/<id>/` (operator-fixed constraint; blast radius accepted; monotonic sequence in one journal).
- **Q2 RESOLVED (operator):** resume inference = **WAL-only** + artifact existence (no hidden header/trailer metadata; consistent with fallback exemption — no SessionManifest/phase-*.json).
- **Q3 RESOLVED (operator):** honest-failure boundary = **deterministic rule** (WAL entry without artifact → complete the write; artifact without WAL entry → escalate, do not self-heal) + **one operator-facing actionability line** on resume.
