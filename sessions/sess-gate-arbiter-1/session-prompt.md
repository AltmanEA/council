# Prompt: Gate Arbiter Session #1 (sess-gate-arbiter-1)

## Context

You are operating in the `council-dev` workspace:
- **Working directory:** `/home/pn/projects/council-dev`
- **Branch:** `v2-dev`
- **This is a Council framework development workspace.**

**Language rule:** All interactions with the operator (queries, clarifications, summaries) must be conducted in **Russian**. Role reviews and the verdict document may remain in English per protocol.

## Engine Configuration (two-pin contract)

This is the **gate arbiter session**. Per `arbiter-gate-rules.md` rule 1, the arbiter is conducted by the **v1 engine**, not the draft:

- **Arbiter's conducting engine:** `v0.6.1@3d29792`
  - **Materialized at:** `.engine/3d29792/`
  - **Engine sync:** `python3 tools/check_engine_sync.py --engine-dir .engine/3d29792` → engine-sync OK
  - **Note:** `engine-links` may report BROKEN 2 on this engine (`../docs/...` legacy form in frozen v1) — v1-exempt, not a defect of the window.
- **Window under arbitration:** gate window G — `engine: draft@9662fb7`, pin `draft-freeze-1`
  - **Window engine materialized at:** `.engine/draft-freeze-1/` (rule-8 pre-flight already passed when the window opened)

## Arbiter Pin

- **Arbiter:** `v0.6.1@3d29792`

## Session Purpose

Render the gate verdict for dogfood window G per `arbiter-gate-rules.md` rules 1–8. The three window sessions (`sess-gate-1`, `sess-gate-2`, `sess-gate-3`) are completed on the unified pin. Assess rule-2 artifact/pin/MODE compliance, rule-3 unified pin, rule-4 statuses, rule-5 pass conditions, and issue **`GATE VERDICT: PASS`** or **`GATE VERDICT: FAIL`** with a tally table and rationale.

**Authority is verdict-only.** Do not edit `draft/`, `docs/`, `sessions/`, `tools/`, or `backlog/`. The verdict is advisory to the operator (Instant operator approval — no gating).

## Task Brief (authoritative input)

Read and use this file as the authoritative task brief for all roles:
- **Path:** `sessions/sess-gate-arbiter-1/task-brief.md`

All subagents must receive the completed task-brief as context.

## Mandatory Pre-Read (before starting phases)

1. `sessions/sess-gate-arbiter-1/task-brief.md` — the adjudication mandate and window evidence table.
2. `arbiter-gate-rules.md` — **sole owner** of the acceptance rules (1–8); this session is conducted by its text.
3. `.engine/3d29792/index.md` — the v1 fallback procedure you are conducted by (role output structure, consolidation pattern).
4. `sessions/sess-gate-1/consensus-doc.md` + `task-brief.md` — SUBJ-002.
5. `sessions/sess-gate-2/consensus-doc.md` + `task-brief.md` — SUBJ-003.
6. `sessions/sess-gate-3/consensus-doc.md` + `task-brief.md` — SUBJ-004 (incl. its skeleton root-cause finding on the missing `MODE:` snippet).
7. `AGENTS.md` §1.8 and §1.9 — workspace routing and WIP rules.

## Execution Steps

1. **Pre-Phase 0 — Role Analyzer**
   - **Skip the analyzer** (`analyzer_enabled: false` — locked Core per rule 1, meta-task exemption).
   - Roster is fixed: **Architect + Reliability & Security Specialist + Human-Centric Designer** (Core only, no Extended, no operator roster override).

2. **Phase 1 — Operator Ingress**
   - No CA-3 clarification pass (`enable_clarification_pass: false`; adjudication context is pre-embedded in the brief).

3. **Phase 2 — Review Launch**
   - Launch the three Core subagents with the task-brief and the window evidence.
   - Each role produces a review per `.engine/3d29792/index.md §Output Structure`.
   - **Key adjudication point for all roles** (from gate #3, handed by operator per its Q5): gate #1 and #2 lack the canonical `MODE: dev-dogfood/...` line (rule 2); root cause is the engine consolidation skeleton's missing header snippet, discovered *by the window itself* in gate #3 (which self-applied the line). Roles must argue strict vs discretionary counting — not silently pick one.

4. **Phase 3 — Discussion Round**
   - Facilitate 1 round; targeted resolution if the tally decision splits the roles.

5. **Phase 4 — Consolidation**
   - Consolidate per the v1 engine's consolidation prompt (`.engine/3d29792/session-consolidation-prompt.md`).
   - The tally table is the core artifact:

     | Session | task-brief | consensus-doc | engine pin | arbiter pin | MODE line | Status | Counted |
     |---|---|---|---|---|---|---|---|

6. **Phase 5 — Verdict Formation**
   - Produce `## Verdict` section: `GATE VERDICT: PASS` or `GATE VERDICT: FAIL`, tally table, rationale, named adjudications (esp. MODE-line decision).
   - If FAIL: state which rule broke and what new freeze + window the operator must open.
   - If PASS: confirm the consensus-doc + operator approve become the basis for `switch-over-procedure.md` pre-conditions.

## Constraints (hard rules)

- **Verdict-only:** no edits to `draft/`, `docs/`, `sessions/`, `tools/`, `backlog/` during the session.
- **Locked Core:** never activate Extended roles or the analyzer in this session (rule 1 invariant).
- Do not change the window pin or the arbiter pin mid-session.
- Do not change `task-brief.md` after Phase 1 starts.

## Expected Deliverable

Produce `sessions/sess-gate-arbiter-1/consensus-doc.md` containing:

- **Session header:** `engine: v0.6.1@3d29792`, `arbiter: v0.6.1@3d29792`, `mode: dev-dogfood` + window identification (`window: gate-G @ draft@9662fb7 / draft-freeze-1`)
- **Summary Position**
- **Role reviews** (three Core roles)
- **Tally table** (rule 2–4 compliance per session)
- **Adjudications** (strict-vs-discretionary MODE-line counting decision + any others, named)
- **`## Verdict` section: `GATE VERDICT: PASS|FAIL`** + rationale (rule 7)
- **Status:** `completed`

## Completion Checklist

- [ ] `consensus-doc.md` exists in `sessions/sess-gate-arbiter-1/`
- [ ] Header carries both pins (`engine: v0.6.1@3d29792`, `arbiter: v0.6.1@3d29792`) and window identification
- [ ] Exactly three Core roles; no analyzer artifacts, no `ca3-clarify.jsonl`
- [ ] Tally table present; `GATE VERDICT:` line present in the Verdict section
- [ ] No edits to `draft/`, `docs/`, `sessions/`, `tools/`, `backlog/` during session
- [ ] Operator asked (in Russian) to review and approve the verdict
