# Session Task Brief — R3 Skill-Wrapper Guard Rails (R#1 F1–F3)

> `MODE: dev-engine` — движок v2.0.0@0229e50 ведёт консилиум; `draft/` — объект обсуждения, не регламент. Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-r3-guard-rails
- **backlog_id:** — (action item AI-3 консенсуса `sess-v3-opening-consilium`)

### Session Goal
Спроектировать guard rails обёртки (wrapper-ритуала) оркестратора council-сессий против трёх находок R#1 F1–F3: (F1) носитель `pin:` в шапке брифа, (F2) guard purpose-маркера (репетиция vs настоящий gate), (F3) согласованность «пин ↔ бриф» (пин в шапке против каталога `.engine/<sha>`, из которого реально ведётся сессия). Итог — оператором утверждённый проект change-коммита в `draft/` (формулировки diff-уровня: prose-контракт + wrapper-ритуал), НЕ сам коммит.

### Focus Areas
- **F1 `pin:` carrier:** где живёт поле пина в шапке брифа (пересечение с COPY-ME блоками R1 в `draft/session-task-brief-template.md` и `draft/session-consolidation-prompt.md` — синхронность канона, прецедент R1 D3); форма значения (`<semver>@<sha>` / `draft@<sha>`, запрет алиасов — rule 2 `arbiter-gate-rules.md`); что делает арбитр/приёмка с этим полем.
- **F2 purpose-marker guard:** как сессия однозначно объявляет себя репетиционной (`purpose: rehearsal — not a switch-over gate`) или gate/обычной; guard против «черновая сессия выдала себя за gate» и наоборот; где формулировка (бриф-шапка, consensus-шапка, `rehearsal-plan.md` — только ссылкой, его текст не правит); минимальная проверяемая форма (отсутствие маркера ≠ gate по умолчанию? или ≠ репетиция?).
- **F3 pin-vs-brief coherence:** утверждение «пин в шапке = движок, которым ведётся сессия»; как проверяется без кода (оркестратор сверяет `<sha>` с именем каталога `.engine/<sha>` — прецедент пометки `(pre-drift)` в COPY-ME R1); что делать при расхождении (stop + эскалация vs перезапуск материализации); связь с R2: артефакты transition-ритуала уже durable — guard происходит ДО первого фазового артефакта.
- **Wrapper-ритуал целиком:** единый стартовый ритуал оркестратора (проверяемый, без кодового принуждения — fallback, §1.5 AGENTS.md): порядок F1/F2/F3 проверок относительно Pre-Phase 0; где живёт контракт (скелеты vs `draft/index.md`); prose-контракты синхронятся в том же changeset (правило синхронности AGENTS.md §1.7).
- **Граница скоупа:** `tools/` — НЕ менять (advisory-правило `check_all.py` — отдельный changeset, при необходимости зарегистрировать как долг); `../council/fallback/`, `.engine/` — не трогать; пины/теги не двигать; V2 dogfood-слот (Mode B) — отдельная сессия.

### Subject List
- `SUBJ-001`: F1 — `pin:` carrier в шапке брифа (форма, размещениe, синхронность с COPY-ME канонами R1).
- `SUBJ-002`: F2 — purpose-marker guard (репетиция vs gate; дефолт при отсутствии; проверяемая форма).
- `SUBJ-003`: F3 — pin-vs-brief coherence (утверждение, ритуал сверки, поведение при расхождении).
- `SUBJ-004`: стартовый wrapper-ритуал: минимальный проверяемый набор guard-шагов до Pre-Phase 0 и его prose-дом.

### Questionnaire per Role

**Architect:**
- Q1: Единый стартовый guard-блок (F1+F2+F3 одной формулировкой, как общая формулировка R2) или три отдельных контракта — что устойчивее к drift и дешевле по бюджету скелета?
- Q2: Как связать guard-шаги с уже канонизированными COPY-ME/R2-ритуалами, не создавая второй источник истины для пина?

**Reliability & Security Specialist:**
- Q1: Полный перечень способов самообмана: неверный/устаревший/алиасный пин, репетиция без purpose, gate без purpose, сверка sha с неверным каталогом `.engine/`, COPY-ME скопирован без замены значений — и guard-реакция на каждый.
- Q2: Где граница honest-failure guard'а: расхождение pin-vs-brief — stop-эскалация или перезапуск материализации движка; какой отказ обязан быть незаглушимым?

