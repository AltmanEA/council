# Session Consolidation Prompt

> `MODE: dev-dogfood/v6@<pin>` — ЧЕРНОВИК v6, объект обсуждения, НЕ регламент. Операционная сводка — `fallback/session-consolidation-prompt.md` (ветка `main`). Ссылочная конвенция файлов движка: `docs/spec/council-workspace/index.md` §Engine Artifact Link Conventions.

---

## Purpose

After Phase 3 (Discussion Round), collect all final role outputs and produce one consolidated analysis report that serves as input for Phase 4 (Consensus Check) and Phase 5 (Resolution Formation). This prompt gives you, the moderator, a step-by-step method to merge results without duplicating effort or missing conflicts.

**Constraint:** You are reading output from the activated roles listed in the task brief (Core roles plus any Extended roles activated for this session). Each output is a markdown document following the standard Role Review structure. Produce a single Consensus Document whose **main body is under 300 lines total** (appendices are outside the cap; see Step 4).

**Working memory rule:** this consolidation is decomposed into checkpoints. Complete each step fully, record its checkpoint line, and only then begin the next step. Never hold more than one step's intermediate data in mind.

---

## Phase Artifact Inventory (binding)

**Mandatory artifacts (all phases):** each row is a phase-transition contract — the artifact MUST exist at the exit of its creating phase and be consumable at the entry of its consuming phase.

| Artifact | Created at (exit) | Consumed at (entry) |
|---|---|---|
| `review-analyzer.json` / `.md` | Pre-Phase 0 | Phase 1 (roster population) |
| `task-brief.md` | Phase 1 | Phase 2 (context), Phase 5 (provenance copy) |
| `review-<role>.md` | Phase 2 | Phase 3 (all roles), Phase 4 (statuses) |
| `discussion-round-N.md` | Phase 3 | Phase 4 (final-round stances) |
| `consensus-doc.md` | Phase 5 | operator review / commit |

**Conditional artifacts (verify existence when activated):** `ca3-clarify.jsonl` — only when the CA-3 pass ran (otherwise the brief carries `ca3_skipped: true` + `ca3_skip_reason`); `service-agents/brief-archive/vN.md` — only on CA-3 amendment; `dedup-candidates.md` — only when `extract_project_findings.py` flags duplicates. A conditional artifact absent outside its activation condition is NOT a mismatch.

**Durable write contract (все фазовые переходы; механика: `index.md` §Session
workspace convention → Durable write contract — единственный текст механики, правка
обоих файлов одним коммитом):** перед записью артефакта append `pre-transition` в
`sessions/<id>/wal.jsonl`; артефакт: `<name>.tmp → fsync → atomic rename → fsync(dir)`;
после успешного rename append `post-transition`; записи `{sequence_id, transition,
status, ts}`, monotonic. На resume: обход сверху вниз, malformed-строки отбрасываются
(счётчик в actionability-строке); pre без post → дописать запись; pre+post → skip;
артефакт без pre-entry → эскалация; WAL отсутствует → реконструкция из настоящего
Inventory по решению оператора (`APPROVE: reconstruct` / `ABORT`). WAL authoritative
для resume, checkpoint-строки — нарратив оператора; расхождение → WAL + однострочная пометка.

---

 <!-- ATOMICITY-SLOT: Pre-Phase 0/CA-3 → Step 0 | WAL: см. §Phase Artifact Inventory — Durable write contract -->
## Step 0 — Inventory (pre-flight, before normalization)

Before touching any finding text, list the roles that actually delivered reviews:

- Copy the activated-role list from the task brief.
- Compare against the review files present (`review-<role>.md` for each role).
- Record one line: `Inventory: expected <N> from brief, received <M> (<names>).`

If `M ≠ N`, do **not** stop and do not treat the mismatch as an error: the roster may be
parameterized (extended roles activated per session). Record the awareness line —
`proceeding with all <M> delivered roles; extended roster is permitted by protocol` — and
continue with every delivered role. This is a consistency control, not a role-count gate.

---

<!-- ATOMICITY-SLOT: Step 0 → Step 1 | WAL: см. §Phase Artifact Inventory — Durable write contract -->
## Step 1 — Normalize Each Output

For each role's review, extract the following into a flat table row:

| Subject ID | Severity | Stance | Key Finding (≤2 lines) | From Role |
|------------|----------|--------|------------------------|-----------|

