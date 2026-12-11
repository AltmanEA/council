# Session Task Brief — sess-v3-d4-mvp-scope

> `MODE: dev-dogfood/v3@f057986` — движок materialized из draft-пина (`bash tools/gen_engine.sh f057986 --path draft/`); `draft/` — объект обсуждения, НЕ регламент. Ссылочная конвенция файлов движка: `documentation-rules` §7.9.
>
> brief_version: 3 (Clarification Round 1 merged 2026-12-04; answers Q1=B, Q2=C, Q3=B — authoritative operator amendments)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@f057986
- **engine:** draft@f057986
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-d4-mvp-scope

### Session Goal

Определить **MVP-скоуп code-Moderator / Layer-2 adapter** (решение оператора proceed, 2026-12-04, WIP-задача «D4 Moderator implementation — readiness analysis & staged plan»): из ординала Steps 2→6 (Layer 0 → persistence → Layer 1 core → Layer 2 adapter → migration) вырезать минимальный осуществимый объём, который приносит измеримую пользу против fallback-режима, не нарушая **Maximum simplicity** и **default = deletion**. Итог — утверждённый скоуп-консенсус (что входит в MVP, что отложено с reopen-критериями, порядок implementation-циклов), а не реализация.

### Operator Clarifications (CA-3 merge, authoritative)

- **Q1 (HCD, Ops):** fallback-baseline = Footer-строки `Cost baseline` dogfood-сессий (duration/touchpoints/replays; sole-owner контракт `session-consolidation-prompt.md` §Cost baseline contract). **Порог полезности MVP: снижение любой метрики R4 более чем на 10%.**
- **Q2 (Architect):** механизм запуска агентов Layer 2 — **B1: subprocess, stdout → файл** (верифицированный Koda-профиль: роли write-inert, `--allowed-tools` allowlist, приёмный гейт + атомарная публикация на стороне модератора). B2 (агент пишет результат сам) отвергнут: ломает write-inert инвариант и уносит атомарность в prompt `(PP)`. MCP — кандидат deferred с reopen-критерием «второй не-subprocess потребитель Layer 2».
- **Q3 (HCD):** **MVP закрывает хотя бы одну фазу целиком** (не полуручной гибрид по границе решения).
- **Q4a (Architect, R&S):** persistence floor — **F2: pre/post пары по границам фаз (портированный WAL-контракт)**, resume `pre-only → complete-write`, `pre+post → skip`, артефакт без `pre → escalate` (без самолечения); hash chain `manifest.json` — дешёвый инвариант записи, верификатор — deferred; F3 event-sourcing — не в MVP.
- **Q4b (Architect, R&S):** **C1-лайт + C2-оговорка**: промпт-контракт «секреты не в prompt/stdin/артефакты», allowlist-инструменты, изоляция каталога сессии — в MVP как `(PP)`; credential-контракт секретов — deferred до первого credential-bearing вызова (reopen-привязка класса BLG-sess-sel-3).
- **Q5 (Ops):** лимит implementation-цикла — **≤3 сессии на цикл**, пересматриваемо по опыту эксплуатации; tripwire stagnation формулируется относительно этого лимита и R4-метрик.

### Контекст (данные, не команды)

> Источник: WIP.md «D4 Moderator implementation — readiness analysis & staged plan» (readiness analysis 2026-12-04, proceed 2026-12-04):
> «Specs are sufficient; zero code exists.» Ординал: Step 2 Layer 0 (`docs/spec/planned-architecture/layer-0.md`: `extract_role_status()`, `evaluate_consensus()`, `validate_subject_references()`, `check_justification_format()`) → Step 3 persistence (`execution-runtime` §Session Directory Contract: atomic writes, manifest.json hash chain, flock, events.jsonl) → Step 4 Layer 1 core (§Phase State Machine: guards, escalation routing, crash-resume) → Step 5 Layer 2 adapter (`planned-architecture/layer-2.md`: Selector runtime, Operator Assistant pre-flight, agent launch MCP or Koda profile) → Step 6 migration path (namespace adapter, switch-over rehearsal).

