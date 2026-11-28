# Session Task Brief — Fix #4: Task-Brief Template Provenance Field Divergence (SUBJ-005, run 2)

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (fix-list item, run 2 SUBJ-005; not a BLG entry)

### Session Goal
Закрыть находку #4 fix-плана серии догфуд (run 2, SUBJ-005, critical в списке):
привести секцию Provenance шаблона `draft/session-task-brief-template.md` в соответствие
с набором полей, который фактически несут ВСЕ реальные брифы. Findings-формулировка
«шаблон без секции Provenance» **уточнена при верификации на пине до field-divergence**
(секция существует; отсутствует поле `arbiter`) — консилиум утверждает реструктурировку
находки и design-решения. Результат — changeset proposal; лендинг через операторское
step-(5) approve и Документатора (§2 write rule AGENTS.md), один атомарный коммит.

### Background (verified at pin, 2026-11-28)
- `draft/session-task-brief-template.md` L17–22 (и на пине аудита `808d5bb`): секция
  `### Provenance (mandatory, copied to consensus-doc header)` **существует**, поля:
  `worktree-path`, `mode`, `engine`, `backlog_id` (optional).
- Реальный дефект (первоисточник — `sessions/sess-doc-council-conduct-audit/reviews/review-ta.md`
  L10, reaffirmed Architect/CCA/DocGov, consensus line 28–29): фактический набор полей
  реальных брифов — `worktree-path, mode, engine, **arbiter**` (проверено по 11 брифам:
  run1/run2/run3, sess-fix-ca3-trace-schema, sess-fix-engine-links, sess-fix-silent-routing,
  sess-g-1..3, sess-gate-arbiter, sess-rehearsal-1/2). Поле `arbiter` в шаблоне
  **отсутствует**; `backlog_id` в реальных gate-брифах отсутствует; фактические брифы
  рождают поле из практики/конвенций, а не из шаблона.
- `arbiter-gate-rules.md` L10 (единый владелец текста критериев арбитрии, AGENTS.md §1.8):
  gate-сессия обязана иметь в шапке task-brief.md и consensus-doc.md **два пина** —
  `engine: draft@<sha>` и `arbiter: <semver>@<sha>`; отсутствие ⇒ сессия не засчитывается.
  T.е. шаблон не покрывает поле, обязательность которого определена в другом нормативном
  артефакте.
- Вложенность расходится: шаблон — `### Provenance` внутри `## Task Brief`; реальные
  брифы — `## Provenance` верхнего уровня.
- v1 операционный шаблон `../council/fallback/session-task-brief-template.md` L17–19:
  только `worktree-path, mode, engine` — ни `arbiter`, ни `backlog_id`. v1 frozen
  (правки — только hotfix-flow §1.8: paired commit с трейлерами `backport-of:`,
  `premise-shift:`).
- Consensus-doc реальных сессий копирует provenance-шапку (fix #2: + `session_id`,
  + `brief_version`).
- Прецеденты фикс-сессий: `sess-fix-ca3-trace-schema`, `sess-fix-engine-links`,
  `sess-fix-silent-routing` (4/4 agree, changeset proposal → оператор approve →
  Документатор → один атомарный коммит).

### Focus Areas
- [ ] Реструктурировка находки: ложноположительная буквальной формулировка («нет
      секции») vs настоящий дефект (набор полей). Утвердить финальную формулировку
      дефекта и его серьёзность (critical в fix-списке унаследован от ложного premise —
      пересмотреть честно).
- [ ] Канонический набор полей Provenance шаблона: включать ли `arbiter` (значение по
      умолчанию для не-gate сессий? `n/a (<reason>)` — практика всех реальных брифов);
      что с `backlog_id` (сохранить optional-поле, фикс #out-of-scope-channel 2026-11-26);
      уровень заголовка (`###` vs `##` — выровнять шаблон с практикой или практику с
      шаблоном).
- [ ] Владение нормативным текстом `arbiter`: единственный владелец — `arbiter-gate-rules.md`
      (§1.8). Добавление описания поля в шаблон — дублирование текста или допустимая
      pointer-строка? Как не создать двойной источник (прецедент: SUBJ-007 `subjects.md`).
- [ ] Forward-port v1: нужен ли paired-hotfix `../council/fallback/session-task-brief-template.md`
      (там нет ни `arbiter`, ни `backlog_id`), или v1-брифы живут без шаблона-источника
      этих полей; premise-shift.
- [ ] Синхронизация prose-контрактов / смежных мест: `draft/index.md` §Session workspace
      convention, ссылки на шаблон, нужно ли упоминание в documentation-rules.

### Subject List
- `SUBJ-001`: финальная формулировка дефекта (field-divergence vs missing-section) и
  его честная серьёзность после снятия ложного premise
- `SUBJ-002`: канонический набор полей и оформление Provenance-секции шаблона
  (arbiter + default-значение, backlog_id, уровень заголовка)
- `SUBJ-003`: владение нормативным текстом `arbiter` — шаблон vs `arbiter-gate-rules.md`
  (риск двойного источника)
- `SUBJ-004`: forward-port v1 (paired-hotfix vs draft-only, premise-shift)

### Additional Context / Constraints
- Conducted by the v1 engine (dev-engine, Mode A): `draft/` — объект обсуждения,
  не протокол. Engine materialized: `.engine/ab9ae1f` (engine-sync OK, verified
  2026-11-28).
- Облегчённый протокол по решению оператора: без Pre-Phase 0 analyzer и без CA-3
  (bounded prose fix, аналог skip-guard); ростер = Core-4 (решение оператора,
  зафиксировано в брифе).
- Правка шаблона — `draft/` (объект обсуждения; коммитится только после операторского
  approve через Документатора); `arbiter-gate-rules.md` — implementation file (root);
  v1 — только hotfix-flow.
- Operator directive (run 1, authoritative): оператор-facing блоки — по-русски, с
  сущностью.
- Subagents launch via `general` agent; `force-subagent-model` plugin pins модель.
- Maximum simplicity (операторский принцип): минимальный changeset, не тащить сюда
  смежные находки (analyzer_enabled auto, D1–D4 redesign — отдельные пункты).

### Pre-Phase 0 fields
- **analyzer_enabled:** `false` (облегчённый протокол по решению оператора 2026-11-28;
  bounded prose fix, Core-4 достаточно)
- **enable_clarification_pass:** `false` (облегчённый протокол; спорные места вынесены
  в Focus Areas/Subjects для ролевого арбитража)
