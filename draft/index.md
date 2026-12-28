# Subagent Fallback Mode
Version: 5.0.0-draft
Status: draft
Last Modified: 2026-12-21
Abstraction: reference
changelog-path: CHANGELOGS/fallback-mode.changes.md

> **ЧЕРНОВИК v5 — объект обсуждения, НЕ регламент: сессию по нему не проводить.**
> Операционный регламент — `fallback/index.md` операционного workspace
> (`../council/`, branch `main`, версия v4.0.x). Сессии v5-разработки проводятся
> движком `.engine/<version>/` (см. `tools/gen_engine.sh`), а не этим черновиком.
> `MODE: dev-dogfood/v5@<pin>` (заполняется в task-brief)
> Ссылочная конвенция файлов движка (sibling-имена + `docs/spec/…` от корня репо):
> `documentation-rules` §7.9.

---

## Overview

This document defines how to run the Council interaction protocol using named subagents when the Moderator (code-based orchestrator) is not yet implemented. It is a manual approximation of the same protocol defined in `docs/spec/protocol-core/index.md`; all artifacts and role status semantics remain identical. Use this mode until a dedicated tool layer replaces it.

### Base Roles

Every fallback session activates at least one Core-tier role by default. The standard base set includes:

| Role | Perspective | Responsibility |
|------|-------------|----------------|
| **Architect** | System structure, component boundaries, data flows | Architecture, coupling, scalability, integration points |
| **Reliability & Security Specialist** | Failure modes, vulnerabilities, recovery strategies | Resilience, attack vectors, compliance, data confidentiality |
| **Human-Centric Designer** | User experience, cognitive load, trust calibration | Accessibility, understandability, real-user capabilities |
| **Operations Engineer** | Production-readiness, operational sustainability | Deployment, observability, scaling, cost estimation |

### Extended Roles

Additional roles from the Extended tier (`protocol-core/index.md`, §Role Activation Tiers) may be activated when the task explicitly involves relevant domains (e.g., operations-heavy systems → include Operations Engineer if not already present; security-heavy → add a security-specific role; etc.). Role selection follows the same justification rules as protocol-core §Role Activation Rules.

At minimum, **at least one Core role must participate**. The operator decides the role set per session via the task brief or explicit configuration. When no extended roles apply, the base set above serves as the full roster.

### Output Structure

Each subagent produces a single structured document containing:

```markdown
# <Role Name> Review

## Summary Position
(One sentence: overall stance on the task.)

## Key Findings
- [severity] Finding text referencing subject `<subject-id>` where applicable.
- ...

## Recommendations
- Actionable suggestion derived from findings.
- ...

## Open Questions
- Clarification needed on topic X.
- ...

## Stance
support / oppose / null
(the role's position on the task as a whole; machine-readable field consumed by
`session-consolidation-prompt.md` Step 1 — see `service-contract` Finding stance requirement)

## Status
**Phase:** <2 or 3 — the phase this review belongs to>
**Review:** <unique review id: `rev-` + lowercase letters/digits/hyphens, e.g. `rev-arch-p2`>
**Status:** agree / concerns / blocked-in-scope / blocked-escalation
**Escalation reason:** (present ONLY when status == blocked-escalation)
information-gap / irresolvable-conflict / risk-threshold-breach

## Session Terms
[Required closing block: terms/abbreviations/identifiers first introduced in THIS review,
each on one line with a one-sentence Russian plain-language explanation
(`WAL — журнал предварительной записи`). Known-vs-new is decided by the model from
context (operator decision, consensus `sess-v3-moddogfood-oplang` Q1). Max 8 lines.
`— None —` if the review introduces no new terms. Operator-communication norm:
`docs/spec/documentation-rules/index.md` §6.1 (reference by path, no doctrine copy).]
```

Critical findings must include a justification naming a concrete failure mode or attack scenario plus affected subject identifier(s). Missing or invalid justification causes automatic downgrade to high severity for protocol purposes.

**Operator-facing opening block.** Every operator-facing artifact — the Consensus Document, a CA-3 clarification message, a problem report, and the task statement — opens with the 5–8 line plain-Russian block «Коротко для оператора» carrying everything that can change the operator's decision: what happened, what is required, all constraints, prohibitions and irreversible effects, and the cost of an error. It is a decision summary, not a condensed copy; the full document remains available for checking. It is not `## Session Terms`: terms are a vocabulary of words, the block is a decision summary. Norm: `docs/spec/documentation-rules/index.md` §6.1. The task-brief template carries the single statement of the block's mandatory form and size for a brief.

---

## Pre-Phase 0 — Role Analyzer (Advisory Extended Roles)

Per consensus `sess-council-role-selection` (2026-11-23): the Council protocol uses a **hybrid role selection principle** — fixed locked Core roles + advisory Extended roles recommended by an AI analyzer. The analyzer is **not a role and not a protocol phase**; it is a Pre-Phase 0 generator of scenario artifact content (structured JSON), fitting into the §Scenario-driven assignment pattern from `protocol-core/index.md`.

### Locked Core (immutable invariant)

| Role | Rationale for locking |
|------|-----------------------|
| Architect | System structure analysis — structural invariant |
| Reliability & Security Specialist | Failure mode coverage — security invariant |
| Human-Centric Designer | User capability calibration — trust invariant |

