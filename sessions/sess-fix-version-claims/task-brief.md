# Session Task Brief — Fix-list L34: устаревшие заявления «Aligned with v0.4.0/v0.3.1» и «fallback 0.3.0»

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **pin:** n/a (fix-design council, not a gate window)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L34 (run 2, high, SUBJ-008, DocGov):
устаревшие заявления «Aligned with v0.4.0/v0.3.1» при фактических v0.6.1/v0.5.2 и
claim «fallback 0.3.0» → консилиум решает, автоподдерживаемые или удалить, и
утверждает итоговый changeset proposal с КОНКРЕТНЫМ текстом правок. Лендинг —
через операторское step-(5) approve, один атомарный коммит.

## Background (verified at HEAD 472ddd7, 2026-11-29 — claim-vs-truth сверено оркестратором)

**Исходник находки (run 2, sess-doc-council-conduct-audit):** «[high] Stale
"Aligned with v0.4.0/v0.3.1" (actual v0.6.1/v0.5.1) and fallback 0.3.0 claims
(DocGov)»; OQ: «Are "Aligned with vX" statements auto-maintained or manual?
If manual — remove?»

**Claim-vs-truth оркестратора:**
1. **Живые ложные утверждения (ядро находки, вне манифеста, implementation-файлы):**
   - `draft/index.md` L359: `*Aligned with planned architecture v0.4.0 and
     project reference 0.3.1.*` — при фактических `planned-architecture`
     **0.6.1** и `project-reference` **0.5.2** (docs-manifest.yaml). (На момент
     находки — 0.5.1; бамп 0.5.2 внесён фиксом L32 — находка сама слегка устарела.)
   - `draft/session-consolidation-prompt.md` L240: `*Aligned with fallback/index.md
     0.3.0 — session consolidation prompt.*` — при фактическом operational v1
     `fallback/index.md` **0.6.1** (`../council/`, master). Целевой объект
     «fallback/index.md» неоднозначен: операционный v1 (0.6.1) или черновик
     `draft/index.md` (0.7.0-draft)?
2. **Пограничный экземпляр (docs/, под Документатором):**
   `docs/spec/glossary/index.md` L254: `*Aligned with project documents as of
   2026-11-25 — Glossary v0.25.0: …*` — frontmatter файла **0.28.0**. Пограничный:
   датирован («as of 2026-11-25») — читается как регистрация исторического
   акта сверки, а не актуального состояния. Входить ли в скоуп — решает консилиум.
3. **v1 frozen:** идентичные футеры в операционном workspace
   `../council/fallback/index.md` L178 и `../council/fallback/session-consolidation-prompt.md`
   L127. v1 не трогается (прецеденты серии; hotfix-flow §1.8 — отдельная процедура
   с tag v1.0.x). Сгенерированные `.engine/*/` — производные, read-only.
4. **History — не правится:** `docs/spec/archive/documenter-service/spec-v0.md`
   L207, `docs/spec/archive/documenter-service/configuration-guide.md` L264,
   записи `CHANGELOGS/*` (audit trail), `sessions/**` (в т.ч. консенсус run 2).
5. **SKILL.md L272** «Aligned with the Spec + Guide model (consensus …)» —
   без версии, не устаревает — не экземпляр.
6. **Потребителей нет:** `grep -rn "Aligned with" tests/ tools/` = 0; дист/хуки
   футеры не трогают. Поле prose-only.
7. **Синхронизационная поверхность (если оставлять):** версии источников живут
   во frontmatter `docs/spec/planned-architecture/index.md` (0.6.1),
   `docs/spec/project-reference/index.md` (0.5.2), v1 `fallback/index.md` (0.6.1);
   манифест — печатный фронтоматтера (§2.2).

## Ambiguities (консилиум обязан разрешить)
- **A. Способ устранения.** (i) УДАЛИТЬ футеры целиком (Maximum simplicity;
  provenance-связность уже обеспечивают манифест + ссылки в теле документов);
  (ii) version-free формулировка без номеров («…per current versions in
  `docs-manifest.yaml`»); (iii) автоподдержка — механический синк/advisory-детект
  рассогласования футер↔фронтоматтер (прецедент `manifest-source-drift`,
  verify-and-signal, never-gating). Аргументы: (iii) порождает поддержку детекта
  prose-утверждений без machine-потребителя; (i) теряет «сигнал свежести»
  документа; (ii) компромисс без дрейфа.
- **B. Скоуп.** Два `draft/` файла — ядро. Входит ли футер глоссария
  (`docs/spec/glossary/index.md` L254, фаза A Документатора, bump?) или
  датированная формулировка = исторический акт (не экземпляр)? v1 — подтвердить
  «не трогать» (premise-shift: none) или BLG-кандидат под hotfix-flow?