**Human-Centric Designer:**
- Q1: Сколько строк занимает стартовый ритуал на переход (бюджет скелета R1 ≤22; R2 занял ~16 из 22 в consolidation-prompt — не сломать суммарный бюджет)?
- Q2: Понятно ли оператору из одной строки guard-вывода, какой guard не прошёл и что делать (формат, аналогичный actionability-строке R2)?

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
**Classification:** Complex — C1 (семантика guard-утверждений: дефолты, отрицания, отказоустойчивость формулировок), C2 (контракт приёмлет идентичность всех будущих сессий, включая dogfood-V2 и gate-окна), C3 (3 перспективы + бюджет скелета после R2).

Rationale: guard rails condition every future session's identity; F1–F3 are registered defects that already produced adjudication tax in dogfood runs.

---

## Additional Context / Constraints
- Roadmap: `WIP.md` §v3 Roadmap (GATE-зона R3; консенсус `sess-v3-opening-consilium`, AI-3). Предпосылки: R1 (COPY-ME/pin сниппеты, коммит 71234eb) и R2 (durable write contract, коммит 5b23e03, consensus `sess-v3-r2-crash-resume`) — исполнены; guard-ритуал происходит ДО первого durable-артефакта.
- Точные формулировки F1–F3 — в архивном dogfood fix-list (git history, коммит до 894f2c2; файл `dogfood-findings-fix-list.md`.retired) и в consensus `sess-v3-opening-consilium` (AI-3, SUBJ-003). Сверить с ними, не пересказывать по памяти.
- Прецеденты в черновике: COPY-ME блоки R1 (оба скелета, правило синхронности), пометка `(pre-drift)` сверки `<sha>` ↔ `.engine/<sha>`, rule 2 `arbiter-gate-rules.md` (два пина в шапке, алиасы запрещены), `purpose: rehearsal — not a switch-over gate` (`rehearsal-plan.md`), R2 actionability-строка.
- Fallback-экземпция: кодового принуждения нет; регистрация advisory-долга (`check_all.py` guard-правила) — Project-Wide Finding / action item, не реализация.
- Приёмка будущего change-коммита (зафиксировать в consensus-doc): `gen_engine.sh` + `check_engine_sync.py` + engine-links чисты; `check_gate_preflight.py` OK; smoke-проверка: бриф с алиасным пином и без purpose → guard-ритуал даёт корректные отказы (проверяется чтением формулировок, без кода); BLG-записей не создаётся (AI-3 трекинг через WIP).
- Правки `draft/` — отдельным утверждённым change-коммитом ПОСЛЕ сессии; consensus-doc фиксирует diff-описания.

---

## CA-3 Amendment Record (brief v2)

`Brief v2: 5 answers merged, 0 dismissed → Phase 1` (trace: `service-agents/ca3-clarify.jsonl`; v1 archived `service-agents/brief-archive/v1.md`).

Ответы оператора авторитетны (CA-3 authority) и обязывают проект change-коммита:

- **Q1 = A (F2 default):** отсутствие `purpose:`-маркера = обычная/gate-eligible сессия; репетиция обязана объявлять себя аффирмативно строкой `purpose: rehearsal — not a switch-over gate`; gate-окна маркера не несут. Guard-отказ: репетиционное окно без аффирмативного маркера (по контексту: пин `draft-rehearsal-*`, план-режим П.1–П.3) не засчитывается как gate; обратная подмена блокируется тем, что ADVISORY-вердикт арбитра привязан к аффирмативному маркеру.
- **Q2 = A (F3 reaction):** uniform stop-and-escalate для всех классов пинов: guard сам НЕ пере-материализует движок; при расхождении — остановка до первого durable-артефакта + одна actionability-строка, называющая провалившийся guard и команду починки (зеркало R2 «escalate, never self-heal»).
- **Q3 = A (F1 authority):** авторитетный носитель пина для guard-чтения — заполненная шапка `task-brief.md` (Provenance). COPY-ME-блоки в обоих скелетах остаются источником дословной типографии, связаны действующим правилом синхронности «оба файла одним коммитом». Новый источник истины не создаётся.
- **Q4 = A (F3 probe):** верификационное чтение `.engine/<sha>` (имя каталога + `DIST-SOURCE`) guard'ом — разрешённый read-only probe; «не трогать» = «не править». Фраза-разрешение живёт в wrapper-контракте `draft/index.md`.
- **Q5 = A (бюджет):** R3 делит действующий net-cap ≤22 строк на `session-consolidation-prompt.md` (R2 занял ~16); перелив — в prose `draft/index.md`, не в скелет.
