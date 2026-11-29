# Consensus Document — sess-fix-analyzer-auto

## Provenance (copied from task brief)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** — None —
- **pin:** n/a

## Decision
Закрыть fix-list L33 (`analyzer_enabled: auto`, run 2 high, SUBJ-005): **удалить
значение `auto`** из enum шаблона; канон активации — `true | false`, **отсутствие
строки = применить §Default Decision Rule** `session-complexity-threshold.md`
(Simple→false / Moderate→true, operator may reject / Complex→true, mandatory
unless operator disables with documented reason). Унифицировать нотацию manual-
шаблона threshold.md к wire-виду `true|false`. Механический детект
`analyzer_enabled` ↔ Classification — НЕ здесь: аннотировать BLG-sess-fix-4
триггер-спеком R&S.

## Rationale (claim-vs-truth)
- **Находка переформулирована (прецедент BLG-sess-fix-3):** «не специфицированная
  возможность» — ложноположительно: ядро специфицировано в §Default Decision Rule
  ( existed на пине аудита 808d5bb); «мёртвый код» — неверно: механических
  потребителей НЕТ НИ У ОДНОГО значения поля (grep tools/ = 0; Ops verified, плюс
  dist/hooks/.engine чисты) — поле prose-контракт fallback-оператора. Реальный
  дефект — **три несовместимые модели активации**: значение `auto` (шаблон L66–69),
  отсутствие поля (threshold.md L95), `auto/yes/no` (threshold.md L76). Ни один
  канонический бриф серии `auto` не писал; usage-прецедент один (sess-g-1,
  экспериментальная сессия валидации контракта).
- **SUBJ-001 (4/4):** два взаимоисключающих триггера (значение vs отсутствие)
  не сводимы к одному предикату без третьей неявной оговорки; удаление `auto`
  устраняет корень. Критичность Arch/R&S снижена до medium: bounded/reversible
  (advisory-роль анализатора, OP-1 override, commit-audit+revert).
- **SUBJ-002 (4/4):** wire-вид `true|false` — прецедент ca3-полей (L28);
  `yes/no` — третья ложная форма.
- **SUBJ-003 (4/4):** sole-owner — threshold.md (правило разрешения); шаблон —
  guarded pointer без дублирования таблицы решений (L27 dual-anchor неприменим:
  правило читается один раз при заполнении, не исполняется агентом).
- **SUBJ-004 (4/4 после таргетного раунда):** детект → BLG-sess-fix-4
  (registered home; free-text Classification parse = неготовность; stale advisory
  хуже его отсутствия — REC-1 урок). **Условие R&S (принято):** аннотация
  BLG-sess-fix-4 триггер-спеком (см. Action Item 4) + эскалация при стагнации
  >2 операционных консилиум-циклов.
- **SUBJ-005 (4/4):** 2 файла `draft/`; спеки НЕ тронуты (protocol-core L111/118
  называют draft-workspace artifact, значений не перечисляют — Ops verified);
  Phase A (Документатор) = empty; v1 field absent → `premise-shift: none`;
  newly-red=0 (Ops: 357 pass, 1 pre-existing red unrelated).
- **Отклонено:** ретро-фикс `sessions/sess-g-1/consensus-doc.md` (R&S) —
  `sessions/*` = неизменяемый audit trail (источник находки остаётся как есть);
  принят один раз 4/4-молчаливо через оркестраторское ограничение брифа, R&S
  подтвердил снятие во втором раунде.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (судьба `auto` / модель активации) | Agreed | удалить; absence = триггер Default Decision Rule |
| SUBJ-002 (унификация нотации) | Agreed | wire `true\|false`; `yes/no`/`auto` изымаются |
| SUBJ-003 (sole-owner границы) | Agreed | правило — threshold.md; шаблон — guarded pointer |
| SUBJ-004 (механический детект) | Agreed | BLG-sess-fix-4 + обязательная аннотация триггер-спеком (R&S) |
| SUBJ-005 (скоуп/bump/commit/premise-shift) | Agreed | 2 draft-файла, specs empty, premise-shift none, newly-red 0 |

## Conflicts & Disagreements
- **SUBJ-004 (R&S now-group vs 3:1 defer):** таргетный раунд — R&S concessed
  (решение mis-assigned, не оценка риска; аргументы: registered home, неготовность
  спека, REC-1). Итог 4/4 defer с аннотацией-условием.

