# Session Task Brief — Out-of-Scope Findings Channel (Idea 3): HOW to Implement

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-26
session-id: sess-out-of-scope-findings-channel
analyzer_enabled: false  # meta-task: protocol/process design; Core roster only

## Session Goal

Design the channel by which roles preserve **project-wide problems discovered during a
council but outside the current task's scope**, for resolution in later sessions.
The channel itself is **DECIDED (operator mandate)** — it is part of the v2 architecture
and its existence is NOT up for debate. This session decides **HOW**: mechanism,
artifact schema, lifecycle, and anti-abuse controls.

## Operator Mandate (MANDATORY PREMISE — not up for debate)

1. Roles will find architectural/security defects of the existing system that are
   unrelated to the task under discussion. These must survive the session and reach
   a project-level backlog for later resolution.
2. The channel is part of the v2 architecture. Do NOT debate whether to build it;
   debate the best implementation among (and beyond) the proposed variants.

## Context

The protocol is stateless between sessions: "Sessions are short-lived and do not share
data across discussions" (glossary). Yet roles repeatedly surface findings about the
wider project during reviews. Today such findings vanish with the session artifacts.

Relevant precedent from recent v2 consensuses:
- sess-post-council-questionnaire-v2 established the Action Items section in the
  Consensus Document, plus the anti-bloat pattern: "default NOT material; roles
  actively promote" (C-4) and "flag, never block" for operator scope divergence (C-7).
- Principle 5 (Code over instruction): prefer minimal schema fields now, code later.
- Maximum simplicity (operator principle): no new services/enums without necessity.

## Candidate Variants (operator-proposed starting points)

**Variant A — Out-of-Scope Finding Registry**
- Add `project_wide: boolean` (default false) to the Finding schema.
- At Phase 5 the Moderator collects all `project_wide: true` findings into a separate
  `project-backlog.md`.
- A service agent CA-5 (Backlog Synchronizer) deduplicates and prioritizes.
- Plus: clean task/project scope separation.
- Minus: needs bias audit — roles may over-multiply "project" findings.

**Variant B — Cross-Session Escalation**
- New escalation reason: `out-of-scope-finding`. Does not block the current session but
  spawns a sibling session under `backlog/sessions/<id>/`.
- Plus: formalizes lifecycle of each problem.
- Minus: too heavyweight for current MVP; requires a Cross-Session Orchestrator.

**Variant C (operator-marked ⭐ recommended candidate) — Action Items with `scope: task | project`**
- Extend the Action Item in the Consensus Document with field `scope` (default `task`).
- Action Items with `scope: project` accumulate in a project `backlog/` and get a
  `backlog_id`.
- Can be raised later as a new task brief.
- Plus: minimal change — just a new field in artifact schema; consistent with
  Principle 5; does not disturb phase structure.
- Minus: needs backlog logic outside the session (but it can be a simple markdown file).

## Design Questions (the actual focus of THIS session)

- [SUBJ-001]: **Carrier object.** Which artifact carries an out-of-scope finding out of
  the session: the Finding schema (`project_wide` flag), the Action Item (`scope` field),
  or a dedicated finding type? Where does the dual-classification risk live (a finding
  vs an action item are different objects — what exactly crosses the session boundary)?
- [SUBJ-002]: **Capture point and promotion rules.** At which phase does a role mark a
  finding as project-wide, and who/what promotes it to the backlog — role unilaterally,
  moderator at consolidation, or a promotion step like Clarification Round materiality?
  What are the qualification criteria and caps (anti-bloat)?
- [SUBJ-003]: **Backlog artifact and dedup.** Where does the backlog live (`backlog/` at
  repo root? `docs/`? sessions dir — note manifest/statelessness boundaries)? What is
  its format, `backlog_id` scheme, and dedup mechanism — deterministic tool, moderator,
  or a service agent (CA-5)? Where does dedup run: inside the session, post-session, or
  on read?
- [SUBJ-004]: **Lifecycle.** From capture → backlog entry → raising as a future task
  brief → closure. What states does a backlog entry have and who transitions them, given
  the protocol is stateless and the backlog is outside Documenter scope?
- [SUBJ-005]: **Anti-abuse and audit.** What prevents finding inflation (everything
  marked project-wide) and what makes the channel auditable? Borrow from C-4/C-7
  patterns (default-negative, flag-not-block, caps, hash provenance)?
- [SUBJ-006]: **Consolidated recommendation** — final named design: schema delta, phase
  hooks, backlog layout, ID scheme, dedup mechanism, caps, and what variant A/B elements
  to keep, defer, or reject.

## Questionnaire per Role

**Architect:**
- Carrier semantics: is an out-of-scope finding a Finding, an Action Item, or its own
  object? Boundary between session artifacts (sessions/<id>/) and project-level state
  (backlog/): who owns each, and how is provenance (session-id, hash) preserved?
- Does Variant B's "sibling session" merit keeping any piece (e.g. backlog_id → future
  task-brief linkage) without the orchestrator?

**Reliability & Security Specialist:**
- Inflation/abuse: what stops roles from laundering task failures into "project-wide"
  findings? Audit truth: can a backlog entry always be traced to its originating session
  and role? What caps/qualifications enforce honesty without blocking?
- What integrity risks does an out-of-session markdown backlog create (untracked,
  editable, no schema), and what deterministic checks bound them?

**Human-Centric Designer:**
- Operator experience at Phase 5: how much do project-wide findings add to the
  consensus view (noise vs signal)? What does the operator see and decide — approve
  backlog entries, dismiss, defer?
- Reader experience of the backlog itself: is a flat markdown list with backlog_id
  enough to act on months later, or does the entry format need decision-driver fields?

**Operations Engineer:**
- Real cost: additional tokens/launches per finding, moderator/fallback burden at
  consolidation, dedup cost at scale (100+ entries).
- Fallback mode (markdown, no moderator): how does a fallback session append to the
  backlog without a runtime? Which parts are a tool (check_all.py hook) vs instruction?

## Output Limits
Same as standard: 5–7 findings, 3–5 recommendations, 2–3 open questions, ~150 lines.
