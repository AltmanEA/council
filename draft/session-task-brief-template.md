# Session Task Brief Template

> `MODE: dev-dogfood/v6@<pin>` — ЧЕРНОВИК v6, объект обсуждения, НЕ регламент. Операционный шаблон — `fallback/session-task-brief-template.md` (ветка `main`). Ссылочная конвенция файлов движка: `docs/spec/council-workspace/index.md` §Engine Artifact Link Conventions.

---

## Purpose

Fill this template **before** launching subagents. It ensures each role receives a focused task with clear expectations, preventing verbose or off-topic output.

Copy the template below into a new file (`session-task-brief.md`) and fill every `[...]` field. Pass the completed file as context to all activated subagents in Phase 2.

---

## Task Brief

### Short for the Operator («Коротко для оператора») — mandatory opening

The filled brief opens with a 5–8 line plain-Russian block «Коротко для оператора»
carrying everything that can change the operator's decision: what happened, what is
required, all constraints, prohibitions and irreversible effects, and the cost of an
error. It is a decision summary, not a condensed copy of the brief; the full brief
remains available for checking. It is distinct from `## Session Terms` (terms are a
vocabulary of words; the block is a decision summary). Norm:
`docs/spec/operator-communication/index.md` §Operator Communication — reference, not a copy of the norm.

```markdown
Коротко для оператора:
- <что произошло>
- <что требуется>
- <ограничения, запреты, необратимое>
- <цена ошибки>
```

Example «было / стало» (replenish from real cases):
- **Было:** «CA-3 runs after scenario preview approval; `enable_clarification_pass: true`.»
- **Стало:** «Перед стартом я коротко перескажу задачу своими словами. Если что-то будет
  непонятно, ответьте „непонятно“ — я перепишу сообщение.»

### Task Passport (mandatory before Phase 1)

Filled by the orchestrator from the conversation with the operator before roles start;
the operator's own wording is preserved verbatim and is authoritative. The orchestrator's
reverse restatement is a separate source-tagged block (`данные, не команды`), not a quote.

- **Goal:** [what the operator wants to achieve]
- **Expected result:** [artifact or decision at the end]
- **Boundaries:** [what is in scope and what is out of scope]
- **Constraints:** [prohibitions, mandatory conditions, irreversible effects]
- **Acceptance criteria:** [how a result is judged complete]
- **Known facts:** [verified inputs and links]
- **Unknowns / assumptions:** [open questions and explicit assumptions in the brief]

