# Session Task Brief — sess-v3-sel-1-closure

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@1c797ed
- **engine:** draft@1c797ed
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-sel-1-closure
- **backlog_id:** BLG-sess-sel-1

### Session Goal

Определить критерий закрытия BLG-sess-sel-1 (critical): гарантирует ли система, что
читатель артефакта отличает machine-enforced гарантию от prose-only, и достаточно ли
уже исполненного A3 (Guarantees matrix в `docs/spec/selector/index.md`) для закрытия
записи, или требуется проектное расширение маркировки на другие носители гарантий.

### Focus Areas
- Что именно обещала находка: «mark machine vs prose» — выполнена ли эта маркировка
  полностью в Selector (A3), или остаются непромаркированные гарантийные заявления
  (сам Guarantees matrix, skill-wrapper `.agents/skills/selector/SKILL.md`,
  `.opencode/agents/selector.md`,Documenter audit contract, протокольные
  контракты v3-draft: Starter Ritual honesty framing, WAL-контракт, ca3-skipguard).
- Класс отказа шире Selector'а: «registered-not-enforced» (BLG-sess-swi-3), «false
  enforcement claim». Один ли это defect-класс с общей мерой закрытия или разные.
-载体 (carrier) правила маркировки, если оно нужно за пределами Selector: prose-правило
  в `docs/spec/documentation-rules` / AGENTS.md vs advisory-правило `check_all.py`
  vs ничего (consumer-gated по BLG-sess-sel-2).
- Границы: Maximum simplicity; не плодить новые артефакты/сервисы; закрытие не должно
  требовать кода до появления code-Moderator (BLG-sess-sel-2, D4 defer).

### Questionnaire per Role

**Architect:**
- Q1: Является ли Guarantees matrix Selector достаточной реализацией «mark machine vs
  prose» для закрытия BLG-sess-sel-1, или находка задаёт проектный паттерн («любая
  prose-promise без потребителя кода вводит в заблуждение») с более широким охватом?
- Q2: Если паттерн проектный — где единственный канонический носитель правила
  маркировки (documentation-rules? AGENTS.md? каждая спека сама?), чтобы не создать
  новый drift-surface?

**Reliability & Security Specialist:**
- Q1: Какие гарантийные заявления в текущих носителях (skill Selector, agent-роль,
  draft-протокол: Starter Ritual «ok», WAL «committed», ca3-skipguard) сегодня
  читаются как enforced, но таковыми не являются, и не закрыто ли это honesty-framing?
- Q2: Какой failure mode у правила маркировки без механической проверки (сама
  маркировка станет непроверенным заявлением — регрессия того же класса)?

**Human-Centric Designer:**
- Q1: Понимает ли оператор/агент-читатель сегодня, глядя на «PRE-FLIGHT ... ok» или
  «verified=true», каков класс гарантии? Где остаётся риск ложного доверия после A3?
- Q2: Не является ли трёхмаркерная схема ([MACHINE ENFORCED]/[PROSE POLICY]/[LLM
  SELF-MONITORED]) избыточной нагрузкой для обязательного применения всем носителем?

**Operations Engineer:**
- Q1: Какова стоимость поддержки обязательной маркировки (кто проставляет, кто
  проверяет, что ломается при смене формы runtime) против стоимости незакрытой
  critical-записи в backlog для gate-окна?
- Q2: Закрытие BLG-sess-sel-1 сегодня — что именно коммитится (правки каких файлов),
  и не создаёт ли оно висячих обещаний без кода-потребителя (BLG-sess-sel-2)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Medium task: **1 round** (до 2 при необходимости)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** true
- **enable_clarification_pass:** true

### Task Complexity Assessment

**Classification:** Moderate

Rationale: closure-criteria decision for one critical backlog entry; cross-spec
reading (Selector spec + draft protocol + skill prose) but single-domain, reversible,
no new component.

### Analyzer Artifacts

- review-analyzer.json / review-analyzer.md (см. каталог сессии)

### Extended Role List (from analyzer)

- `Operations Engineer`: стоимость поддержки маркировки vs стоимость открытой
  critical-записи; carrier economics — ракурс роли прямо релевантен.

---

### Subject List
- `SUBJ-001`: критерий закрытия BLG-sess-sel-1 — Selector-local (A3 достаточен) vs project-wide паттерн
- `SUBJ-002`: носитель и охват правила «machine vs prose» маркировки, если оно нужно за пределами Selector
- `SUBJ-003`: уровень обеспечения правила (prose-правило vs advisory check_all vs ничего) под Maximum simplicity и BLG-sess-sel-2

### Additional Context / Constraints
- Режим: Mode B dev-dogfood, движок `.engine/1c797ed/` (DIST-SOURCE tag=1c797ed);
  `draft/` — объект обсуждения, правка во время активной сессии делает сессию
  invalid (arbiter rule 4).
- BLG-sess-sel-1 (critical, open): summary «Prose-only guarantees mislead as enforced;
  mark machine vs prose»; origin sess-selector-documenter-implementation-strategy;
  A3-маркировка уже выполнена в `docs/spec/selector/index.md` §Guarantees matrix
  (три маркера + правило «MUST NOT claim»), закрытие — за оператором (AI-7 из
  sess-v3-opening-consilium).
- Родственные записи: BLG-sess-sel-2 (high — не писать код до потребителя),
  BLG-sess-swi-3 (registered-not-enforced класс), BLG-sess-sel-3 (consumer-gated
  контракт адаптера).
- Ключевые файлы: `docs/spec/selector/index.md`, `.agents/skills/selector/SKILL.md`,
  `.opencode/agents/selector.md`, `draft/index.md` (§Durable write contract,
  §Starter Ritual honesty framing), `docs/spec/documenter-service/index.md`
  (§audit contract), `backlog/project-backlog.md`.
- Роль-идентичность: index.md §Base Roles + `docs/spec/protocol-core/index.md` §1.
