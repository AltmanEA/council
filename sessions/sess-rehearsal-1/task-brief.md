# Session Task Brief — Rehearsal #1

---

## Provenance (mandatory, copied to consensus-doc header)

- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@9662fb7d
- **arbiter:** v0.6.1@3d29792
- **backlog_id:** omit

### Session Goal

Validate the dogfood procedure mechanics on the freshly repinned draft engine (`draft-rehearsal-2`) by executing a full Council session that observes the protocol itself, capturing procedural gaps, template inconsistencies, or engine materialization defects without modifying `draft/` or `docs/`.

### Focus Areas

1. **Brief format correctness** — Does the `task-brief.md` template provide all fields an orchestrator needs? Are Provenance fields consistent across templates?
2. **Phase flow on new pin** — Does the engine materialize correctly (`gen_engine.sh --path draft/`)? Does `check_gate_preflight.py` pass cleanly? Is `check_engine_sync.py` green?
3. **Role roster execution** — Are Core roles always activated? Does the Pre-Phase 0 analyzer respect the `meta-task` exemption correctly? Is the Extended role activation boundary clear for procedural audits?
4. **Template gaps** — Are `session-consolidation-prompt.md` steps executable without ambiguity on a fresh engine? Does the Stance heuristic from `index.md` reach the consolidation step?
5. **Rehearsal vs gate boundary** — Is the `purpose: rehearsal — not a switch-over gate` marker sufficient to prevent an accidental gate verdict? Does the arbiter brief distinguish ADVISORY from PASS?

### Questionnaire per Role

**Architect:**
- Q1: Does the engine extraction (`gen_engine.sh`) preserve all sibling-form cross-references required by `documentation-rules` §7.9?
- Q2: Is the `draft/` → `.engine/` mapping stable enough for reproducible sessions across worktrees?

**Reliability & Security Specialist:**
- Q1: If the orchestrator misconfigures `engine:` or `arbiter:` pins, what failure mode emerges — silent drift, explicit error, or session invalidation?
- Q2: Are the CA-3 skip-guard and pre-flight link checks sufficient to prevent a broken engine from entering a gate window?

**Human-Centric Designer:**
- Q1: Is the task-brief template cognitively loadable within ~5 minutes by an operator who did not author it?
- Q2: Does the consolidation output format (`session-consolidation-prompt.md`) give the orchestrator enough scaffolding to produce a clean consensus-doc on the first attempt?

### Output Limits

- Maximum findings per role: **5**
- Maximum recommendations per role: **3**
- Maximum open questions per role: **2**
- Total output: **~120 lines** — brevity encouraged.

### Expected Discussion Rounds

- **1 round** (Moderate classification): full review by all roles, then targeted resolution if contradictions arise.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false`
  - Rationale: This is a meta-task (procedural rehearsal, per `session-task-brief-template.md` §Meta-task Exemption). No concrete protocol-level changes are under discussion; we exercise the existing protocol.

- **enable_clarification_pass:** `true`
  - Rationale: exercise the full Pre-Council Grill (CA-3) chain as part of rehearsal; no economy skip.

- **ca3_skipped:** `false`
  - The clarification pass is intended and will run.

### Task Complexity Assessment

**Classification:** Moderate

Rationale: multi-file procedural audit across `draft/`, tooling checks, and rehearsal-plan compliance; no code changes, irreversible decisions, or branching complexity.

### Analyzer Artifacts

Not applicable (`analyzer_enabled: false`).

### Meta-task Exemption

Confirmed. Core-only roster.

### Extended Role List

None.

---

## Subject List

- **SUBJ-001** `draft/index.md` — Fallback mode procedure, Pre-Phase 0 analyzer contract, consolidation steps, Stance heuristic.
- **SUBJ-002** `draft/session-task-brief-template.md` — Brief format, Provenance block, CA-3 skip fields, meta-task exemption clause.
- **SUBJ-003** `draft/session-consolidation-prompt.md` — Consolidation sub-steps 4a/4b/4c, checkpoint markers, 300-line cap scope.
- **SUBJ-004** `rehearsal-plan.md` — Repin rules, smoke-start checklist, rehearsal→gate boundary.
- **SUBJ-005** `arbiter-gate-rules.md` — Pre-flight mandate (rule 8), two-pin requirement, ADVISORY vs PASS verdict distinction.

## Additional Context / Constraints

- **No edits to `draft/` or `docs/` during this session.** If a defect in the protocol itself is found, record it in the consensus-doc as a finding for a future fix session (per `out-of-scope` promotion gate).
- **No docs/tools/backlog-manual edits** — collection mode only; fixes deferred to the post-series fix plan.
- **Purpose marker:** This session is `rehearsal — not a switch-over gate`. The expected verdict in the consensus-doc is `ADVISORY` (findings list), not `PASS`.
- **Pin immutability:** The engine pin `draft@9662fb7` must not change between Phase 1 and consensus-doc. If a `draft/` edit is required mid-session, the session is `invalid` (arbiter-gate-rules rule 4 analogue).