Rules:
- One row per unique subject-reference in a finding.
- If a finding has no subject reference, give it a placeholder `[NO-SUBJ]`.
- For stance: take the role's declared `Stance` section (support / oppose / null). If a
  review lacks it, infer heuristically and mark the row `(inferred)`: negative finding with
  severity ≥ high → `oppose`; confirming observations without criticism → `support`;
  neutral descriptions → `null`.
- Condense the finding text to ≤2 lines; drop examples and elaborations.

You should now have a normalized matrix of roughly N rows × 5 columns.

When Step 1 is complete, record a checkpoint line:
`--- CONSOLIDATION CHECKPOINT --- Step 1 Normalize — <R> rows from <M> roles`

---

<!-- ATOMICITY-SLOT: Step 1 → Step 2 | WAL: см. §Phase Artifact Inventory — Durable write contract -->
## Step 2 — Deduplicate Findings

Group rows by `Subject ID` (or by semantic similarity if no IDs exist):

### Identical findings
Two findings are identical if they describe the same observation about the same subject, even with different wording. **Rule:** keep only the row with highest severity. Note which other roles converged on the same point.

### Conflicting findings
Two findings conflict if:
- Same subject, opposite stances (`support` vs `oppose`)
- Same subject, both oppose but recommend different actions with equal severity

**Action:** Flag as DISAGREEMENT. Create a separate section listing conflicting pairs with both positions and their severities.

### Converging medium → high
If one role raises `medium` and another independently raises `medium` on the same aspect, note that combined weight may justify promoting to `high`. Mark as `HEURISTIC: promotion candidate`. Do NOT automatically upgrade — record it and let the operator decide in Phase 4.

### Neutral overlap
Different roles citing different aspects of the same problem: keep all as independent rows, no conflict.

When Step 2 is complete, record a checkpoint line:
`--- CONSOLIDATION CHECKPOINT --- Step 2 Dedup — <D> merged rows, <C> conflicts flagged`

---

<!-- ATOMICITY-SLOT: Step 2 → Step 3 | WAL: см. §Phase Artifact Inventory — Durable write contract -->
## Step 3 — Identify Consensus Patterns

Answer these four questions:

1. **All agree?** Did every role declare status `agree`? → YES → proceed to Phase 5 (resolved).
2. **Partial concerns?** Any `concerns` statuses but NO `blocked-*`? → YES → conditionally resolved, list reservations.
3. **Any blocked?** At least one `blocked-in-scope` or `blocked-escalation`? → Record escalation details.
4. **Disagreements detected?** Opposing stances on any subject? → List them explicitly. If structured data alone cannot determine agreement between two roles on a subject, escalate as `information gap`.

Write your answers concisely: one sentence each.

When Step 3 is complete, record a checkpoint line:
`--- CONSOLIDATION CHECKPOINT --- Step 3 Consensus — <status: resolved | conditional | blocked | disagreement>`

---

<!-- ATOMICITY-SLOT: Step 3 → Step 4 | WAL: см. §Phase Artifact Inventory — Durable write contract. Step 4a/4b/4c — checkpoint-only (working-memory), не durable-границы -->
## Step 4 — Draft the Consensus Document

Step 4 is split into three sub-steps. Complete them in order, one at a time; at the end
of each sub-step append its checkpoint line and a line in the `## Consolidation Progress`
section of the working output (created at Step 1, kept alongside the draft). On resume
after an interruption, find the last `--- CONSOLIDATION CHECKPOINT ---` line and restart
from the next sub-step — earlier work is already on disk, do not redo it.

- **Step 4a — Consolidated Analysis:** transfer the deduplicated matrix results and
  conflict list into the document skeleton below (Subjects with Outcomes, Conflicts,
  Task Findings, Project-Wide Findings, Action Items).
  Checkpoint: `--- CONSOLIDATION CHECKPOINT --- Step 4a Analysis — <rows placed>`
- **Step 4b — Consensus Determination:** fill Decision, Rationale, Reservations, Open
  Questions, Material Questions, Post-Council Clarifications, Escalation References,
  Downgraded Critical Findings from your Step 3 answers.
  Checkpoint: `--- CONSOLIDATION CHECKPOINT --- Step 4b Determination — <sections filled>`
- **Step 4c — Draft Document:** fill Footer, run the Step 5 self-check, condense the
  main body to under 300 lines moving overflow to appendices.
  Checkpoint: `--- CONSOLIDATION CHECKPOINT --- Step 4c Draft — <total lines> main body`