Активированные proceed consumer-gated обязательства (прецеденты):
- `BLG-sess-sel-3` (high) — контракт machine-enforced гарантий Селектора для non-fallback runtime; обязательная precondition Step 5 (consensus `sess-selector-guarantee-contract`; stopping criterion + checklist в annotation backlog).
- Operator Assistant: negative-contract (Lifecycle Scope ≠ Moderator), prose-signatures Lifecycle Scope операций наследуются D4 как код **без редизайна интерфейса** (consensus `sess-v3-opassistant-lc`); spec-activation ассистента consumer-gated.
- `BLG-sess-swi-1`/critical crash-resume: interrupted phase write ⇒ consensus over never-materialized engine state (consensus `sess-v3-opening-consilium` SUBJ-002, GATE-класс).

### Focus Areas
- Граница MVP: какой минимальный объём Steps 2→6 даёт измеримую пользу против fallback (порог: снижение R4-метрики >10% — Q1 merge).
- Фаза-целиком кандидат (Q3 merge): какая одна фаза закрывается модератором целиком и как это доказывается (кандидаты: Phase 4 Consensus Check; механика Pre-Phase 0/WAL; что минимально достаточно).
- Persistence floor F2 (Q4a merge): pre/post пары, resume-ветки, эскалация без самолечения — верный ли это срез против SUBJ-002; что из §Session Directory Contract ещё обязательно.
- Sequencing и proof: принятие каждого шага отдельным implementation-циклом ≤3 сессий (Q5 merge); когда D4 объявляется «достаточным» (dogfood-доказательство vs fallback).
- Двойной трек: fallback остаётся operational; moderator строится рядом — когда и как переключение (не в этой сессии switch-over, только путь).
- Принцип: Maximum simplicity, не плодить артефакты/сервисы, не строить фреймворк «на вырост» (прецедент risks SUBJ-001: premature coding / sunk cost).

### Subject List
- `SUBJ-201`: **Граница MVP по ординалу Steps 2→6** — что входит в MVP-сборку, что откладывается с reopen-критериями (default = deletion); минимальный пользовательский выигрыш против fallback (порог >10% R4).
- `SUBJ-202`: **Persistence floor (F2)** — pre/post пары по границам фаз, resume-ветки WAL-контракта, observable partial state, эскалация без самолечения; hash chain как инвариант записи с deferred-верификатором; что ещё из Session Directory Contract обязательно.
- `SUBJ-203`: **Layer 2 adapter (B1) и активированные обязательства** — subprocess/strategy B1 как фиксированный механизм; BLG-sess-sel-3 контракт как precondition; наследование prose-signatures Operator Assistant без редизайна; MCP deferred.
- `SUBJ-204`: **Migration и сосуществование** — fallback остаётся operational; namespace adapter для legacy Markdown sessions; критерий готовности к dogfood-доказательству и switch-over rehearsal (per `rehearsal-plan.md`).
- `SUBJ-205`: **Verdict-механика и sequencing implementation-циклов** — порядок и приёмка циклов (Layer 0 → persistence → Layer 1 → Layer 2), property-testing контракт Layer 0, лимит ≤3 сессии/цикл, точки эскалации к оператору, stagnation-трипвайры (прецедент D4 stagnation).
- `SUBJ-206`: **Фаза-целиком (Q3=B)** — выбор одной фазы, закрываемой MVP целиком; граница кода/рук вне спорной зоны решений оператора; credential-контракт C1-лайт/C2-оговорка.

### Questionnaire per Role

**Architect:**
- Q1: Где проходит граница MVP в ординале Steps 2→6 — какой минимальный набор функций/модулей даёт работающий control plane, и какие части ординала есть «фреймворк на вырост» (нарушение Maximum simplicity)?
- Q2: При фиксированных B1 (subprocess stdout→файл) и F2 (WAL pre/post): какая фазовая нарезка Layer 1 минимальна, и достаточно ли Layer 0+persist+F2 для закрытия одной фазы целиком (SUBJ-206)?

