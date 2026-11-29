# Prompt: Rehearsal Session #1 (sess-rehearsal-1)

## Context

You are operating in the `council-dev` workspace:
- **Working directory:** `/home/pn/projects/council-dev`
- **Branch:** `v2-dev`
- **This is a Council framework development workspace.**

## Engine Pin (immutable for this session)

- **Engine:** `draft@9662fb7`
- **Tag:** `draft-rehearsal-2`
- **Materialized at:** `.engine/draft-rehearsal-2/`
- **Pre-flight:** `python3 tools/check_gate_preflight.py --engine-dir .engine/draft-rehearsal-2` → OK (exit 0)
- **Engine sync:** `python3 tools/check_engine_sync.py --engine-dir .engine/draft-rehearsal-2 --ref draft-rehearsal-2` → OK

## Arbiter Pin (for future gate reference)

- **Arbiter:** `v0.6.1@3d29792`

## Session Purpose

This is a **rehearsal** session (`purpose: rehearsal — not a switch-over gate`).
The goal is to validate dogfood procedure mechanics on the freshly repinned draft engine by executing a full Council protocol session that observes the protocol itself, capturing procedural gaps, template inconsistencies, or engine materialization defects.

## Task Brief (authoritative input)

Read and use this file as the authoritative task brief for all roles:
- **Path:** `sessions/sess-rehearsal-1/task-brief.md`

All subagents must receive the completed task-brief as context.

## Mandatory Pre-Read (before starting phases)

1. `sessions/sess-rehearsal-1/task-brief.md` — understand the session goal, subjects, focus areas, constraints.
2. `.engine/draft-rehearsal-2/index.md` — the engine procedure (fallback-mode execution rules).
3. `.engine/draft-rehearsal-2/session-consolidation-prompt.md` — consolidation instructions.
4. `AGENTS.md` §1.8 and §1.9 — workspace routing and WIP rules.
5. `WIP.md` (lines 1–15) — current state tracking.
6. `rehearsal-plan.md` §П.1–П.3 — rehearsal-window execution rules.

## Execution Steps

1. **Pre-Phase 0 — Role Analyzer**
   - Analyzer is **disabled** (`analyzer_enabled: false` per task-brief, meta-task exemption).
   - Confirm Core-only roster: Architect, Reliability & Security Specialist, Human-Centric Designer.
   - No Extended roles.

2. **Phase 1 — Operator Ingress: Task Clarifier (CA-3)**
   - If clarification pass enabled (`enable_clarification_pass: true` per task-brief):
     - Generate `ca3-clarify.jsonl` with 5 operator-facing questions.
     - Wait for operator answers.
   - Else: skip. (In this session — enabled, per task-brief.)

3. **Phase 2 — Phase 1: Review Launch**
   - Launch subagents with the task-brief and relevant subjects.
   - Each role produces a review document per the output structure defined in `.engine/draft-rehearsal-2/index.md §Output Structure`.

4. **Phase 3 — Phase 2: Discussion Round**
   - Facilitate 1 discussion round (Moderate classification).
   - Targeted resolution if contradictions arise.

5. **Phase 4 — Phase 3-5: Consolidation**
   - Follow `.engine/draft-rehearsal-2/session-consolidation-prompt.md` steps.
   - Steps 4a/4b/4c with checkpoint markers.
   - Output: draft consensus document.

6. **Phase 5 — Consensus Check & Out-of-Scope**
   - Confirm consensus or mark conditionally resolved.
   - Log any procedural findings that are out of scope for this session into the consensus-doc footer (≤3/session, severity-first cap).

## Constraints (hard rules)

- **Do NOT edit** `draft/`, `docs/`, `tools/`, `backlog/` during this session.
- If a defect in the protocol itself is found, record it as a finding in `consensus-doc.md` for a future fix session.
- Do not change the engine pin (`draft@9662fb7`) mid-session. If `draft/` is edited, the session becomes `invalid`.
- Do not change `task-brief.md` after Phase 1 starts.

## Expected Deliverable

Produce `sessions/sess-rehearsal-1/consensus-doc.md` containing:

- **Session header:** `purpose: rehearsal — not a switch-over gate`, `engine: draft@9662fb7`, `mode: dev-dogfood/rehearsal`
- **Summary Position**
- **Role reviews** (Architect, R&S, HCD)
- **Consensus Verdict** (must be `ADVISORY` — list of findings, not `PASS`)
- **Post-Council Clarifications** (if any)
- **Out-of-scope findings** (if any, ≤3)
- **Status:** `completed` (or `invalid` with reason if something broke)

## Completion Checklist

- [ ] `consensus-doc.md` exists in `sessions/sess-rehearsal-1/`
- [ ] Header contains correct pins and `purpose: rehearsal — not a switch-over gate`
- [ ] Verdict is `ADVISORY` (findings list), not `PASS`
- [ ] No edits to `draft/`, `docs/`, `tools/`, `backlog/` during session