`## Consolidation Progress` format (one line per completed sub-step, in the working output):

```markdown
## Consolidation Progress
- Step 0 Inventory: ✓ expected 4, received 4
- Step 1 Normalize: ✓ 23 rows from 4 roles
- Step 2 Dedup: ✓ 18 merged, 2 conflicts
- Step 3 Consensus: ✓ conditionally resolved
- Step 4a Analysis: ✓
- Step 4b Determination: ⏳ in progress
```

Structure:

```markdown
# Consensus Document

## Коротко для оператора
[5–8 lines, plain Russian: what happened, what is required, all constraints,
prohibitions and irreversible effects, and the cost of an error — everything that can
change the operator's decision. A decision summary, not a condensed copy of the
document; the full document remains available for checking. Distinct from
`## Session Terms`: terms are a vocabulary of words, the block is a decision summary.
Norm: `docs/spec/operator-communication/index.md` §Operator Communication. Mandatory opening block.]

Example «было / стало» (replenish from real cases):
- **Было:** «CA-3 skipped: enable_clarification_pass=false; `§Operator Communication` not applied.»
- **Стало:** «Перед стартом уточнение не требуется: задача служебная. Коротко: совет
  проверит один вопрос, ваших данных и прав это не затрагивает.»

## Session Provenance
<!-- Routing: для обычной операционной сессии шапка = operational-COPY-ME ниже (MODE: operational/<версия>, engine: <версия>@<sha>, arbiter: n/a (причина)); блок COPY-ME gate/dogfood — для gate/dogfood сессий. -->
<!-- COPY-ME — operational-шапка (обычная рабочая сессия; копировать дословно, заменить значения; строку rollback-anchor оставить только когда фиксируется точка отката, иначе убрать):
MODE: operational/v5.0.0
engine: v5.0.0@9205a99
arbiter: n/a (операционная сессия, не gate-окно)
rollback-anchor: v5.0.0 = 9205a99e13a6f7a7f32a4003129b7776537770fe
-->
<!-- COPY-ME — шапка gate/dogfood (копировать дословно, заменить значения; обязана содержать два пина по rule 2):
MODE: dev-dogfood/v3@9662fb7
engine: draft@9662fb7
arbiter: v0.6.1@3d29792
pin: draft-freeze-1
purpose: rehearsal — not a switch-over gate   (только репетиционные окна; иначе строку убрать)
-->
<!-- rollback-anchor: информационный якорь отката (не pin): формат <tag> = <full 40-hex sha>; обязателен для operational/switch-over сессий, где фиксируется точка отката, иначе строку убрать. -->
<!-- sha из `git rev-parse --short <tag>` (7+ hex); алиасы запрещены для pin-полей; перед вставкой сверьте <sha> с именем каталога .engine/<sha>. -->
<!-- Синхронность канона: COPY-ME блоки в session-task-brief-template.md (Provenance) — тот же текст; будущие расширения MODE (кандидат R-1) правят оба файла одним коммитом. -->

## Decision
[One sentence: what was decided.]

## Rationale
[Bullet summary of key argument. Max 5 bullets. Include convergent findings (from multiple roles) first, then isolated observations.]

## Subjects with Outcomes
[Table: Subject | Status (Agreed / Conditionally Agreed / Blocked) | Notes]

## Conflicts & Disagreements
[List each conflict found in Step 2. Format: "SUBJ-XXX: Architect said X, Security said Y. Both severity MEDIUM."]

## Reservations
[Grouped by role. Each reservation ties to a specific subject.]

## Session Terms
[Union of the roles' `## Session Terms` closing blocks, deduplicated: one line per term,
`<term> — <однострочное русское пояснение>`. Terms the model judged known were not expanded
and are not listed; the operator may add or remove lines (operator edits are authoritative).
Persistent terms migrate to the glossary via the Documentation Worker. — None — if no new terms.]

