# Session Task Brief Template

> `MODE: dev-dogfood/v5@<pin>` — ЧЕРНОВИК v5, объект обсуждения, НЕ регламент. Операционный шаблон — `../council/fallback/session-task-brief-template.md`. Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

---

## Purpose

Fill this template **before** launching subagents. It ensures each role receives a focused task with clear expectations, preventing verbose or off-topic output.

Copy the template below into a new file (`session-task-brief.md`) and fill every `[...]` field. Pass the completed file as context to all activated subagents in Phase 2.

---

## Task Brief

## Provenance (mandatory, copied to consensus-doc header)
<!-- Routing: для обычной операционной сессии шапка = operational-строки Provenance этого файла (MODE: operational/<версия>, engine: <версия>@<sha>, arbiter: n/a (причина)); блок COPY-ME ниже — для gate/dogfood сессий. -->
<!-- COPY-ME — шапка gate/dogfood сессии (копировать дословно, затем заменить значения; никогда не печатать вручную — form-gap = ADJUDICATION-1):
MODE: dev-dogfood/v3@9662fb7
engine: draft@9662fb7
arbiter: v0.6.1@3d29792
pin: draft-freeze-1
purpose: rehearsal — not a switch-over gate   (только репетиционные окна; иначе строку убрать)
-->
<!-- Значения: sha из `git rev-parse --short <tag>` (7+ hex); engine=draft@<sha>; arbiter=<semver>@<sha>; алиасы запрещены. Отсутствие артефакта или пина ⇒ non-countable (rule 2). -->
<!-- Синхронность канона: COPY-ME блок в session-consolidation-prompt.md (## Session Provenance) — тот же текст; будущие расширения MODE (кандидат R-1) правят оба файла одним коммитом. -->
<!-- (pre-drift) Перед вставкой сверьте <sha> с именем каталога .engine/<sha>, из которого ведётся сессия. -->
- **worktree-path:** [actual working directory of the session, e.g. `/home/ea/council`]
- **MODE:** dev-dogfood/v3@9662fb7 <!-- канон rule 2: <режим>/<версия>@<pin> (пример-значение, заменить); dev-engine сессии: `MODE: dev-engine`; догфуд с программным модератором Phase 4: `MODE: dev-moderator` (сессионный каталог структурирован, `tools/moderator_cli.py`, см. `index.md` §Mode — Programmatic Moderator); никогда голый алиас -->
- **engine:** draft@9662fb7 <!-- пример-значение (реальное из COPY-ME); regulation this session is conducted by: `v2.x.y@<sha>` operational/engine; `draft@<sha>` dogfood (draft frozen Phase 1 → consensus-doc) -->
- **arbiter:** [semver@sha for gate windows | n/a (reason) otherwise] <!-- required field; value and criteria owned by arbiter-gate-rules.md L9–10 (gate sessions: two pins, engine + arbiter) -->
- **backlog_id:** [set ONLY when this brief is raised from a backlog entry, e.g. `BLG-abc12345-2`; omit the line entirely otherwise; cross-reference per `index.md` §Phase 5 Extension — Project-Wide Promotion Gate]
- **pin:** [draft-freeze-<N> tag — required for dogfood gate windows; omit otherwise] <!-- gate-window notation per arbiter-gate-rules.md; operator decision Q1, sess-fix-brief-provenance -->
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1 <!-- обязательная строка брифа: оркестратор передаёт её каждой роли при dispatch (Phase 2/3) и включает вывод ролей; consensus-doc агрегирует блоки ролей в раздел «Термины сессии» (per `index.md` §Output Structure); текст доктрины не копируется — ссылка по пути (precedent sess-fix-doctrine-duplication); consensus sess-v3-moddogfood-oplang D2/D3 -->

### Session Goal
[One sentence: what decision or outcome do we want by the end of this session?]

### Focus Areas
[Limited list of specific aspects each role should concentrate on. E.g.: "integration point between A and B," "error handling strategy," "user authentication flow."]
- [...]
- [...]

### Questionnaire per Role

**Architect:**
- Q1: [e.g., "Will this coupling create excessive dependency?"]
- Q2: [e.g., "What will become a bottleneck in the future?"]

**Reliability & Security Specialist:**
- Q1: [e.g., "What happens if this service stops responding?"]
- Q2: [e.g., "Where could this solution leak data?"]

**Human-Centric Designer:**
- Q1: [e.g., "Will the person understand why the AI made this decision?"]
- Q2: [e.g., "Is the system overloaded with too many steps?"]

### Output Limits
- Maximum findings per role: **[5–7]**
- Maximum recommendations per role: **[3–5]**
- Maximum open questions per role: **[2–3]**
- Total output: **[~150 lines]** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Simple task: **0 rounds** → jump from review directly to consensus check
- Medium task: **1 round**
- Complex task: **up to 2 rounds** + targeted resolution if needed

---

## Scenario-driven Role Assignment (Pre-Phase 0)

Per `index.md` §Pre-Phase 0 — Role Analyzer: fixed Core roles are always active. Advisory Extended roles may be recommended by the AI role analyzer before Phase 1 starts.

### Analyzer Settings

- **analyzer_enabled:** `[true | false]` (optional — omit to follow classification)
  - `true` = force launch even for simple tasks.
  - `false` = skip; Core-only roster is used regardless of complexity.
  - Omitted = apply §Default Decision Rule of `session-complexity-threshold.md`
    (Simple→`false`; Moderate→`true`, operator may reject; Complex→`true`,
    mandatory unless operator disables with documented reason). Absence is an
    intentional state, not a defect.

- **enable_clarification_pass:** `[true | false]` (default `false`)
  - `true` = run the Pre-Council Grill clarification pass (CA-3, see `index.md`
    §Clarification Pass — Hybrid Grill) after scenario preview approval and before Phase 1.
  - Skipped automatically on Simple (per `session-complexity-threshold.md` §Complexity Dimensions) and meta tasks (session economy).

- **ca3_skipped:** `[true | false]` (default `false`)
  - Set `true` ONLY when the pass was intended (`enable_clarification_pass: true`)
    but did not run — an economy skip (Simple per `session-complexity-threshold.md` / meta task) or an
    operator-decreed lightweight-protocol skip. A pass that ran needs no line
    (its `ca3-clarify.jsonl` trace is the evidence); a pass that never was
    intended stays `false`.
  - Before Phase 1 the orchestrator checks this line is populated (presence,
    not correctness); an intended-but-unrun pass with no trace and no skip line
    is a silent-skip defect, flagged by the `ca3-skipguard` advisory
    (`tools/check_all.py --rule ca3-skipguard`, medium, never-gating).

- **ca3_skip_reason:** `[simple | meta | operator]` (required when `ca3_skipped: true`)
  - `simple` = classified Simple per `session-complexity-threshold.md`
    §Complexity Dimensions; `meta` = meta-task exemption
    (`session-complexity-threshold.md` §Meta-task Exemption); `operator` =
    operator-decreed lightweight protocol (precedent, no per-session
    justification). Short free-text annotation may follow.

### Task Complexity Assessment

**Classification:** [Simple | Moderate | Complex] — per `session-complexity-threshold.md` (C1–C3)

Rationale: [one phrase, e.g. "single-file prose fix" / "cross-spec audit" / "meta-procedure"]

### Analyzer Artifacts

When analyzer is enabled, the session workspace must contain:

- **review-analyzer.json** — machine-readable output with schema `{core_locked, self_assessed_complexity, extended_roles[], timestamp, session_id}`.
- **review-analyzer.md** — human-readable justification for each recommended extended role (one block per role, max 5–7 lines per role).

Schema validation via `tools/check_all.py` (subcommand TBD per sess-council-role-selection action item №3).

### Meta-task Exemption

For meta-tasks (analyzing procedures, dogfood gate sessions, process improvement): set `analyzer_enabled: false` unless concrete protocol-level changes are under discussion.

### Extended Role List (from analyzer or manual)

If any Extended roles are activated, list them here (used in Phase 2 subagent launches):

- `[Extended role name]: [justification, copied from analyzer or operator decision]`
- ...

---

### Subject List
- `[SUBJ-ID]: [description]`
- `[SUBJ-ID]: [description]`

### Additional Context / Constraints
[Any relevant background not covered by the subject list.]
