# Session Task Brief — Switch-Over Control Session (v2.0.0 go-live verification)

## Provenance (mandatory, copied to consensus-doc header)
MODE: operational/v2.0.0
- **worktree-path:** /home/pn/projects/council
- **mode:** operational
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (routine operational verification session, not a gate window)

## Session Goal

Verify that the v2.0.0 operational regulation is executable end-to-end from the root
operational workspace: one real, ordinary session conducted by the v2 engine produces a
valid consensus-doc with correct MODE/pin/artifact handling. This session is the
switch-over control gate (procedure step 7.4); its outcome is reported to the operator,
who decides pass vs. fix-and-retry vs. Appendix A rollback.

## Task Under Discussion (chosen by operator 2026-11-29)

**Post-window fix plan, item A-1** (arbiter routing from `sess-gate-arbiter-1`, GATE VERDICT
PASS): codify the bounded precedent recorded in ADJUDICATION-1 — *"missing canonical MODE
**form**, with both pins present and consistent, a semantic mode-declaration present, and
root cause traced to a known engine-skeleton defect ⇒ remediable formatting, session
countable"* (which does **not** extend to absent mode/pins/artifacts) — into the arbiter
guidance / rehearsal-plan, and register a **rule-2 text-amendment candidate** for the next
freeze (Architect: "the arbiter should not legislate from the bench twice"; SUBJ-001).

Scope is **A-1 only**. A-2 (skeleton MODE/pin snippet) and A-3 (provenance raw-snippet disk
reference) target files under `fallback/` and are DEFERRED to a separate confirmed-defect fix
under a named operator approve — out of this control session's scope (operational-mode hard
rule: `fallback/` not edited here).

### Concrete deliverables (task outcome, all outside `fallback/`)
1. Codify the bounded-precedent wording in `arbiter-gate-rules.md` (rule-2 area) so future
   arbiters apply a recorded rule, not bench discretion.
2. Mirror the precedent into `rehearsal-plan.md` arbiter guidance (operator open question from
   `sess-gate-arbiter-1` §Open Questions: mirror now vs. travel only in the fix plan).
3. Register a rule-2 text-amendment candidate (does the MODE line carry the non-counting
   sanction, or is it remediable formatting?) for the next freeze — registered, not applied.

## Focus Areas

This is a REAL working session on a REAL task, not a meta-audit. It exercises the v2
engine as-is. Minimum observable correctness criteria (orchestrator self-check, reported,
non-gating):
- Engine materialized from `v2.0.0` tag; `check_engine_sync.py` reports `engine-sync: OK`.
- `MODE: operational/v2.0.0` line present in brief and consensus-doc headers.
- Phase flow (Pre-Phase 0 → Phase 1 → ... → Phase 5) completes with a consensus-doc.
- Artifacts (reviews, consensus-doc) written under `sessions/<id>/` per v2 layout.

## Task Complexity Assessment

**Classification:** Moderate — per `session-complexity-threshold.md` (C1–C3)

Rationale: cross-file codification of arbiter guidance (arbiter-gate-rules.md +
rehearsal-plan.md) with 1–2 divergent perspectives to reconcile (precedent home;
deterministic checker vs. prose convention). Reversible prose additions to git-tracked
implementation files; does not alter protocol semantics (rule-2 text change is a deferred
candidate). Not a meta-task: it changes concrete guidance artifacts, not the procedure itself.

## Questionnaire per Role

**Architect:**
- Q1: Where does the bounded precedent canonically belong (arbiter-gate-rules.md vs.
  rehearsal-plan.md), and does the rule-2 amendment candidate preserve rule-2's intent?
- Q2: Does codifying the precedent create a second source of truth vs. the arbiter
  consensus-doc that recorded ADJUDICATION-1?

**Reliability & Security Specialist:**
- Q1: Does the codified precedent reopen the erosion risk HCD raised (routine future waiver
  of rule-2 predicates)? Are the bounded bounds (both pins + semantic declaration + engine
  root cause) tight enough to close it?
- Q2: Any crash-resume or consistency break encountered during the run?

**Human-Centric Designer:**
- Q1: Is the operator-facing flow (checkpoints, approval card) clear and executable?
- Q2: Can a future arbagent/arbiter mechanically apply the codified precedent without
  re-deriving the original adjudication?

**Operations Engineer:**
- Q1: Did engine materialization, pins, and paths behave as the v2 regulation specifies?
- Q2: Are the two target files (arbiter-gate-rules.md, rehearsal-plan.md) correctly
  maintained as git-tracked implementation files (not Documenter-scope) per AGENTS.md §1.6?

## Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines**

## Expected Discussion Rounds
- Medium/Moderate task: **1 round** + targeted resolution if needed

## Analyzer Settings
- **analyzer_enabled:** true (Moderate → advisory analyzer per §Default Decision Rule; operator may cut at scenario preview)
- **enable_clarification_pass:** false

## Subject List
- `SUBJ-001`: arbiter-gate-rules.md rule-2 MODE-form treatment — precedent codification home + text-amendment candidate
- `SUBJ-002`: rehearsal-plan.md arbiter guidance — mirror-now vs. fix-plan-only
- `SUBJ-003`: rule-2 text-amendment candidate registration for next freeze (registered, not applied)

## Additional Context / Constraints
- Conducted by v2.0.0 tag engine from root `/home/pn/projects/council`.
- **No edits to `fallback/`** (operational mode; only confirmed-defect fixes via separate
  named operator approve). A-2/A-3 (fallback/ skeleton) deferred out of scope.
- Target files are git-tracked **implementation** files (arbiter-gate-rules.md,
  rehearsal-plan.md), NOT Documenter-scope docs/ — direct edit by orchestrator, no
  Documentation Worker needed for them.
- Rule-2 text itself is NOT amended this session (next-freeze candidate only); this session
  codifies the *precedent* and *registers* the candidate.
- Rollback decision belongs to the operator only; this session reports, never reverts.