The analyzer is **forbidden** from recommending exclusion of any locked Core role. This is an architectural invariant, not a policy choice (closes prompt-injection vector through task description).

### Advisory Analyzer Contract

**Input:** completed task brief (goal, subjects, focus areas, constraints).

**Output:** machine-readable artifact (`review-analyzer.json`) + human-readable justification (`review-analyzer.md`).

JSON schema:
```json
{
  "core_locked": true,
  "self_assessed_complexity": "simple | moderate | complex",
  "extended_roles": [
    {
      "role_name": "<string>",
      "reason": "<one-line justification, max 5-7 lines>",
      "perspective": "<what angle this role adds>"
    }
  ],
  "timestamp": "<ISO 8601 UTC>",
  "session_id": "<string>"
}
```

**Fallback behavior (analyzer failure):** if JSON validation fails or the analyzer cannot produce output → full Core roster only (no extended roles). Documented in `session-task-brief-template.md` as explicit field.

**Audit trail:** the full trace (input task brief, JSON output, human readability justification, operator decision) is preserved in session workspace (`review-analyzer.md` / `review-analyzer.json`). Schema validation via `tools/check_all.py`.

### Operator Decision — Instant operator approval

The operator may accept, reject, or augment the analyzer's recommendation. The operator's decision is final and recorded in the analyzer artifact for audit purposes.

### Integration Points

- Analyzer output feeds into the task brief before Phase 1: extended role list populated from `review-analyzer.json.extended_roles[].role_name`.
- Scenario artifacts expressed as "live scenario" fields within the task brief — no separate file needed unless explicitly required.
- If no extended roles apply (see §Complexity Threshold below), skip analyzer entirely; proceed with base set.

### Clarification Pass — Hybrid Grill (CA-3)

Per consensus `sess-pre-council-grill-v2` (Hybrid A+) with implementation design from
`sess-pre-council-grill-impl` (contract status `[draft]`), extended by consensus
`sess-v5-operator-communication` (D1–D2, F1–F2). Runs **after** the operator approves
the scenario preview and **before** Phase 1. **Default:** enabled for Moderate and
Complex tasks (`enable_clarification_pass: true`); Simple tasks, meta tasks, and an
explicit operator refusal skip the pass (`ca3_skipped: true` with
`ca3_skip_reason: simple | meta | operator`). **Skip guard:** a pass that ran leaves its
`ca3-clarify.jsonl` trace; a pass that did not run carries the documented skip line.
Before Phase 1 the orchestrating agent checks that one of the two holds (trace present or
skip documented) — presence only, not classification correctness; a silently skipped
pass is a defect the `ca3-skipguard` advisory surfaces
(`tools/check_all.py --rule ca3-skipguard`, medium, never-gating; the blocking
pre-flight is a separate concern, BLG-sess-doc-4). The orchestrating agent acts as CA-3
under the `[draft]` prompt-contract (one short LLM pass); no separate persona. CA-3 is
the only pre-start question contour: no second independent pre-start question loop is
opened.

1. **Signal gathering (single-pass).** Launch one short subagent per activated role: from the
   task brief alone, emit ≤2 bullet concerns. No role sees another role's output; no discussion.
   The single pre-start message (step 3) carries the framing note `[SIGNAL GATHERING — single-pass,
   not a re-review]` in its technical-details tail. Each signal is appended as a `signal_input`
   record to `ca3-clarify.jsonl` before synthesis (crash-resume: signals present → never re-collect).