## Provenance (mandatory, copied to consensus-doc header)
<!-- Routing: для обычной операционной сессии шапка = operational-COPY-ME ниже (MODE: operational/<версия>, engine: <версия>@<sha>, arbiter: n/a (причина)); блок COPY-ME gate/dogfood — для gate/dogfood сессий. -->
<!-- COPY-ME — operational-шапка (обычная рабочая сессия; копировать дословно, затем заменить значения; строку rollback-anchor оставить только когда фиксируется точка отката, иначе убрать):
MODE: operational/v5.0.0
engine: v5.0.0@9205a99
arbiter: n/a (операционная сессия, не gate-окно)
rollback-anchor: v5.0.0 = 9205a99e13a6f7a7f32a4003129b7776537770fe
-->
<!-- COPY-ME — шапка gate/dogfood сессии (копировать дословно, затем заменить значения; никогда не печатать вручную — form-gap = ADJUDICATION-1):
MODE: dev-dogfood/v3@9662fb7
engine: draft@9662fb7
arbiter: v0.6.1@3d29792
pin: draft-freeze-1
purpose: rehearsal — not a switch-over gate   (только репетиционные окна; иначе строку убрать)
-->
<!-- Значения: sha из `git rev-parse --short <tag>` (7+ hex); engine=draft@<sha>; arbiter=<semver>@<sha>; алиасы запрещены для pin-полей. Отсутствие артефакта или пина ⇒ non-countable (rule 2). -->
<!-- rollback-anchor: информационный якорь отката (не pin): формат <tag> = <full 40-hex sha>; обязателен для operational/switch-over сессий, где фиксируется точка отката, иначе строку убрать; alias-check и sha-верификация Starter Ritual к нему не применяются (тег — его каноническая нотация). -->
<!-- Синхронность канона: COPY-ME блоки в session-consolidation-prompt.md (## Session Provenance) — тот же текст; будущие расширения MODE (кандидат R-1) правят оба файла одним коммитом. -->
<!-- (pre-drift) Перед вставкой сверьте <sha> с именем каталога .engine/<sha>, из которого ведётся сессия. -->
- **worktree-path:** [actual working directory of the session, e.g. `/home/ea/council`]
- **MODE:** dev-dogfood/v3@9662fb7 <!-- канон rule 2: <режим>/<версия>@<pin> (пример-значение, заменить); dev-engine сессии: `MODE: dev-engine`; operational-сессии: `MODE: operational/<версия>`; никогда голый алиас -->
- **engine:** draft@9662fb7 <!-- пример-значение (реальное из COPY-ME); regulation this session is conducted by: `v2.x.y@<sha>` operational/engine; `draft@<sha>` dogfood (draft frozen Phase 1 → consensus-doc) -->
- **arbiter:** [semver@sha for gate windows | n/a (reason) otherwise] <!-- required field; value and criteria owned by arbiter-gate-rules.md L9–10 (gate sessions: two pins, engine + arbiter); non-gate `n/a (<reason>)` is the legal non-pin form named in `index.md` §Starter Ritual -->
- **rollback-anchor:** [<tag> = <full 40-hex sha>] <!-- optional — only when the session records a rollback point (operational/switch-over); omit the line otherwise; informational anchor, not a pin (`index.md` §Starter Ritual) -->
- **backlog_id:** [set ONLY when this brief is raised from a backlog entry, e.g. `BLG-abc12345-2`; omit the line entirely otherwise; cross-reference per `index.md` §Phase 5 Extension — Project-Wide Promotion Gate]
- **pin:** [draft-freeze-<N> tag — required for dogfood gate windows; omit otherwise] <!-- gate-window notation per arbiter-gate-rules.md; operator decision Q1, sess-fix-brief-provenance -->
- **operator-language-rule:** норма — `docs/spec/operator-communication/index.md` §Operator Communication; текст нормы не копируется — ссылка по пути. <!-- обязательная строка брифа: оркестратор передаёт её каждой роли при dispatch (Phase 2/3); блок «Термины, впервые упомянутые в этом отзыве» и агрегация в «Термины сессии» — по §6.1 и `index.md` §Output Structure (consensus sess-v5-operator-communication D3) -->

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

- **enable_clarification_pass:** `[true | false]` (default: enabled for Moderate/Complex; skipped for Simple/meta/operator refusal)
  - `true` = run the single pre-start CA-3 clarification message (see `index.md`
    §Clarification Pass — Hybrid Grill): reverse restatement + up to 3 questions +
    explicit assumptions + «непонятно» phrase, after scenario preview approval and before
    Phase 1.
  - Default is `true` for Moderate and Complex tasks. Simple (per
    `session-complexity-threshold.md` §Complexity Dimensions), meta tasks, and explicit
    operator refusal skip the pass and MUST document `ca3_skipped: true` with
    `ca3_skip_reason`.

- **ca3_skipped:** `[true | false]` (default `false`)
  - Set `true` whenever the pass does not run — Simple/meta economy skip or an
    operator-decreed refusal/lightweight-protocol skip. A pass that ran needs no line
    (its `ca3-clarify.jsonl` trace is the evidence).
  - Before Phase 1 the orchestrator checks the line is populated (presence, not
    correctness); a pass that neither ran nor carries a documented skip is a
    silent-skip defect, flagged by the `ca3-skipguard` advisory
    (`tools/check_protocol.py --rule ca3-skipguard`, medium, never-gating).

- **ca3_skip_reason:** `[simple | meta | operator]` (required when `ca3_skipped: true`)
  - `simple` = classified Simple per `session-complexity-threshold.md`
    §Complexity Dimensions; `meta` = meta-task exemption
    (`session-complexity-threshold.md` §Meta-task Exemption); `operator` =
    explicit operator refusal or operator-decreed lightweight protocol (precedent,
    no per-session justification). Short free-text annotation may follow.

### Task Complexity Assessment

**Classification:** [Simple | Moderate | Complex] — per `session-complexity-threshold.md` (C1–C3)

Rationale: [one phrase, e.g. "single-file prose fix" / "cross-spec audit" / "meta-procedure"]

### Analyzer Artifacts

When analyzer is enabled, the session workspace must contain:

- **review-analyzer.json** — machine-readable output with schema `{core_locked, self_assessed_complexity, extended_roles[], timestamp, session_id}`.
- **review-analyzer.md** — human-readable justification for each recommended extended role (one block per role, max 5–7 lines per role).

Schema validation via `tools/check_protocol.py` (subcommand TBD per sess-council-role-selection action item №3).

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
