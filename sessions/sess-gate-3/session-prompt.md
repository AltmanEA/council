# Prompt: Gate Window G, Session #3 (sess-gate-3)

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

If `.engine/draft-freeze-1/` is missing, regenerate: `bash tools/gen_engine.sh draft-freeze-1 --path draft/` and re-verify both checks above.

## Arbiter Pin (for future gate reference)

- **Arbiter:** `v0.6.1@3d29792`

## Session Purpose

This is a **gate window G** session (third of 3–5). The goal is to audit the **session-artifact lifecycle** of the v2 draft engine: the consolidation contract (Steps 0–5, checkpoints, 300-line cap), the two-zone Consensus Document structure with its Out-of-Scope promotion path, and the `extract_project_findings.py` / `backlog-schema` tooling contract — for fallback executability and gate-window compliance (arbiter-gate-rules rule 2).

This is **not** a rehearsal. No `purpose: rehearsal` marker. The consensus-doc carries a regular verdict section.

Prior gate context: gate #1 audited v2 extensions (CA-3 / Clarification Round / Out-of-Scope) vs protocol-core; gate #2 audited role selection (analyzer / complexity rubric / brief template). This session audits the artifact lifecycle; **re-reference** gate #1 findings #7/#8 (two-pin header snippet, dedup threshold) rather than re-discovering them.

## Task Brief (authoritative input)

Read and use this file as the authoritative task brief for all roles:
- **Path:** `sessions/sess-gate-3/task-brief.md`

All subagents must receive the completed task-brief as context.

## Mandatory Pre-Read (before starting phases)

1. `sessions/sess-gate-3/task-brief.md` — session goal, subjects, focus areas, constraints.
2. `.engine/draft-freeze-1/index.md` — fallback-mode execution rules.
3. `.engine/draft-freeze-1/session-consolidation-prompt.md` — the consolidation contract under audit.
4. `docs/spec/service-contract/index.md` §Consensus Document Structure — two-zone layout, Action Item schema.
5. `sessions/sess-gate-1/consensus-doc.md` and `sessions/sess-gate-2/consensus-doc.md` — live evidence (SUBJ-004).
6. `arbiter-gate-rules.md` — gate acceptance criteria (rules 1–8; rules 2–4 central here).
7. `AGENTS.md` §1.8 and §1.9 — workspace routing and WIP rules.

## Execution Steps

1. **Pre-Phase 0 — Role Analyzer**
   - Analyzer is **enabled** (`analyzer_enabled: true` per task-brief, Complex classification).
   - Generate `review-analyzer.json` + `review-analyzer.md` in `sessions/sess-gate-3/`.
   - Respect the `core_locked: true` invariant — never recommend excluding Architect, R&S, or HCD.
   - Present recommendations to the operator (in Russian); operator accepts or rejects each Extended role.

2. **Phase 1 — Operator Ingress: Task Clarifier (CA-3)**
   - Clarification pass enabled (`enable_clarification_pass: true` per task-brief).
   - Generate `ca3-clarify.jsonl` with up to 5 operator-facing questions (location per engine prose: session dir or `service-agents/`).
   - **Все вопросы оператору формулируются на русском языке.**
   - Wait for operator answers; produce brief v2 if amendments occur.

3. **Phase 2 — Phase 1: Review Launch**
   - Launch subagents with the task-brief and relevant subjects.
   - Each role produces a review document per the output structure defined in `.engine/draft-freeze-1/index.md §Output Structure`.

4. **Phase 3 — Phase 2: Discussion Round**
   - Facilitate up to 2 discussion rounds (Complex classification).
   - Targeted resolution if contradictions arise.

5. **Phase 4 — Phase 3-5: Consolidation**
   - Follow `.engine/draft-freeze-1/session-consolidation-prompt.md` Steps 0–5.
   - Record `--- CONSOLIDATION CHECKPOINT ---` lines per step; main body under 300 lines (appendices exempt).
   - Output: draft consensus document.

6. **Phase 5 — Consensus Check & Out-of-Scope**
   - Confirm consensus or mark conditionally resolved.
   - Log any project-wide findings into the promotion gate (≤3/session, severity-first cap).
   - Wait for operator verdict on promoted marks (operator replies in Russian; verbs APPROVE/DISMISS/DEFER).

## Constraints (hard rules)

- **Do NOT edit** `draft/`, `docs/`, `tools/`, `backlog/` during this session.
- `tools/extract_project_findings.py` and `tools/check_all.py` may be **run** (read-only) but not modified.
- If a defect in the protocol itself is found, record it as a finding in `consensus-doc.md` for a future fix session.
- Do not change the engine pin (`draft@9662fb7` / `draft-freeze-1`) mid-session. If `draft/` is edited, the session becomes `invalid` (arbiter-gate-rules rule 4).
- Do not change `task-brief.md` after Phase 1 starts.

## Expected Deliverable

Produce `sessions/sess-gate-3/consensus-doc.md` containing:

- **Session header:** `engine: draft@9662fb7`, `pin: draft-freeze-1`, `arbiter: v0.6.1@3d29792`, `mode: dev-dogfood` (NO `purpose: rehearsal` line)
- **Summary Position**
- **Role reviews** (Core + Extended if activated)
- **Consensus Verdict** (regular verdict, not ADVISORY)
- **Post-Council Clarifications** (if any)
- **Out-of-scope findings** (if any, ≤3)
- **Status:** `completed` (or `invalid` with reason if something broke)

## Completion Checklist

- [ ] `consensus-doc.md` exists in `sessions/sess-gate-3/`
- [ ] Header contains correct pins (`draft@9662fb7`, `draft-freeze-1`) and `arbiter: v0.6.1@3d29792`
- [ ] No `purpose: rehearsal` marker
- [ ] No edits to `draft/`, `docs/`, `tools/`, `backlog/` during session
- [ ] `review-analyzer.json` + `review-analyzer.md` present (analyzer was enabled)
- [ ] `ca3-clarify.jsonl` present (CA-3 ran)