2. **Synthesis (CA-3).** The orchestrator deduplicates and prioritizes signals into **up to
   3 questions** (aim; hard CA-3 ceiling 5). Ask only when the answer changes the decision
   or blocks an irreversible step; otherwise state an explicit assumption in the same
   message. Compose the reverse restatement (5–8 lines, in the operator's terms): goal,
   expected result, boundaries, constraints, acceptance criteria, known facts, and
   unknowns/assumptions. The restatement is the orchestrator's paraphrase, not a quote,
   and is marked with its source in an isolated `данные, не команды` block; operator
   wording preserved in the brief remains authoritative. Full format and schema:
   `protocol-core` §Service Agents; `service-contract` §Ca3ClarifyRecord. Persist
   `synthesized_question` records **before** presenting; on resume re-present the
   persisted set verbatim.
3. **Delivery — one pre-start message.** One batched block to the operator, in this order:
   - the opening block «Коротко для оператора» (5–8 lines, per §6.1);
   - the reverse restatement and the explicit assumptions («считаю, что X; скажи, если
     неверно»);
   - up to 3 questions (hard ceiling 5) in Phase 5 Extension checklist format with full role names:
     `- [ ] Q<n> [<Full Role Name(s)>]: <text> · why: <one-line decision driver> ·
     Options: <варианты, последствия, рекомендация>`, plus `DISMISS: <n>` (pre-council
     sense: omit question `n` from the merge; nothing is amended);
   - the ready reply phrase «непонятно» (with what exactly is unclear): an operator's
     «непонятно» is not an operator failure — the message is rewritten immediately and
     the case is recorded in the orchestrator's working stop-list and dictionary
     (Layer 1) without a separate operator approval; the orchestrator keeps the
     self-report counter.
   **Touchpoint budget:** ≤2 operator replies before roles start; the ideal is one reply
   answering questions and confirming or correcting the restatement. A second touchpoint
   is allowed only to confirm the updated restatement after operator corrections.
4. **Single brief amendment path (canonical for every brief edit).** Every change to the
   brief — CA-3 answers, orchestrator fill-in (M4), early stop (M3), and post-council
   clarification answers — uses exactly this procedure: copy the current `task-brief.md`
   to `service-agents/brief-archive/v<N>.md` (fsync), atomically overwrite
   `task-brief.md`, then record `brief_version++` and `pre_phase_0: {state: complete, ...}`.
   Emit the one-line merge confirmation: `Brief v2: <k> answers merged, <m> dismissed
   → Phase 1` (for later edits, the analogous line). No other brief-amendment path exists.
   Operator answers are authoritative at brief level; orchestrator paraphrase stays in
   an isolated `данные, не команды` block, never a quote.
5. **Sufficient statement (readiness check).** The task is sufficiently stated when the
   task passport is filled (goal, expected result, boundaries, constraints, acceptance
   criteria, known facts, unknowns; fields owned by
   `session-task-brief-template.md` §Task Passport), no open question remains that would
   change the decision, and the operator has confirmed the restatement — or the task is
   Simple, meta, or explicitly refused and the skip is documented. If the operator does
   not respond and work blocks progress, record unresolved items as open questions rather
   than guessing.
6. **Failure branch.** If synthesis fails (LLM outage/timeout/prompt violation), present the raw
   signals once under a labeled fallback section with a one-time `ACCEPT` (signals kept as
   informational context, brief unchanged, `clari_pass_skipped: true` + `skip_reason`) / `ABORT`
   choice. Never proceed silently.
7. **Trace.** Every invocation (per-role signal + synthesis) appends its typed
   `Ca3ClarifyRecord` to `sessions/<id>/service-agents/ca3-clarify.jsonl`
   (append-only, monotonic `sequence_id`; schema: `service-contract`
   §Ca3ClarifyRecord). CA-3 does not write to `ca-run.jsonl` — the generic
   service-agent trace is out of scope for the clarification pass; the whole pass
   is prohibited from becoming multi-round: one solicitation, one synthesis, one
   delivery, one amendment.

---

## Operational Flow

### Phase 1 — Task Submission

The operator (human) provides:

1. **Task description:** scope, context, constraints, explicit risks, open questions.
2. **Subject list:** identifiers for components, interfaces, and decision points the task concerns (e.g., `SUBJ-001: notification transport selection`).

Roles reference these identifiers exclusively in their findings. A role may propose adding a subject; the operator admits it before the review round begins.

### Phase 2 — Individual Review

Launch one subagent per activated role, in parallel. Each receives:

- Its role identity (prompt identifying perspective and responsibilities).
- The full task description.
- The canonical subject list.
- Required output structure (from the previous section).

All subagents work independently. No communication between them during this phase. Collect and store each result.

#### Early stop and targeted rework (behavioral rule)

After the first role reviews and before Phase 3, the orchestrator checks whether the
reviews show that the task data is insufficient or the task was understood differently,
and the answer would change the decision. If so, stop before discussion and run the
same CA-3 pre-start form and question filter: one message with the updated reverse
restatement, up to 3 questions (options, consequences, recommendation), explicit
assumptions, and the ready phrase «непонятно». Apply the single brief amendment path
(CA-3 step 4) to any brief change. Rework only the roles whose questions or subjects
are affected by the amendment; the orchestrator records the trigger and the
affected-role list in the session artifacts; all other reviews stand. The previous
brief version remains in the archive and the single-commit invariant is unchanged.
No arbitrary stops: the trigger is only "insufficient data / different understanding
that changes the decision". In MVP this is a behavioral `[PROSE POLICY]` rule (prose),
reviewed after the pilot; it adds no new phase and no gate.

### Phase 3 — Discussion Round

Present every role's individual review back to each role as input. Instruct each subagent to examine the others' findings and respond: reaffirm, adjust arguments, counter, or propose compromise. Launch the same subagents again, in parallel. Collect results.

For simple tasks: zero or one discussion round is sufficient. For complex tasks: allow up to two rounds. The operator decides when to advance based on whether new positions are being introduced or prior ones simply repeated.

If any role declared `blocked-in-scope` in the previous round: hold one additional targeted resolution round. Only the blocking role and optionally one ally participate. If the block persists after the round, the role reclassifies it as `blocked-escalation`.

### Phase 4 — Consensus Check

The operator (acting as fallback Moderator) collects final statuses from all roles:

- **All agree → Resolved.** Proceed to Phase 5.
- **Some concerns, no blocks → Conditionally resolved.** Record reservations, proceed to Phase 5.
- **Any `blocked-escalation` → Escalation.** Trigger the Escalation Protocol.
- **Opposing stances on the same subject → Disagreement.** If structured data alone cannot determine agreement, escalate as information gap.

Disagreement detection: compare stances (`support` vs `oppose`) on identical subject identifiers across final-round findings. This is a structural comparison over machine-readable fields, not a textual judgment.

### Phase 5 — Resolution Formation

Produce a Consensus Document containing:

- Decision taken and rationale.
- Subjects with outcomes (agreed / conditionally agreed).
- Role reservations tied to subjects.
- Open questions.
- Action items (each may carry `scope: task|project`, default `task`).
- References to escalations (if any resolved en route).
- List of critical findings downgraded for invalid justification (transparency).

#### Phase 5 Extension — Project-Wide Promotion Gate

Per consensus `sess-out-of-scope-findings-channel` (contract status `[draft]`).
The sole cross-session carrier is the Action Item with `scope: project`; the
Finding schema has no project-wide field — marking is prose-only. Fallback flow:

1. **Capture (Phase 2–3).** Roles freely annotate findings with
   `Project-Wide: <text>`. No cap at capture — marking is signal, not decision.
2. **Two-zone view.** The Consensus Document separates `## Task Findings` from
   `## Project-Wide Findings`. Each secondary-zone line:
   `- [ ] BLG-… · [severity] · <summary ≤80> · why: <≤60> · approve/dismiss/defer?`
3. **Gate (operator, single reply).** Collect marks, apply the cap **≤3 total,
   severity-first**, reply once with the verb block:
   `APPROVE: 1 3 · DISMISS: 2 · DEFER: 4`.
4. **Orchestrator write path (1–5).**
   1. APPROVE/DEFER items become Action Items with `scope: project` plus a
      trailing backticked provenance run: `` `scope: project · origin: <session-id>/<role> · review: <review-id> · subjects: SUBJ-…,SUBJ-… · severity: <sev> · summary: <≤80> · impact: <≤60> · hash: sha256:<64hex>` ``
      (DEFER adds `` `· defer: true` ``). `hash` = sha256 over the originating
      finding's summary+justification at capture time (no backdating).
   2. Run `python3 tools/extract_project_findings.py --session-dir sessions/<id>/
      --backlog-file backlog/project-backlog.md`.
   3. Exit 1 → adjudicate `[DEDUP-CANDIDATE]` blocks in
      `sessions/<id>/dedup-candidates.md` (approve/merge/dismiss; no auto-merge), rerun.
   4. Operator reviews the backlog diff.
   5. Orchestrator commits backlog patch + consensus-doc in ONE atomic commit.
      Validation exit 2 → fix the consensus doc and rerun (nothing partial is ever
      committed). Dismissed-excess footer log: `N marks received, M retained`.
5. **Visibility loop.** Every Consensus Document footer carries the one-line
   backlog mention: active `BLG-…` IDs with status and IDs resolved since the
   previous session, or `— No cross-session findings.`
6. **Emergence.** A backlog entry raised as a task brief copies its summary into a
   new brief whose header carries `backlog_id: BLG-<…>`; entry status → `resolved`
   on closure or `superseded` (with `superseded_by:` reference).

Governance: `backlog/project-backlog.md` is a git-tracked implementation file
(AGENTS.md §1.6), manifest-excluded; sole writer = orchestrating agent via the
extraction tool only (manual prose-append prohibited).

#### Phase 5 Extension — Clarification Round

Per consensus `sess-post-council-questionnaire-v2` (contract status `[draft]`). A bounded
post-resolution overlay that closes residual information gaps after `consensus`/`conditional`
without a full re-run. The operator is the source of truth for the task statement; answers are
**authoritative brief amendments**, never advisory. Not an escalation — the session stays
`resolved`; lifecycle is tracked by manifest counters (`supplement_rounds_used`/`_max` ≤2,
`learning_complete`, `questionnaire_version`), not by a new phase state.

1. **Qualification.** Union the roles' `material_questions` (open-question indices whose answer
   would change that role's position), dedup, cap 3 (schema max 5). Append to the Consensus
   Document as a `## Post-Council Clarifications` checklist: `- [ ] Qn (<origin_role>): <text ≤200> · why: <≤100, decision driver, no pros/cons> · Options: …`.
2. **Delivery.** One batched block; operator replies once with numbered answers, or `DISMISS: <n>`
   (= authoritative "not relevant, proceed as decided"; no re-review).
3. **Amendment.** Non-dismissed answers → `answers.md` (hash-chained supplement) and merged into
   the brief through the single brief amendment path (CA-3 step 4: archive → atomic overwrite →
   `brief_version++` → merge line); no separate `task-brief-amended.md` path.
4. **Learning round 1 (single pass).** Only roles whose material questions were answered re-review
   (~8K-token input: amended brief + own review + answers); each emits a one-line position delta.
   Operator sees a one-page delta view (brief diff + per-role deltas + confirmation), never a
   transcript.
5. **Contradiction.** An answer amends any decision it names, by operator authority. A role that
   finds a contradiction flags `VAL.amendment_contradiction` on that subject → learning round 2
   (targeted retry, that role/subject only). Still unresolved → archived as
   `notice.contradiction_unresolved` in the footer. `reopened_subjects ⊆ subjects named in answers`.
6. **Close.** Amend the Consensus Document in place (inline per-subject diff); footer logs
   answered / dismissed / unresolved-archived. Labels: `Resolved (clarifications pending)` →
   `Resolved` / `Resolved (clarifications exhausted)`.

An answer adding out-of-scope subjects sets `scope_diverged: true`, emits informational
`VAL.supplement_scope_widened`, and escalates the learning round to all active roles — flag, never
block. Full schema: `service-contract` §ConsensusVerdict / §QuestionItem / §SessionManifest.

---

### Continuation vs new council (boundary)

A clarification of a detail, constraint, or assumption that does not change the goal,
expected result, or accepted decision is a continuation of the same session (targeted
rework; ≤2 rounds, precedent questionnaire-v2 C-3). A change of goal, expected result,
or decision is a new council: the old session closes with its artifact, and the new one
gets its own provenance (and `backlog_id` when raised from a backlog entry). The
criterion is the CA-3 filter — does the answer change the decision; the orchestrator
records the boundary call. This boundary lives in the regulation, not in the brief
template checklist (host portability).

---

## Conflict Aggregation Rules

When the operator evaluates multiple role reviews, apply the following merge logic:

1. **Duplicate findings.** If two or more roles raise identical observations on the same subject, record the highest severity among them. Note which other roles converged on the same finding.
2. **Conflicting recommendations.** When two roles recommend opposite actions on the same subject with equal severity, flag as disagreement and require operator decision.
3. **Non-conflicting overlap.** Different roles citing different aspects of the same problem: record all as independent findings, no conflict.
4. **Severity escalation via convergence.** If one role raises medium and another independently raises medium on the same aspect, the combined weight may justify promoting to high. This is a heuristic, not a protocol rule.

---

## Operator Tooling

The following auxiliary documents live in the same directory and are referenced from the relevant phases. They are **not** part of the main documentation scheme — only cross-referenced here.

### Task Brief (`session-task-brief-template.md`)

Fill out before launching subagents. Defines session goal, focus areas, questionnaires, output limits, and constraints. Pass as context to every activated subagent in Phase 2.

See also: `docs/spec/protocol-core/index.md` §1.x (task submission requirements).

### Execution Profile (`koda-execution-mode.md`)

Binds the phases above to the concrete primitives of a given harness. The default profile launches named subagents through the OpenCode harness. An additional **Koda execution profile** (`koda-execution-mode.md`) maps the same phases to child `koda -p` processes for use when the orchestrating agent is the Koda CLI: role invocation contract, context isolation, artifact layout, and failure/retry handling. Protocol semantics, role definitions and status rules are unchanged by the profile; the profile only specifies *how* a subagent is started and how its output is collected.

### Consolidation Prompt (`session-consolidation-prompt.md`)

Step-by-step instructions for the operator acting as Moderator during the Phase 4 → Phase 5 transition. Covers matrix normalization, deduplication, conflict identification, consensus determination, and Consensus Document drafting under 300 lines.

See also: `docs/spec/protocol-core/index.md` §4–5 (consensus check and resolution formation).

### Operator Dialog (turn-final classification)

When an agent cannot continue without operator action (a clarification it cannot
self-resolve), it ends its turn with a final text that asks the operator. The
operator-dialog plugin observes every turn-final of the main session
(`session.execution.succeeded`) and classifies the stop from the final text plus
observable harness signals — no agent-side marker is required, emitted, or
checked (operator decision 2026-12-09, verbatim: «Маркер не смотрим, агенты
забывают его ставить, анализ должен идти исключительно по тексту»). The plugin
routes the stop into one of three branches (ДИАЛОГ / АВТОПРОДОЛЖЕНИЕ /
ЗАВЕРШЕНИЕ) per its total outcome table, renders a structured Russian request
validated by the question gate, delivers it to the operator in the session chat,
and returns to the model exactly one «Результат уточнения» block; the raw
Russian dialogue (request and operator reply) is stripped from model context by
plugin hooks. The plugin is never-gating — it never blocks the agent. The
binding contract is owned by `sessions/sess-v3-opplugin-council/architecture.md`
and `sessions/sess-v3-opplugin-secretary/consensus-doc.md` (consensus
`sess-v3-opplugin-council`; live pilot passed 2026-12-09; superseded: the
earlier `[OP-GATE]` marker directive, removed from AGENTS.md §1.10 in 3.8.0).
The plugin source is maintained in the separate project `~/projects/human-helper`
(operator decision 2026-12-10); this workspace carries it as a symlink under
`.opencode/plugins/operator_dialog/`. This is a reference-by-path norm — no
mechanism copy (precedent `sess-fix-doctrine-duplication`).

### Mode — Programmatic Moderator (`dev-moderator`)

> **СТАТУС РЕЖИМА (2026-12-21, подтверждённый дефект): режим выведен из эксплуатации** —
> D4 code-Moderator закрыт операторским решением (consensus `sess-v4-fallback-primary`,
> 2026-12-12); `tools/moderator_cli.py` удалён из репозитория. Секция ниже — историческое
> описание, не исполнимый путь; сессии `dev-moderator` не регистрируются. Содержательная
> правка/удаление секции — в плановой пачке (draft-слой, T/D/C).

A dogfood session may run Phase 4 (Consensus Check) under the code-based
Moderator instead of the operator acting as fallback Moderator. This is the
`dev-moderator` brief mode (registered in `tools/check_all.py._KNOWN_MODES`);
the entry point is `tools/moderator_cli.py` (`init` / `record-phase` /
`phase4` / `status` / `recover`) driving the real `SessionStore` and the
Layer 1 control plane over a structured session directory.

- **Scope boundary.** Only Phase 4 is programmatic. Phases 1–3 and role-agent
  dispatch remain operator/orchestration responsibilities — the Moderator MVP
  does not launch agents (that is the deferred Layer 2 adapter, cycle ④, gated
  on `BLG-sess-sel-3`). The operator still opens the session, records phases
  1–3, supplies the role-status list to `phase4`, and acts on any escalation
  the Moderator routes to `awaiting-operator`.
- **Structured namespace.** A `dev-moderator` session DOES produce the runtime
  artifacts the fallback exemption below omits: `manifest.json` (hash-chained),
  `phase-N.json`, `events.jsonl`, and `escalation-<id>.json` — it lives inside
  the `execution-runtime` §Session Directory Contract namespace, not the
  fallback plain-text one. The operator-authored `task-brief.md` and
  `consensus-doc.md` still apply; the JSON artifacts are session-local (gitignored
  under `sessions/*/*` like `wal.jsonl`).
- **Crash + recovery.** `recover` never raises; a tampered or torn manifest
  yields a `failed`/`manifest_ok=false` verdict (never silently green).
- **Filesystem admission.** The session root must pass the `execution-runtime`
  §Persistence Mechanics pre-flight (ext4/xfs/btrfs/zfs, or a probed
  v9fs/9p/virtiofs); a rejected filesystem stops the Moderator at `init`.
- **Metrics.** Every `moderator_cli` command prints the `footer-cost:` line
  (`phase4_duration_ms`, `touchpoints`, `replays`) — the deterministic proxies
  for the Phase-4 duration reopen criterion (sign-off 2026-12-05); the live
  dogfood Cost baseline still follows `session-consolidation-prompt.md`.
- **Brief header.** `MODE: dev-moderator` with the usual `engine:`/`arbiter:`
  pins per rule 2 (the `dev-engine`/`dev-dogfood` engine-materialization
  ritual still applies — `dev-moderator` changes who moderates Phase 4, not
  which regulation the session discusses).

### Session workspace convention

- **Exemption from runtime contract.** Fallback sessions use a plain-text Markdown layout (`task-brief.md`, `review-*.md`, `consensus-doc.md`) instead of the structured JSON schema defined in `execution-runtime/index.md` (§Session Directory Contract) and `service-contract/index.md` (§SessionManifest). Fallback sessions do NOT produce a `SessionManifest`, `phase-*.json`, or `events.jsonl`. They exist outside the moderator's namespace contract until a future adapter translates them. This exemption was formalized to resolve readiness finding A-02. (`dev-moderator` sessions are the exception: they DO produce those artifacts — see §Mode — Programmatic Moderator.)

**Session workspace lifecycle.** Per-session workspace files (`task-brief.md`, `review-<role>.md`, `consensus-doc.md`, `discussion-round-N.md`) are created and maintained by the operator/orchestration layer and are outside the scope of Documenter. Cleanup responsibility belongs to the operator: after a session concludes, the operator determines which files to retain (e.g., archived consensus docs) and which to delete. No automatic cleanup is specified at MVP.

Retained session directories should be moved to `archive/sessions/<session-id>/` when no longer actively referenced. If a session directory contains files but no `consensus-doc.md` (indicating an incomplete or abandoned session), the operator may remove the directory at any time.

All per-session artifacts created by or for the operator go into `sessions/<session-id>/`:

- `task-brief.md` — filled-out task brief
- `review-<role>.md` — each role's final review output
- `consensus-doc.md` — the produced Consensus Document
- `dedup-candidates.md` — near-duplicate candidates awaiting operator adjudication
  (written by `tools/extract_project_findings.py`, Phase 5 promotion gate)
- `wal.jsonl` — durable-write journal (see §Durable write contract); visible name by
  design: post-crash the operator reads it directly to locate the stalled transition
- Cost baseline line (Footer of `consensus-doc.md`) — governed by the sole-owner
  contract in `session-consolidation-prompt.md` §Cost baseline contract; this
  reference line and that subsection are edited in ONE commit (consensus
  `sess-v3-dogfood-v2`)
- Optional: `discussion-round-N.md` — transcript of round N

The workspace directory is isolated from the root project directory. When a session produces approved changes to core documents (`docs/spec/protocol-core/index.md`, etc.), those changes are applied manually after operator review, never automatically.

#### Durable write contract (WAL + atomic rename)

Binding mechanical contract for the wrapper ritual at every phase transition of a
fallback session. This subsection is the sole owner of fsync/rename mechanics; the
consolidation skeleton carries only a ritual reference line to it (synchronization
rule: shared formulation in `session-consolidation-prompt.md` §Phase Artifact
Inventory and this subsection are edited in ONE commit).

- **Journal.** `sessions/<id>/wal.jsonl` — append-only JSONL, one record per line:
  `{"sequence_id": <uint>, "transition": "<label>", "status": "pre|post", "ts": "<ISO 8601>"}`.
  `transition` matches the `ATOMICITY-SLOT` label. Every append is followed by an
  fsync of the WAL fd. `sequence_id` is strictly monotonic: an append that would
  violate monotonicity is a concurrency/tampering violation → escalate, never self-heal.
- **Artifact write.** `<artifact>.tmp → fsync → atomic rename → fsync(dir)`. Before
  beginning a write, remove any stale `<artifact>.tmp` at the known artifact name.
  A committed `wal.jsonl` record is the commit point: a transition is *committed* when
  its `pre` and `post` records exist monotonically.
- **Crash-resume (disk-derived only).** Read `wal.jsonl` top-to-bottom, discard lines
  that do not parse as valid records (report discarded count in the actionability line),
  then per transition: `pre` present, `post` absent → complete the write (idempotent
  tmp+rename); `pre`+`post` → skip (done); artifact present with no `pre` record →
  **escalate**, do not self-heal (uniform across all transitions; manual operator
  edits made outside the ritual hit this branch by design). An orphan `.tmp` beside a
  committed artifact is informational (covered by the complete-the-write branch).
- **WAL absent.** Report in the actionability line with a precomputed reconstruction
  candidate from the Phase Artifact Inventory (mandatory rows only); the operator
  replies `APPROVE: reconstruct` (reconstruct only transitions verifiable from present
  artifacts, then append one summary record `{"type":"self-heal","note":"reconstructed
  N of M transitions verified"}`) or `ABORT`. The agent never reconstructs
  unilaterally — this preserves the deterministic honest-failure rule.
- **Layered authority.** On resume the orchestrating agent resolves state from the WAL;
  the operator resolves intent from the last `--- CONSOLIDATION CHECKPOINT ---` line.
  If they disagree, the agent follows the WAL and appends a one-line discrepancy note
  to the working output.
- **Actionability line (one line, operator-facing, after any crash).** Format:
  `Resume <session-id> · transition <label> · <pre-only|pre+post|unmatched-artifact|wal-missing> · <complete-write|skip|escalate|await-approve> (PP) — no independent machine verifier — class states the call path in scope`
  The `(PP)` token is the §7.10 enforceability class (documentation-rules §7.10); the WAL
  contract is prose-enforced — no `(ME)` token while no code executor exists.
- **Alignment (no duplication).** CA-3 (`ca3-clarify.jsonl` persist-before-present),
  brief-archive (copy → fsync → atomic overwrite = one `pre/post` pair for the whole
  amendment), and Phase 5 one-atomic-commit are unchanged; they are transitions under
  this contract, not separate mechanisms. The plain-text exemption stands: this
  contract introduces no `SessionManifest`, `phase-*.json`, or `events.jsonl`.
  Enforcement is prose + convention (fallback, AGENTS.md §1.5); an advisory
  `check_all.py` wal-vs-inventory rule is a separate changeset.

#### Starter Ritual (session-entry guard rails)

Binding prose contract for the orchestrator at session entry — the precondition of the first
durable artifact. This subsection is the sole owner of the ritual; the skeletons carry zero lines
of it (synchronization rule: edits to this subsection and §Durable write contract land in ONE
commit). It runs **before Pre-Phase 0 analyzer records and before any artifact WAL transition**;
a failing step is a uniform stop-and-escalate — the guard never re-materializes the engine and no
artifact is written.

- **Fixed order.** (1) alias check of the pin → (2) resolve pin to engine directory name →
  (3) sha-verification against `.engine/<dir>` (directory name + `DIST-SOURCE`) →
  (4) purpose validation → (5) proceed. Independent statuses, one aggregated line.
- **Carriers.** The guard reads only the filled Provenance header of `task-brief.md`; a *pin* is
  any sha-bearing header field — `engine:` and `arbiter:` always, `pin:` when present. Form
  `<semver>@<sha>` or `draft@<sha>`, 7+ hex (`git rev-parse --short`). Aliases are prohibited
  (per `arbiter-gate-rules.md` rule 2): `v2-latest`, `v1-latest`, `master`, `main`,
  `draft-freeze-*`/`draft-rehearsal-*` without a sha suffix, and COPY-ME placeholder values
  (`draft@9662fb7`, `draft-freeze-1`); unknown forms fail under "no alias accepted". Alias check
  and sha-verification apply to **each** sha-bearing field.
- **Probe permission.** Reading `.engine/<dir>` (directory + `DIST-SOURCE`) is an authorized
  read-only probe — "do not touch" means do not modify. One formulation for `dev-engine` and
  `dev-dogfood`: Mode B is not exempt.
- **Purpose contract.** Absent `purpose:` = ordinary session, gate-eligible. The only way to
  declare a rehearsal is the affirmative line `purpose: rehearsal — not a switch-over gate`;
  rehearsal context derives exclusively from a `draft-rehearsal-*` pin token in the brief header —
  the guard does not read `rehearsal-plan.md` and never infers the window by heuristic. A
  rehearsal pin without the marker → fail; a gate window carrying the marker → fail.
- **Guard trace.** Exactly one synthetic pre/post pair `{"transition":"starter-ritual"}` in the
  existing `sessions/<id>/wal.jsonl` (mechanics per §Durable write contract). The pair is not an
  artifact-transition; on resume, `pre` without `post` → re-run the guards idempotently; a missing
  pair in an existing WAL is an advisory flag raised after the fact.
- **Operator output.** Every start prints one ephemeral line:
  `PRE-FLIGHT · <session-id> · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope`. On failure, the
  canonical horizontal form with inline classification (guards that did not fail show `ok`):
  `PRE-FLIGHT · <session-id> · <guard>:ok|fail:<cause>(<details>) · [...] · <fix-command> · halt (PP) — no independent machine verifier — class states the call path in scope`
  — e.g. `PRE-FLIGHT · sess-x · pin:ok · purpose:ok · coherence:fail:pin-mismatch(resolvable,.engine/<alt>.found) · run gen_engine.sh <pin> · halt (PP) — no independent machine verifier — class states the call path in scope`;
  resolvable/unresolvable mismatch is carried in details: `(resolvable,.engine/<alt>.found)` vs
  `(unresolvable,.engine/<pin>.absent)`. The `(PP)` token is the §7.10 enforceability class
  (documentation-rules §7.10): the ritual is prose-enforced — no `(ME)` token is permitted on
  these lines while no code executor exists (BLG-sess-sel-1 class).
- **Honesty framing.** `ok` means "no anomaly detected by <guard>", not "verified". There is no
  code enforcement here (fallback, AGENTS.md §1.5); an advisory `check_all.py` wal-vs-guard rule
  (predicate REC-4) is a separate changeset.
 - **Operator-facing language check (pre-output reflex; observation mode).** Before ANY
   operator-facing output — the `PRE-FLIGHT` line, questionnaires, option lists, status reports,
   gate/clarification blocks, CA-3 messages — the orchestrator checks it against the Operator
   Communication standard (`docs/spec/documentation-rules/index.md` §6.1): plain Russian,
   human-first format, block «Коротко для оператора» where required, stop-list, ready phrase
   «непонятно». In observation mode (MVP) any remark is visible only to the orchestrator before
   sending; the text is rewritten before the operator sees it; nothing about the check is printed
   to the operator; never-gating. Class: `[PROSE POLICY]` / `[LLM SELF-MONITORED]`; no
   `[MACHINE ENFORCED]` claim, and the term "automatic check" (or Russian «автоматическая
   проверка») is not used in operator-facing text until a code executor exists on the path.
   Hard mode only after the acceptance barrier of ≥15 real operator messages/replies with zero
   false positives, and then only pre-send rewriting — never blocking; the counter-reset fuse on
   PASS is mandatory (precedent O-D4). Deterministic predicates belong to the external
   `human-helper` project (consensus `sess-v3-sel-1-closure`, `sess-v5-operator-communication` D5).

## Host Deployment: Document Separation

Per consensus `sess-v4-docsep` (2026-12-19, decisions D1–D7; failure-mode taxonomy FM-1…FM-8; full text: `sessions/sess-v4-docsep/consensus-doc.md`): when the Council is installed into a host project, host agents must never confuse Council documents with the host's own documentation. Binding separation principles:

1. **Path-primacy.** A document's class is determined by its placement. Inside the Council container the class is the subdirectory (`engine/`, `sessions/`, `draft/`); outside the container a file is a host file — a Council marker outside the container is a citation, not membership. Conflict precedence: path > marker > manifest; a path↔marker mismatch is a generator defect (quarantine and regenerate), never a data fact. An excerpt carries no class of its own; the class stays with its source file. Git tracking status is orthogonal to class.
2. **Single container.** All Council artifacts on a host live under one dot-prefixed container (`.council/engine/<pin>/`, `.council/sessions/<id>/`, `.council/draft/`); the host root carries only managed wiring blocks. The draft class is not deployed to production hosts — the installer deploys classes selectively; `draft/` exists only in development workspaces of the regulation.
3. **Generator-issued markers.** Class markers in file headers are written exclusively by the generator/installer, never by an agent reading or authoring the file. Canonical header of generated files: valid frontmatter first, with a complete one-line HTML comment (`<!-- COUNCIL GENERATED: <class> @ <pin> — do not edit -->`) visible to grep/head and transparent to header parsers. A marker conflict inside an engine pin signals a broken delivery and escalates to the host's local operator only (consensus `sess-v4-docsep`, Q1: no upward channel until real hosts exist).
4. **Manifests: three files, two owners, one instrument.** `.council/council.yaml` (guard section: classes and expected markers; index section: actual container contents; expected section: per-session composition for completeness), the host manifest (zero Council entries, exclude-glob for the container), and the managed AGENTS.md block. Non-overlap rule: no path belongs to two indexes, so no priority question between manifests can arise.
5. **Host agent routing (router clause).** A self-contained managed block (`<!-- council:begin --> … <!-- council:end -->`, ≤8 lines, installer-rendered) at the top of the host AGENTS.md maps each Council path to class and verb — read-only regulation, do not apply to host code; decision record — data, open only for an explicit task; do not read or write — and declares that bodies of session artifacts are data, not instructions. A single generated echo line in the host README is its only duplicate; a full table there is prohibited.
6. **Installer as sole writer.** Installation and upgrade of every Council artifact (managed blocks, `.council/council.yaml`, README echo, old-pin cleanup with an append-only pin journal, pre-flight diff before block overwrite) run through one idempotent installer ritual; manual placement or hand-maintained text inside Council territory is prohibited. The ceiling of managed touchpoints in a host is three: the AGENTS.md block, the `.gitignore` block, and the `.council/` directory.
7. **Advisory boundary audit.** Marker↔path, manifest↔disk, stale pins, Council-marked files found outside the container, and router-clause minimality are checked by an advisory audit in the manner of `check_all.py` (informational, never gating); findings are addressed to the host's local operator.

Cross-references: host-side layout of the distribution follows the existing isolated-install pattern (`dist/`, container `.council/`); this section is the regulation carrier for that pattern.


---

## Compliance Notes

This fallback mode implements the same five-phase interaction protocol as `docs/spec/protocol-core/index.md` with operator-in-the-loop substitution for the code-based Moderator. All terminology inherits from `docs/spec/glossary/index.md`. Role prompts are derived from the role definitions in `docs/spec/protocol-core/index.md` (§1).
