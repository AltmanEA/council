# Session Task Brief — sess-v3-sel-2-markers

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@23a8186
- **engine:** draft@23a8186
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-sel-2-markers
- **backlog_id:** BLG-sess-sel-2

### Session Goal

Решить, разворачивать ли сейчас **Changeset B** (output-surface guarantee-маркеры
`(PP)/(ME)/(LS)` + honest-limitation строки + активация advisory-предиката
`guarantee-marker` в `tools/check_all.py`), привязав consumer-событие активации к
**первому live-маркерному dogfood** (операторский ответ Q2=C «раньше из двух»,
consensus `sess-v3-sel-1-closure`), а не ждать code-Moderator. Эта сессия сама
совершает первый production-вызов Selector Layer 2 с живым guarantee-маркером в
audit-файле (удовлетворяет `reopen_criteria` BLG-sess-sel-1 по ответу Q3=A:
audit-файла достаточно).

### Focus Areas
- Что является «runtime-потребителем» для активации BLG-sess-sel-2: code-Moderator
  (неопределённый) vs первый live-маркерный dogfood (событие, достижимое сейчас).
  Оператор уже ответил Q2=C —Roles проверяют, исполнимо ли это честно без кода.
- Честность класса: можно ли выставить маркер `(ME)` на output-строке, вычисляемой
  оркестратором/прозой, без воспроизведения defect-класса BLG-sess-sel-1
  («registered-not-enforced / false enforcement claim»)? Или допустимы только
  `(PP)`/`(LS)` пока нет кода-вычислителя?
- Активация stub-правила `guarantee-marker` (пустой предикат сейчас): какой минимальный
  честный предикат реализуем без code-Moderator — проверка *наличия* маркера в
  audit-файле vs проверка *корректности* класса. Граница Maximum simplicity.
- Границы: `draft/` — объект обсуждения, не правится в активной сессии
  (arbiter rule 4); Changeset B при APPROVE — отдельный утверждённый коммит через
  Documentation Worker (AGENTS.md §2), не внутри этой сессии.

### Questionnaire per Role

**Architect:**
- Q1: Является ли «первый live-маркерный dogfood» законным носителем
  consumer-события для sel-2, или consumer-gate по смыслу требует именно программного
  вызывателя (тогда dogfood — лишь rehearsal, не активация)?
- Q2: Если активация допустима сейчас — где единственный канонический носитель
  предиката `guarantee-marker`, чтобы не создать новый drift-surface относительно
  canon `documentation-rules` §7.10?

**Reliability & Security Specialist:**
- Q1: Какой failure mode у маркера `(ME)`, выставленного prose-оркестратором (не
  кодом)? Не регрессирует ли это ровно тот класс (false enforcement claim), который
  закрылChangeset A?
- Q2: Какой минимальный предикат чекера даёт честную сигнализацию без code-Moderator:
  presence-only (есть маркер) vs class-correctness (класс соответствует носителю)?
  Где граница gaming-surface?

**Human-Centric Designer:**
- Q1: Отличит ли оператор/читатель сегодня живые `(PP)/(ME)/(LS)` на PRE-FLIGHT,
  WAL-actionability и Selector audit от привычного «ok = verified»? Нужна ли
  honest-limitation строка как условие доверия?
- Q2: Не перегружает ли обязательная маркировка каждое output-сообщение (solo-operator
  cognitive load, ср. BLG-sess-v3--1) против выгоды различимости класса гарантии?

**Operations Engineer:**
- Q1: Стоимость развертывания Changeset B сейчас (кто проставляет маркеры, кто
  проверяет, что ломается) против стоимости держать sel-1/sel-2 в deferred до
  code-Moderator? Что конкретно коммитится при APPROVE?
- Q2: Исполняет ли эта сессия `reopen_criteria` BLG-sess-sel-1 измеримо (audit-файл с
  маркером, Q3=A), и закрывает ли это deferred-пакет без phantom progress
  (учесть BLG-sess-v3--6: resolved без цепочки linked-записей)?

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
- **ca3_skipped:** true
- **ca3_skip_reason:** operator (ретро-аннотация 2026-12-02: сессия проведена по
  операторскому решению в облегчённом однораундовом протоколе, уточнения вынесены
  в Post-Council Clarifications (consensus-doc.md), отдельный CA-3-гейт не
  проводился — файла-следа `ca3-clarify.jsonl` нет; прецедент серии #4–#6,
  consensus `sess-fix-complexity-criteria`)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: решение о развертывании отложенного changeset по одной high-записи
(sel-2) + исполнение reopen-критерия связанной critical-записи (sel-1);
cross-spec чтение (documentation-rules §7.10, check_all stub, Selector audit),
однодоменно, обратимо, новый компонент не создаётся.

### Analyzer Artifacts

- review-analyzer.json / review-analyzer.md (см. каталог сессии)

### Extended Role List (from analyzer)

- `Operations Engineer`: стоимость развертывания Changeset B сейчас vs стоимость
  deferred-ожидания; carrier economics + измеримость reopen-критерия — ракурс роли
  прямо релевантен.

---

### Subject List
- `SUBJ-001`: законность «первого live-маркерного dogfood» как consumer-события для
  активации BLG-sess-sel-2 (vs только code-Moderator)
- `SUBJ-002`: честный набор маркеров и носитель предиката `guarantee-marker` до
  появления кода-вычислителя (presence-only vs class-correctness)
- `SUBJ-003`: форма развертывания Changeset B (что коммитится, как избежать phantom
  progress и перегрузки оператора) под Maximum simplicity

### Additional Context / Constraints
- Режим: Mode B dev-dogfood, движок `.engine/23a8186/` (DIST-SOURCE tag=23a8186 —
  последний draft-коммит: Starter Ritual §6.1 operator-facing language check);
  `draft/` — объект обсуждения, правка во время активной сессии делает сессию
  `invalid` (arbiter rule 4).
- BLG-sess-sel-2 (high, open): «Enforced guarantee without a code caller is sunk
  cost; defer until consumer»; origin sess-selector-documenter-implementation-strategy;
  `deferred_by: BLG-sess-sel-1` (activation owner). Смысл: не писать adapter-код до
  runtime-потребителя.
- BLG-sess-sel-1 (critical, deferred): `reopen_criteria` = первый production-вызов
  Selector, чей output (audit-файл, Q3=A) несёт guarantee-class маркер;
  `deferral_expires` 2027-03-02. Changeset A уже landed (canon
  `docs/spec/documentation-rules/index.md` §7.10 + stub `guarantee-marker`).
- Родственные: BLG-sess-sel-3 (consumer-gated контракт адаптера), BLG-sess-swi-3
  (registered-not-enforced класс), BLG-sess-v3--6 (phantom progress closure-convention).
- Ключевые файлы: `docs/spec/documentation-rules/index.md` §7.10,
  `tools/check_all.py` (`check_guarantee_marker`, REGISTERED STUB), `tools/README.md`
  (prose-контракт правила), `.agents/skills/selector/SKILL.md`,
  `.opencode/agents/selector.md`, `docs/spec/selector/index.md` §Guarantees matrix,
  `backlog/project-backlog.md`.
- Операторские прецеденты (consensus `sess-v3-sel-1-closure` Post-Council
  Clarifications): Q2=C (активация = раньше из code-Moderator / первый
  live-маркерный dogfood), Q3=A (audit-файла достаточно для reopen-критерия).
- Роль-идентичность: index.md §Base Roles + `docs/spec/protocol-core/index.md` §1.