## Reservations
- **R&S:** residual risk до BLG-sess-fix-4 — consistency `analyzer_enabled` ↔
  Classification контролируется только ручным review Pre-Phase 0 + commit-audit;
  acceptable (fallback = operator-mediated; bounded; revertible). Стагнация
  BLG-sess-fix-4 >2 циклов → немедленная реализация отдельным changeset.
- **HCD:** легаси-брифы с `auto` (sess-g-1) — не ретрактуются; при чтении
  исторических брифов `auto` трактуется как synonymous с omission (в текст
  шаблона не выносится — history-семантика, не операционная).
- **Ops:** bump edge-case `-draft` суффикса (0.8.0-draft) — patch на усмотрение
  оператора при approve.

## Open Questions
— None — (частные OQ ролей закрыты в раундах; meta-task toggle UX (HCD OQ2) и
absence-модель для `enable_clarification_pass` (Arch OQ3) — вне скоупа, текущего
контракта не затрагивают)

## Approved changeset (proposal — конкретный текст)

### 1. `draft/session-task-brief-template.md` §Analyzer Settings (L66–69) — было:
```
- **analyzer_enabled:** `[true | false | auto]`
  - `auto` = use complexity classification (see below).
  - `true` = force launch even for simple tasks.
  - `false` = skip; Core-only roster is used regardless of complexity.
```
стало:
```
- **analyzer_enabled:** `[true | false]` (optional — omit to follow classification)
  - `true` = force launch even for simple tasks.
  - `false` = skip; Core-only roster is used regardless of complexity.
  - Omitted = apply §Default Decision Rule of `session-complexity-threshold.md`
    (Simple→`false`; Moderate→`true`, operator may reject; Complex→`true`,
    mandatory unless operator disables with documented reason). Absence is an
    intentional state, not a defect.
```

### 2. `draft/session-complexity-threshold.md` §Manual Assessment Template (L76) — было:
```
Analyzer enabled: auto/yes/no (operator override)
```
стало:
```
analyzer_enabled: true/false (optional — omitted invokes the Default Decision Rule; explicit value overrides classification)
```

### 3. `draft/session-complexity-threshold.md` §Default Decision Rule (L95) — было:
```
Unless operator explicitly sets `analyzer_enabled: true` or `false` in the task brief:
```
стало:
```
When the task brief omits `analyzer_enabled` (the classification-default state),
the rule below resolves it; an explicit `true` or `false` always overrides:
```
(Смысл правила L97–99 не меняется; правка снимает неоднозначность «только ли
отсутствие — триггер».) Frontmatter `Version: 0.8.0-draft` — patch-бамп по
решению оператора при approve.

## Action Items
1. `draft/session-task-brief-template.md` — правка 1 (implementation-файл,
   вне Документатора).
2. `draft/session-complexity-threshold.md` — правки 2+3 (+ patch bump 0.8.0-draft,
   changelog `fallback-mode` — не docs/, вне Документатора).
3. `dogfood-findings-fix-list.md` L33 → `[x]` с аннотацией claim-vs-truth
   («не специфицированная» → ложноположительно в ядре; реальный дефект — три
   модели активации; «мёртвый код» → prose-контракт без машины-потребителя).
4. `backlog/project-backlog.md` — BLG-sess-fix-4 += аннотация (через extract
   tool/оркестратор, sole-writer правило): триггер-спек R&S —
   medium: `Classification: Complex` + `analyzer_enabled: false` без documented
   reason; low: `Moderate` + `false`; legacy-брифы — exemption-пометка;
   parse — regex-tolerant, low-confidence → warning; стагнация >2 циклов →
   отдельный changeset.
5. `WIP.md` — отметить фикс L33 (тот же атомарный коммит).
6. Коммит — один атомарный (фаза A Документатора пуста — docs/spec не тронуты).
7. newly-red=0 верификация: pytest tests/ (baseline 357P/1F pre-existing).

## Downgraded Critical Findings
- Arch SUBJ-001 / R&S SUBJ-001 critical→medium: bounded (advisory analyzer, no
  machine consumer), reversible (revert), OP-1 override supreme.

## Trace
Phase 2: 4 Core-роли (облегчённый протокол, прецедент #4–#6; ca3: pass not
intended) → Консолидация (consolidation-round1.md) → таргетный раунд SUBJ-004
(R&S concessed) → 4/4 agree.
Artifacts: `sessions/sess-fix-analyzer-auto/{task-brief.md,consolidation-round1.md,review-operations-engineer.md}`.
