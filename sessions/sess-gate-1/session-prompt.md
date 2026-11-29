# Prompt: Gate Window G, Session #1 (sess-gate-1)

## Context

You are operating in the `council-dev` workspace:
- **Working directory:** `/home/pn/projects/council-dev`
- **Branch:** `v2-dev`
- **This is a Council framework development workspace.**

**Language rule:** All interactions with the operator (queries, clarifications, summaries) must be conducted in **Russian**. Role reviews and technical outputs may remain in English per protocol.

## Engine Pin (immutable for this session)

- **Engine:** `draft@9662fb7`
- **Tag:** `draft-freeze-1`
- **Materialized at:** `.engine/draft-freeze-1/`
- **Pre-flight:** `python3 tools/check_gate_preflight.py --engine-dir .engine/draft-freeze-1` → OK (exit 0)
- **Engine sync:** `python3 tools/check_engine_sync.py --engine-dir .engine/draft-freeze-1 --ref draft-freeze-1` → OK

## Arbiter Pin (for future gate reference)

- **Arbiter:** `v0.6.1@3d29792`

## Session Purpose

This is a **gate window G** session. The goal is to audit the internal consistency, cross-references, and semantic alignment of v2 protocol extensions (Pre-Council Grill CA-3, Clarification Round, Out-of-Scope Findings channel) against the protocol-core base and the session-consolidation procedure, using the frozen v2 engine (`draft-freeze-1`).

This is **not** a rehearsal. No `purpose: rehearsal` marker. The consensus-doc should carry a regular verdict section.

## Task Brief (authoritative input)

Read and use this file as the authoritative task brief for all roles:
- **Path:** `sessions/sess-gate-1/task-brief.md`

All subagents must receive the completed task-brief as context.

## Mandatory Pre-Read (before starting phases)

1. `sessions/sess-gate-1/task-brief.md` — understand the session goal, subjects, focus areas, constraints.
2. `.engine/draft-freeze-1/index.md` — the engine procedure (fallback-mode execution rules).
3. `.engine/draft-freeze-1/session-consolidation-prompt.md` — consolidation instructions.
4. `AGENTS.md` §1.8 and §1.9 — workspace routing and WIP rules.
5. `WIP.md` (lines 1–15) — current state tracking.
6. `arbiter-gate-rules.md` — gate acceptance criteria (rules 1–8).

## Execution Steps

1. **Pre-Phase 0 — Role Analyzer**
   - Analyzer is **enabled** (`analyzer_enabled: true` per task-brief, Complex classification).
   - Generate `review-analyzer.json` + `review-analyzer.md`.
   - Accept or reject Extended role recommendations.
   - Confirm final roster.

2. **Phase 1 — Operator Ingress: Task Clarifier (CA-3)**
   - Clarification pass enabled (`enable_clarification_pass: true` per task-brief).
   - Generate `ca3-clarify.jsonl` with 5 operator-facing questions.
   - **Все вопросы оператору формулируются на русском языке.**
   - Wait for operator answers.

3. **Phase 2 — Phase 1: Review Launch**
   - Launch subagents with the task-brief and relevant subjects.
   - Each role produces a review document per the output structure defined in `.engine/draft-freeze-1/index.md §Output Structure`.

4. **Phase 3 — Phase 2: Discussion Round**
   - Facilitate up to 2 discussion rounds (Complex classification).
   - Targeted resolution if contradictions arise.

5. **Phase 4 — Phase 3-5: Consolidation**
   - Follow `.engine/draft-freeze-1/session-consolidation-prompt.md` steps.
   - Steps 4a/4b/4c with checkpoint markers.
   - Output: draft consensus document.

6. **Phase 5 — Consensus Check & Out-of-Scope**
   - Confirm consensus or mark conditionally resolved.
   - Log any project-wide findings into the consensus-doc promotion gate (≤3/session, severity-first cap).
   - Wait for operator dismiss/approve of promoted marks.

## Constraints (hard rules)

- **Do NOT edit** `draft/`, `docs/`, `tools/`, `backlog/` during this session.
- If a defect in the protocol itself is found, record it as a finding in `consensus-doc.md` for a future fix session.
- Do not change the engine pin (`draft@9662fb7` / `draft-freeze-1`) mid-session. If `draft/` is edited, the session becomes `invalid` (arbiter-gate-rules rule 4 analogue).
- Do not change `task-brief.md` after Phase 1 starts.

## Expected Deliverable

Produce `sessions/sess-gate-1/consensus-doc.md` containing:

- **Session header:** `engine: draft@9662fb7`, `pin: draft-freeze-1`, `mode: dev-dogfood` (NO `purpose: rehearsal` line)
- **Summary Position**
- **Role reviews** (Core + Extended if activated)
- **Consensus Verdict** (regular verdict, not ADVISORY)
- **Post-Council Clarifications** (if any)
- **Out-of-scope findings** (if any, ≤3)
- **Status:** `completed` (or `invalid` with reason if something broke)

## Completion Checklist

- [ ] `consensus-doc.md` exists in `sessions/sess-gate-1/`
- [ ] Header contains correct pins (`draft@9662fb7`, `draft-freeze-1`)
- [ ] No `purpose: rehearsal` marker
- [ ] No edits to `draft/`, `docs/`, `tools/`, `backlog/` during session
- [ ] If analyzer was enabled: `review-analyzer.json` + `review-analyzer.md` present
- [ ] If CA-3 ran: `ca3-clarify.jsonl` present