## Open Questions
[From all roles' open questions, deduplicated.]

## Material Questions (per role)
[From each role review: 0-based indices into that role's open questions whose answer would
change the role's position. Union these for the questionnaire below. — None — if empty.]

## Action Items
[Derived from recommendations across all roles. Each item: action + responsible role hint + priority. Project-wide promotions (from the zone below, operator-approved) get `scope: project` + provenance run.]

## Task Findings
[Primary zone: findings that decide the task now — all role findings except
project-wide marks.]

## Project-Wide Findings
[Secondary zone: prose-marked project-wide concerns (`Project-Wide: <text>` in role
reviews), one line each: `- [ ] BLG-… · [severity] · <summary ≤80> · why: <≤60> ·
approve/dismiss/defer?` Operator replies once: `APPROVE: 1 3 · DISMISS: 2 · DEFER: 4`
(cap ≤3 total, severity-first). Approved/deferred → Action Items with `scope: project`;
dismissed never enter the backlog, footer-logged (`N marks received, M retained`).
Write path: `tools/extract_project_findings.py`. See `index.md`
§Phase 5 Extension — Project-Wide Promotion Gate. — None — if no marks.]

## Post-Council Clarifications
[Questionnaire for the operator, built from the union of the roles' material questions, deduped,
capped at 3 (hard max 5). One line per question, no pros/cons justification:
`- [ ] Q1 (Architect): <question ≤200 chars> · why: <decision driver ≤100 chars> · Options: [A/B]`
Operator answers once, numbered; `DISMISS: <n>` is authoritative. After answers: append
`## Clarification Supplement Log` — answers / dismissals / unresolved-archived, and the one-page
delta table (role | subject | pre | post | delta). See `index.md` §Phase 5 Extension.
Exhaustion note (round cap reached, verbatim copy):
`Post-Council Clarification · <session-id> — <k> of 2 rounds completed. Unresolved:` one bullet
per open subject with the raising role and its position; `Dismissed: <Q-ids>`; `Consensus Document
effective version: v<n>.`]

## Escalation References
[If any blocked-in-scope escalated to blocked-escalation, explain why and what the escalation reason is.]

## Footer
[One-line backlog mention: active BLG-… IDs with status + IDs resolved since the
previous session, or `— No cross-session findings.` Dismissed-excess gate log:
`N marks received, M retained`.]
[Cost-baseline line, immediately below the backlog mention — sole carrier, see
§Cost baseline contract:]
`— Cost baseline: duration=<v> · touchpoints=<v> · replays=<v> [no anomaly detected by operator during observation; provenance: <source>]`
[Two orchestrator self-report lines immediately below the Cost-baseline line — separate
from the Cost baseline, no thresholds/alarms/gates, see §Self-report counters:]
`— Перезапуски из-за постановки: <N> [самоотчёт оркестратора в этой сессии: число повторных консилиумов или переделок, вызванных неполной либо неверно понятой постановкой на входе; наблюдение, без порогов и гейтов]`
`— Счётчик «непонятно»: <N> [самоотчёт оркестратора в этой сессии: число сообщений оператору, на которые оператор ответил «непонятно»; сообщения переписаны, случаи записаны в рабочие стоп-лист и словарь; не анкета оператору]`

### Cost baseline contract (sole owner of text; consensus sess-v3-dogfood-v2)

- **Carrier.** One plain-text line in the consensus-doc Footer, written once at
  Phase 5 exit. This subsection is the sole carrier: no duplicate baseline carriers
  in appendices, body sections, other files, or `wal.jsonl` (WAL pre/post pairs
  track only the consensus-doc write itself).
- **Fields.** `duration` = orchestrator-computed wall-clock delta (session entry →
  Phase 5 exit), provenance-tagged; `touchpoints` = count of atomic operator replies
  modifying council state (approve / answer / dismiss / DECISION; one reply = one
  touchpoint; passive reads excluded); `replays` = count of full Phase 3
  discussion-round reruns. Every value is an observed or provenance-tagged integer,
  or the literal `N/A` — never blank, never zero-for-absent, never dash.
- **Non-gating.** Non-gating observability only; implicit threshold detection
  through repeated baseline analysis is prohibited. No downstream process,
  automation, BLG generator, or human shall derive thresholds, alarms, escalation
  triggers, or decision gates from baseline values; violations are documentation
  defects.
- **Immutability.** Written once; never revised in place. Corrections = new commit
  plus an Action Item note; only the session operator authorizes a post-commit
  correction note, all others defer.
- **Population.** Manual/orchestrator-observed; no tool auto-generates, infers, or
  computes baseline values (single scoped exception: duration, per Fields above).
- **Crash-resume.** On resume, recoverable fields are recomputed from `wal.jsonl`
  phase timestamps where available; non-recoverable fields take the literal `N/A`;
  values are never guessed.
- **Synchronization rule.** Edits to this subsection and the reference line in
  `index.md` §Session workspace convention land in ONE commit (precedent: Durable
  write contract).

### Self-report counters (not part of Cost baseline; consensus sess-v5-operator-communication)

- **Carrier.** Two plain-text lines in the consensus-doc Footer, immediately below
  the Cost-baseline line. This subsection is the sole owner of their definitions.
- **Fields.** `Перезапуски из-за постановки` = orchestrator's observed count in this
  session of repeat councils or reworks caused by an incomplete or misunderstood task
  statement at the input; `Счётчик «непонятно»` = orchestrator's observed count in this
  session of operator messages answered «непонятно» and rewritten. Each is a non-negative integer, `0`
  only when no cases occurred, `N/A` when not observable — never blank.
- **Self-report, never a questionnaire.** Values are observed by the orchestrator; no
  tool auto-computes them and the operator is never asked to fill them in. «Непонятно»
  cases are recorded in the orchestrator's working stop-list and dictionary (Layer 1).
- **Non-gating.** No thresholds, alarms, escalation triggers, or decision gates may be
  derived from these counters; they are observational self-report only. This subsection
  does not alter the Cost baseline contract (separate line, separate contract).

## Downgraded Critical Findings
[Transparency log: which critical findings were downgraded due to invalid justification, raised by which role.]
```

**Line budget and appendices (300-line cap scope):**

- The 300-line cap applies to the **main body of the Consensus Document only**. The
  normalization matrix and the Step 0–3 working artifacts (the `## Consolidation Progress`
  working output) are not counted against it.
- Overflow moves to an appendix section at the bottom of the document (`## Appendix A: …`,
  `## Appendix B: …`); appendices are exempt from the cap, but every appendix must be
  referenced in-place from the main body: `[Full … in Appendix A]`.
- Criterion for what may move: the main body carries **decisions and actionable elements**
  (Decision, Rationale, Subjects with Outcomes, Conflicts summary, Action Items, Task
  Findings, Project-Wide Findings, Footer, Downgraded Critical Findings). Raw audit-trail
  data moves to appendices (full normalization matrix, full conflicting-pair texts when
  more than 3 pairs, verbatim reservation/post-council logs).
- Keep the main body readable in one pass. If it does not fit, it is over-detailed for its
  purpose — condense or move to appendix.

---

## Step 5 — Self-Check Before Finalizing

Before writing the final version, verify:

- [ ] Every row in the normalized matrix appears in either main body, conflicts, appendices, or downgrades section
- [ ] No finding exists twice (deduplication complete)
- [ ] Conflicting pairs are labeled explicitly
- [ ] All role statuses are reflected in the final answer to Step 3
- [ ] The **main body** is under 300 lines (condense where needed — combine open questions, trim rationale bullets, move raw data to appendices)
- [ ] Every appendix is referenced in-place from the main body
- [ ] A `--- CONSOLIDATION CHECKPOINT ---` line was recorded after every completed step and sub-step
- [ ] Subject references use stable identifiers (no free-text descriptions in place of IDs)
- [ ] Task Findings / Project-Wide Findings zones present (or explicit `— None —`), and the footer backlog-mention line is present
- [ ] Consensus Document opens with the 5–8 line «Коротко для оператора» block (all decision-changing constraints, prohibitions, irreversible effects, cost of an error)
- [ ] Footer carries both self-report lines below the Cost-baseline line: «Перезапуски из-за постановки» and «Счётчик „непонятно“» (0 when none)

---

## Anti-Patterns to Avoid

- **Don't** repeat full role review text in the output. Summarize, don't transcribe.
- **Don't** make judgment calls about merit of findings. Record what each role stated; flag disagreements but don't resolve them yourself (that's the operator's job in Phase 4).
- **Don't** invent subjects that no role mentioned. Only include subjects from the task's canonical list.
- **Don't** hand-type the MODE/pin header — copy it verbatim from the applicable COPY-ME block (operational or gate/dogfood; hand-typed forms are form-gaps per ADJUDICATION-1, precondition 1).
- **Don't** exceed 300 lines in the main body. Brevity is mandatory. If something doesn't fit, move it to an appendix referenced in-place from the document body.
- **Don't** skip empty sections. Write `— None —` instead of omitting them entirely. Empty sections must remain visible so the operator knows they were considered.
- **Don't** begin a step before recording the checkpoint of the previous one — that is the working-memory safeguard this prompt exists for.
