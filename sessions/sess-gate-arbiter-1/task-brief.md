# Session Task Brief — Gate Arbiter Session #1 (sess-gate-arbiter-1)

---

## Provenance (mandatory, copied to consensus-doc header)

- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood (arbiter session on v1 engine)
- **engine:** v0.6.1@3d29792 (the arbiter's own conducting engine — v1, locked Core)
- **arbiter:** v0.6.1@3d29792
- **backlog_id:** omit
- **subject-window:** gate window G, `engine: draft@9662fb7` / pin `draft-freeze-1` (sessions #1–#3)

### Session Goal

Render the gate verdict for dogfood window G per `arbiter-gate-rules.md` rules 1–8: assess whether the three completed sessions of the window (`sess-gate-1`, `sess-gate-2`, `sess-gate-3`) satisfy the acceptance criteria — two artifacts with two pins and canonical `MODE:` line each, unified window pin, completed statuses, no unclosed critical role findings, and the draft executable on itself — and issue `GATE VERDICT: PASS` or `GATE VERDICT: FAIL` with the session-status tally table and rationale.

**The arbiter's authority is verdict-only, never edits** (arbiter-gate-rules preamble). The arbiter does not edit `draft/`, `docs/`, or session artifacts.

### Mandate and Input

Conduct per `arbiter-gate-rules.md` (the sole-owner text of the gate criteria):

1. **Состав:** locked Core only — Architect + Reliability & Security Specialist + Human-Centric Designer. **No Extended roles. No role analyzer** (meta-task, arbiter session per `session-complexity-threshold.md` §Meta-task Exemption).
2. **Вход (rule 2):** inspect each window session for `task-brief.md` + `consensus-doc.md` with two pins (`engine: draft@<sha>`, `arbiter: <semver>@<sha>`) and the canonical `MODE:` line.
3. **Единый пин (rule 3):** verify all three sessions declare `draft@9662fb7`.
4. **Статусы (rule 4):** verify `completed` status of each.
5. **Проход (rule 5):** ≥3 completed on one pin, zero unclosed critical findings from the arbiter's own roles, draft executable on itself (no window session broke due to a contradiction in the draft itself).
6. **Verdict (rule 7):** `GATE VERDICT: PASS|FAIL` + session-status tally table + rationale in the consensus-doc.

### Window Evidence (input artifacts)

| Session | Topic | Status per its consensus-doc |
|---|---|---|
| `sessions/sess-gate-1/` | v2 extensions audit (CA-3, Clarification Round, Out-of-Scope) vs protocol-core | completed, conditionally resolved, 0 critical, 0 gate-blocking |
| `sessions/sess-gate-2/` | role-selection mechanism (analyzer contract, C1–C3 rubric, brief template) | completed, conditionally resolved, 0 critical after calibration, 0 gate-blocking |
| `sessions/sess-gate-3/` | session-artifact lifecycle (consolidation contract, two-zone doc, promotion tooling) | completed, conditionally resolved, 0 critical, 0 gate-blocking |

**Known adjudication point (carried by the operator into this session per `sess-gate-3` findings):** both `sess-gate-1` and `sess-gate-2` headers carry `engine:`/`arbiter:` pins in lowercase Provenance form but **lack the canonical `MODE: dev-dogfood/...` line** required by rule 2; root cause identified by `sess-gate-3` as the consolidation skeleton's missing header snippet (the skeleton did not instruct it; both sessions' orchestrators could not have known). `sess-gate-3` self-applied the fix in its own header. Rule 2 says "Отсутствие артефакта или пина ⇒ сессия не засчитывается" — the arbiter weighs: strict reading (sessions #1–#2 uncountable → <3 completed → FAIL, window restart) vs. discretionary reading (pins present + semantic intent met + root cause is a tooling defect discovered *by the window itself* → count them). The operator's prior direction (`sess-gate-3` Q5) is to hand the tally to arbiter discretion.

### Questionnaire per Role

**Architect:**
- Q1: Does each window session's artifact pair structurally satisfy rule 2 (both artifacts present, pins consistent with each other and with the freeze tag)?
- Q2: Is the draft internally executable on itself as demonstrated by the three window consolidations (rule 5: no session broke on a draft contradiction)?

**Reliability & Security Specialist:**
- Q1: Are there any **unclosed critical findings** across the three window consensus-docs that would block PASS under rule 5 (note: severity calibration already applied in-window; the arbiter checks for *unclosed critical*, not re-adjudicates severity)?
- Q2: Does the window evidence show any single-pin violation (rule 3) or status misclassification (rule 4) that strict rule application would expose?

**Human-Centric Designer:**
- Q1: Is the `MODE:`-line adjudication (strict vs discretionary) fair to the window — given the defect's root cause was the engine's own skeleton, discovered and fixed mid-window — or does strict application punish sessions for an engine defect?
- Q2: Is the tally table + rationale format sufficient for the operator to make an informed approve/override decision?

### Output Limits

- Maximum findings per role: **5**
- Maximum recommendations per role: **3**
- Maximum open questions per role: **2**
- Total output: **~120 lines** — brevity encouraged.

### Expected Discussion Rounds

- **1 round** + targeted resolution if the tally decision produces a disagreement between roles.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false`
  - Rationale: arbiter sessions run locked Core per `arbiter-gate-rules.md` rule 1; meta-task exemption applies.

- **enable_clarification_pass:** `false`
  - The operator input (adjudication context) is already embedded in this brief.

- **ca3_skipped:** `false`
  - The pass was never intended; no skip line needed.

### Task Complexity Assessment

**Classification:** Moderate (single adjudication decision with a defined rule contract; bounded perspectives). Core-only roster regardless (rule 1).

### Extended Role List

None (locked Core per rule 1 — immutable invariant).

---

## Subject List

- **SUBJ-001** `arbiter-gate-rules.md` rules 2–5, 7 — acceptance criteria, tally + verdict format
- **SUBJ-002** `sessions/sess-gate-1/` artifacts — rule-2 compliance (MODE-line gap), pins, status
- **SUBJ-003** `sessions/sess-gate-2/` artifacts — rule-2 compliance (MODE-line gap), pins, status
- **SUBJ-004** `sessions/sess-gate-3/` artifacts — rule-2 compliance (self-applied MODE fix), pins, status; skeleton root-cause finding
- **SUBJ-005** Window-level: unified pin `draft@9662fb7` / `draft-freeze-1`; draft executable-on-itself evidence (3 consolidations, no session broken by draft contradiction)

## Additional Context / Constraints

- **Verdict-only authority:** no edits to `draft/`, `docs/`, `sessions/`, `tools/`, `backlog/` (arbiter-gate-rules preamble).
- **Advisory per Instant operator approval:** the verdict informs; the operator approves it in chat. The arbiter never gates.
- **Pre-flight state at session start:** window pin engine `.engine/draft-freeze-1/` preflight-links OK (rule 8 satisfied for the window); arbiter's own v1 engine shows advisory `engine-links: BROKEN 2` (`../docs/...` legacy form in v1 — v1-exempt per rule 8, frozen tree, not a defect of this window).
- **If PASS:** the operator's approve + this consensus-doc become the basis for `switch-over-procedure.md` step 1 (pre-conditions 0.1–0.5).
- **If FAIL:** the operator records the reason; fixes land as a separate approved commit; a new freeze tag + new window follows (rule 6).
