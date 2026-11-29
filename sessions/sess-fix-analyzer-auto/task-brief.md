# Session Task Brief — Fix-list L33: `analyzer_enabled: auto` — заявленная, но не специфицированная возможность (мёртвый код)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **pin:** n/a (fix-design council, not a gate window)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L33 (run 2, high, SUBJ-005, TA/CCA):
значение `analyzer_enabled: auto` объявлено в шаблоне брифа, но, по формулировке
находки, «не специфицировано» (мёртвый код) → консилиум решает: специфицировать
авто-разрешение или убрать значение, и утверждает итоговый changeset proposal.
Лендинг — через операторское step-(5) approve, один атомарный коммит.

## Background (verified at HEAD 2148a63, 2026-11-29 — claim-vs-truth сверено оркестратором)

**Исходник находки (run 2, sess-doc-council-conduct-audit):** TA reservation
«`analyzer_enabled: auto` is declared capability with no spec — dead code until
specified (Q3=C left open by operator)»; OQ3; Task Findings «[high]
`analyzer_enabled: auto` declared without spec (dead code). SUBJ-005».

**Claim-vs-truth оркестратора (переформулировка находки):**
1. **Ядро авто-разрешения УЖЕ специфицировано:** `draft/session-complexity-threshold.md`
   §Default Decision Rule (L93–99): Simple→`false`, Moderate→`true` (оператор may reject),
   Complex→`true` (mandatory unless operator disables with documented reason).
   Правило существовало и на пине аудита `808d5bb`. Буквальное «no spec» —
   ложноположительно в ядре; реальный дефект уже — **три несовместимые нотации
   активации анализатора**:
   - (a) шаблон брифа: значение поля `auto` (`draft/session-task-brief-template.md`
     L66–69: `auto` = use complexity classification);
   - (b) threshold.md L95: правило включается **отсутствием** поля — «Unless
     operator explicitly sets `analyzer_enabled: true` or `false`…`; canonical
     брифы серии всегда пишут поле явно (true/false), ни один не писал `auto`;
   - (c) §Manual Assessment Template threshold.md L76: третья форма
     `Analyzer enabled: auto/yes/no (operator override)` — `yes/no` не совпадают
     с enum `true|false`.
2. **«Мёртвый код» в строгом смысле неверно:** механических потребителей поля НЕТ
   ни у одного значения (grep `analyzer_enabled` по `tools/` = 0 совпадений;
   ca3-skipguard проверяет только ca3-поля). Поле — prose-контракт fallback-оператора.
   `auto` имеет реальный usage-прецедент: `sessions/sess-g-1/task-brief.md` L26
   `analyzer_enabled: auto` → consensus зафиксировал «auto → moderate (D2) → enabled».
3. **Синхронизационная поверхность (живая):** только два `draft/` файла —
   `session-task-brief-template.md` (Analyzer Settings L64–69) и
   `session-complexity-threshold.md` (L76 manual template, L93–99 default rule,
   L91 meta exemption). Архив (`docs/archive/ru-legacy/`, `sessions/*`) — history, не правится.
4. **Спеки НЕ содержат enum значений:** `docs/spec/protocol-core/index.md` L111
   («`analyzer_enabled`, complexity classification per `session-complexity-threshold.md`,
   a draft-workspace artifact») и L118 («switches are the existing `analyzer_enabled` +
   classification») — ссылаются на переключатель как draft-workspace артефакт,
   значений не перечисляют. Ожидание: спеки не трогать (прецедент L28-D 4/4).
5. **v1 frozen:** поля `analyzer_enabled` в `.engine/ab9ae1f/` нет вообще
   (верифицировано grep) → `premise-shift: none` ожидается.
6. **Соседи (НЕ сливать):** L34 (stale version claims — отдельный пункт),
   BLG-sess-fix-4 (`brief-header-sanity` advisory — отдельный открытый BLG;
   при желании консилиума добавить механический детект согласованности
   `analyzer_enabled` ↔ Classification — это материал BLG-sess-fix-4, не этот changeset),
   BLG-sess-fix-5 (`economy_skip` enum — Moderator-time).

## Ambiguities (консилиум обязан разрешить)
- **A. Судьба значения `auto`.** (i) Оставить и до-специфицировать: связать явным
  указанием, что `auto` = применить §Default Decision Rule (т.е. правило получает
  триггер «значение auto ИЛИ поле отсутствует»); (ii) удалить `auto` из шаблона —
  авто-поведение становится дефолтом при отсутствии поля (как в threshold.md L95),
  шаблон декларирует только `true|false` (Maximum simplicity — одно значение меньше;
  usage-прецедент sess-g-1 = 1 случай, аргумент против удаления); (iii) иное.
  Аргументы: за (i) — явность намерения оператора, self-documenting brief;
  за (ii) — меньше состояний, практика 11+ брифов серии всегда явные, `auto`
  не нужен когда классификация и так пишется в брифе строкой Classification.
- **B. Унификация нотации.** `yes/no` в §Manual Assessment Template (L76) vs
  `true|false` enum — привести к одному виду; какая форма канон (wire-вид
  `true|false` — прецедент ca3-полей L28)? Судьба строки «Analyzer enabled:
  auto/yes/no (operator override)» в manual-шаблоне threshold.md: нужна ли она
  вообще, если классификация уже определяет дефолт?
- **C. Границы sole-owner.** threshold.md — единственный дом критерия и правила
  разрешения (прецедент L32); шаблон — consumer-указатель. Не дублировать ли
  табличку разрешений в шаблон (dual-anchor vs goлая ссылка — прецедент L27:
  там текст читается агентом; здесь шаблон заполняет оператор)?
- **D. Механический детект.** Нужна ли advisory-проверка согласованности
  `analyzer_enabled` ↔ Classification в `check_all.py` (примерно: declared
  analyzer_enabled false при Complex без operator-note)? Или это скоуп
  BLG-sess-fix-4 (brief-header-sanity, открыт) / overkill для prose-контракта
  без живого machine-потребителя (never-gating, Maximum simplicity)?

## Focus Areas
- Разрешение A (судьба `auto`) с КОНКРЕТНЫМ текстом правок обоих draft-файлов
  в proposal (не направление, а строки).
- Разрешение B (одна нотация) + C (sole-owner границы).
- newly-red=0; bump-уровни (threshold.md 0.8.0-draft — правка своих секций;
  шаблон — implementation-файл без frontmatter-версии); premise-shift;
  состав атомарного коммита.

## Questionnaire per Role

**Architect:**
- Q1: A — какая модель (явное `auto`-значение vs дефолт-при-отсутствии) даёт
  минимальную непротиворечивую семантику при двух независимых писателях
  (шаблон, threshold.md)? Где sole-owner правила разрешения?
- Q2: C — что остаётся в threshold.md, что в шаблоне (pointer vs dual-anchor)?

**Reliability & Security Specialist:**
- Q1: A/B — манипулируемость: при (ii) оператор молча опускает поле и получает
  auto-поведение — отличимо ли это от небрежности (параллель тихого пропуска
  CA-3, BLG-sess-doc-1)? Нужен ли явный skip-акт или presence-модель достаточна?
- Q2: D — residual risk prose-контракта без механического детекта; достаточно ли
  commit-audit + revert; не воспроизводит ли это «тихий» класс дефектов?

**Human-Centric Designer:**
- Q1: A/B — что оператор заполняет за 10 секунд без раздумий: одна нотация,
  минимум полей; как выглядит заполненная строка в canonical-брифе?
- Q2: B — форма строки «Analyzer enabled» в manual-шаблоне threshold.md:
  нужна ли она при уже заполненной Classification-строке?

**Operations Engineer:**
- Q1: полный список файлов правок, bump-уровни, newly-red baseline, состав
  атомарного коммита (phase A Документатор — ожидается пусто/нет docs-правок;
  phase B implementation).
- Q2: premise-shift (v1: поля нет — верифицировать); трогается ли ca3-skipguard
  (ожидается — нет); сверить, что спеки protocol-core L111/118 не обязуют
  синхронной правки (draft-workspace artifact, значения не перечисляют).

## Subject List
- `SUBJ-001`: Судьба значения `auto` и модель активации (A).
- `SUBJ-002`: Унификация нотации true/false vs yes/no; manual-шаблон (B).
- `SUBJ-003`: Sole-owner границы threshold.md ↔ шаблон (C).
- `SUBJ-004`: Механический детект: здесь vs BLG-sess-fix-4 (D).
- `SUBJ-005`: Скоуп, bumps, commit, premise-shift (Ops).

## Output Limits
- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role — shorter is acceptable; brevity encouraged.

## Expected Discussion Rounds
- 1 round (ожидаемо; при конфликте равных — targeted resolution).

## Additional Context / Constraints
- Движок: `.engine/ab9ae1f/index.md` (v0.6.1, fallback, оператор как Moderator).
  Режим lightweight: без analyzer/CA-3 (прецедент серии #4–#6; `ca3_skip_reason:
  operator`; `ca3_skipped: true`, pass не intended — `enable_clarification_pass: false`).
- Ожидаемый артефакт: конкретный текст правок `draft/session-task-brief-template.md`
  §Analyzer Settings и `draft/session-complexity-threshold.md` (L76, §Default
  Decision Rule) — в consensus-doc; лендинг только после операторского approve.
- `docs/**`, манифест, `CHANGELOGS/` — правит только Документатор после approve;
  ожидается, что docs-правки НЕ требуются (верифицировать).
- `draft/` — объект обсуждения (Mode A), редактится вне активной сессии.
- Не сливать с L34, BLG-sess-fix-4, BLG-sess-fix-5 (допустимо отметить связность
  и зарегистрировать BLG-кандидат при необходимости).
- Прецеденты серии: never-gating; verify-and-signal; Maximum simplicity;
  sole-owner; dual-anchor не «голая ссылка»; OP-1 override; claim-vs-truth
  перед консилиумом (BLG-sess-fix-3) — Background выше.
- Файлы для чтения: `dogfood-findings-fix-list.md` (L33, соседи L32/L34),
  `draft/session-task-brief-template.md` (L60–113),
  `draft/session-complexity-threshold.md` (весь),
  `draft/index.md` (L77–127, §Analyzer/Integration Points),
  `docs/spec/protocol-core/index.md` (L105–120),
  `sessions/sess-g-1/task-brief.md` L26 + `consensus-doc.md` L16 (usage-прецедент auto),
  `sessions/sess-doc-council-conduct-audit/consensus-doc.md` (источник находки),
  `backlog/project-backlog.md` (BLG-sess-fix-4, BLG-sess-fix-5).