- **C. Семантика цели (если что-то остаётся).** `draft/session-consolidation-prompt.md`
  L240: «fallback/index.md» — v1-операционный (0.6.1) или `draft/index.md`
  (0.7.0-draft)? При (i)/(ii) вопрос снимается; при (iii) обязан быть решён.
- **D. Anti-drift.** Нужен ли детект, чтобы класс не завёлся вновь (например,
  low-advisory в `check_all.py`: численные «Aligned with … vN» в живых
  draft/docs-файлах), или достаточно commit-audit + §1.7 prose-sync; иначе —
  BLG-кандидат.

## Focus Areas
- Разрешение A с КОНКРЕТНЫМ текстом правок (строки «было/стало») в proposal.
- Разрешение B (скоуп: draft/×2, глоссарий — да/нет, v1 — да/нет/BLG).
- newly-red=0; bump-уровни (draft-файлы без frontmatter-версии; глоссарий —
  docs → Документатор); premise-shift; состав атомарного коммита (фаза A/B).

## Questionnaire per Role

**Architect:**
- Q1: A — какая из моделей (удаление / version-free / автоподдержка) даёт
  минимальную непротиворечивую систему при источнике истины = frontmatter+манифест?
  Не создаёт ли автоподдержка второй источник истины (нарушение sole-owner)?
- Q2: B/C — границы: что вообще обязаны декларировать footer-строки движка,
  кто sole-owner версии?

**Reliability & Security Specialist:**
- Q1: A — residual risk каждого варианта: «тихий» дрейф цифр остаётся при (ii)?
  (iii) — кто детектит рассогласование детекта? Нужен ли anti-drift (D) вообще
  для prose-only без consumers (прецедент L33: stale advisory хуже отсутствия)?
- Q2: B — риск расхождения draft↔v1-футеров при «v1 не трогать»: приемлемо ли
  (в1 = отдельный замороженный артефакт, reverting через git)?

**Human-Centric Designer:**
- Q1: A — что читатель (оператор/агент) теряет при удалении футера; нужен ли
  ему «сигнал актуальности»; какая форма читается за секунды без ложного доверия?
- Q2: C — двусмысленность цели «fallback/index.md» для человека: как выглядит
  однозначная строка, если что-то оставляем?

**Operations Engineer:**
- Q1: полный список файлов правок (draft×2; глоссарий?), bump-уровни, фаза A
  (Документатор) vs B, newly-red baseline, состав атомарного коммита.
- Q2: premise-shift: v1-футеры есть, но v1 frozen → трейлер `premise-shift:
  none`? сверить, что `.engine/` перегенерируется и не правится руками;
  `.opencode/agents/selector.md` и `.opencode/opencode.jsonc` — не трогать
  (чужие незакоммиченные изменения).

## Subject List
- `SUBJ-001`: Способ устранения (удаление / version-free / автоподдержка) — A.
- `SUBJ-002`: Скоуп: draft×2 + глоссарий (docs/Phase A) + v1/BLG — B.
- `SUBJ-003`: Семантика цели alignment при сохранении формулировок — C.
- `SUBJ-004`: Anti-drift: детект / commit-audit / BLG-кандидат — D.
- `SUBJ-005`: Скоуп коммита, bumps, newly-red, premise-shift (Ops).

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
- Ожидаемый артефакт: конкретный текст правок `draft/index.md` L359 и
  `draft/session-consolidation-prompt.md` L240 (+ возможно
  `docs/spec/glossary/index.md` L254) — в consensus-doc; лендинг только после
  операторского approve.
- `docs/**`, манифест, `CHANGELOGS/` — правит только Документатор после approve
  (фаза A); `draft/` — implementation-файлы (фаза B).
- `draft/` — объект обсуждения (Mode A), редактится вне активной сессии.
- Не сливать с L31 (manifest enrichment DEFER, BLG-sess-doc-8), L41 (ghost-ссылки,
  отдельный пункт), L44 (docmeta contract-anchor, отдельный пункт).
- Прецеденты серии: never-gating; verify-and-signal; Maximum simplicity;
  sole-owner; claim-vs-truth перед консилиумом (BLG-sess-fix-3); «stale advisory
  хуже отсутствия» (REC-1, L33); «механический детект prose-контрактов —
  скоуп BLG, не changeset» (L33 SUBJ-004); v1 frozen (premise-shift: none).
- Файлы для чтения: `dogfood-findings-fix-list.md` (L34, соседи L31/L41/L44),
  `draft/index.md` (L340–359), `draft/session-consolidation-prompt.md`
  (L225–240), `docs/spec/glossary/index.md` (L245–254 + frontmatter),
  `docs-manifest.yaml` (записи planned-architecture/project-reference/glossary),
  `../council/fallback/index.md` L175–178,
  `../council/fallback/session-consolidation-prompt.md` L120–127,
  `tools/README.md` (группы check_all), `backlog/project-backlog.md` (BLG-регистр),
  `.engine/ab9ae1f/index.md` (role definitions, §Base Roles).