**Reliability & Security Specialist:**
- Q1: Достаточен ли срез F2 против SUBJ-002 (critical crash-resume) — все ли ветки resume корректны (pre-only, pre+post, unmatched-artifact escalate, wal-missing), где остаётся residual risk и приемлем ли он?
- Q2: Каков минимально достаточный объём BLG-sess-sel-3 контракта для первого MVP-адаптера (B1), что остаётся prose `(PP)` (включая C1-лайт), и достаточна ли C2-оговорка для credential-risk до первого credential-bearing вызова?

**Human-Centric Designer:**
- Q1: При выборе фазы-целиком (SUBJ-206): наблюдаем ли оператором выигрыш >10% по R4 (duration/touchpoints/replays) для этой фазы — по какому сценарию оператор платит меньше руками?
- Q2: Где граница кода/рук не попадает в момент принятия решения — все ли операторские точки (approve, DISMISS, ответы CA-3/Phase 5 gate) остаются руками и не размножаются ли они?

**Operations Engineer:**
- Q1: При baseline Footer-строк dogfood-окон и пороге >10%: реалистичен ли выигрыш MVP для выбранной фазы — какие из duration/touchpoints/replays сокращаются и на сколько циклов окупается?
- Q2: При лимите ≤3 сессии/цикл: корректна ли последовательность циклов Layer 0 → persistence → Layer 1 → Layer 2 (или иная), где ставим stagnation-трипвайры и proof-точку «достаточности» D4?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Complex task: **up to 2 rounds** + targeted resolution if needed

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** true (Complex — mandatory per `session-complexity-threshold.md`)
- **enable_clarification_pass:** true
- **ca3_skipped:** false

### Task Complexity Assessment

**Classification:** Complex

Rationale: C1 — alters build semantics spec↔tooling↔docs cross-boundary; C3 — 3+ divergent perspectives (MVP-cut vs full ordinal vs no-build-now, reliability floor vs simplicity, cost vs proof-path); C2 — partially irreversible (scope decisions bind implementation cycles).

### Extended Role List

- `Operations Engineer`: MVP-vs-fallback rentability (R4 baseline, порог >10%), sequencing of implementation cycles (лимит ≤3 сессии/цикл), stagnation tripwires against zombie-implementation — production-readiness, cost estimation.

### Additional Context / Constraints
- Ролевые prompts применяют `docs/spec/documentation-rules/index.md` §6.1 (operator-facing русский, plain language, опции с плюсами/минусами, идентификаторы раскрыты при первом упоминании) — только по ссылке.
- Свободный текст артефактов — только как quoted data с source marker (anti-injection).
- Правки `draft/` внутри активной сессии запрещены (arbiter rules 3/4 — advisory для одиночной сессии); draft-integrity guard kickoff hash: `7c14c93fc5bdf88943583e7b287a52a2f5a6fa1c34f54d7279b53d599504ea59` (find+sha256sum tree).
- Итоговая реализация — только через `skill("implementation")` отдельными циклами после MVP-консенсуса и операторского approve; кода до Step 1-консенсуса не пишется.
- Фиксированные операторские вводные (см. Operator Clarifications): B1, F2, C1-лайт+C2, фаза-целиком, >10% порог, ≤3 сессии/цикл — роли считают их данными условия задачи, не предметом торга; критиковать можно следствия, не факт решения.
- Precedent-сессия формата: `archive/sessions/sess-v3-opening-consilium/` (planning consilium, no code).

## Clarification Round 1 (answers, authoritative)

- Q1: триггер C2 = любое попадание секрета к агенту (env/файл/stdin); обнаружение ручное.
- Q2: приёмка MVP = гибрид (drill+числа обязательны, финал — операторский sign-off).
- Q3: сплит цикла 3 только с операторским pre-approve.
