# Consensus Document — AGENTS.md wording for the WIP tracker
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f
- **session:** sess-agents-md-wip-tracker (2026-11-25)
- **outcome:** conditionally resolved (2 agree, 2 concerns; no blocks, no escalations)

## Decision

Introduce a Work-in-Progress tracker `WIP.md` at repository root as an
**implementation file** (outside Documenter scope per §1.6), and amend
`AGENTS.md` with:

1. New section **§1.9 Work-in-Progress Tracker** (wording below).
2. One exemption sentence in **§2 Write Rule**.
3. §1.6 implementation-files example list: `notes.md` removed (file does not
   exist on disk — verified), `WIP.md` added.
4. Cross-References bullet for `WIP.md` (placed in the list, after the
   `fallback/index.md` entry).

## Agreed §1.9 wording

> ### 1.9 Work-in-Progress Tracker
>
> The current work state lives in `WIP.md` (repository root, implementation
> file, outside Documenter). Read `WIP.md` before starting a tracked task so
> you don't duplicate work already underway.
>
> - `WIP.md` holds one or more **tasks**. Each task block carries a title, an
>   optional `depends-on: <task>` line, and a **plan** — a numbered checklist
>   with nothing else. Tasks whose dependencies are satisfied may be batched
>   into one session; "parallel" is planning notation, not concurrent
>   execution — sessions themselves run one at a time.
> - Plan item state is marked in place: `[ ]` pending, `[x]` done. Permitted
>   content: task titles, `depends-on` lines, plan items, and `BLOCKER:`
>   lines. A task with a `BLOCKER:` line is blocked: the reason is stated
>   inline on the line and re-evaluated at the next session.
> - Scope: `WIP.md` records *operational* work state (what remains, what is
>   done). It never restates requirements, designs, or specifications — those
>   live in `docs/` (or `draft/` per §1.8). Plan items are tracking entries
>   that reference paths, not directives.
> - After each Council session, the orchestrating agent updates `WIP.md`
>   (mark completed items, add discovered ones) as part of the same atomic
>   commit (§2) that records the session's changes; if the session produced
>   no commit, the update stands alone. Subagents do not write to `WIP.md`
>   directly.
> - Completed tasks move to a trailing `## Archived` section as one-line
>   entries (`YYYY-MM-DD: <task title>`); the operator prunes periodically
>   (target: quarterly or when the main body exceeds ~50 entries); agents
>   never prune automatically.
> - `WIP.md` is an implementation file: edited directly by the orchestrating
>   agent, never routed through the Documentation Worker (§2 Write Rule
>   exemption). Routine item updates need no approval; changes to the §1.9
>   rules themselves do (OP-1).

### §2 addition (after the first paragraph)

> Exemption: `WIP.md` (§1.9) is an implementation file, not subject to this
> rule; its updates are not documentation changes.

### §1.6 list change

`…, .opencode/, defaults/, archive/, tests/, tools/, WIP.md.`
(`notes.md` dropped — the file does not exist.)

### Cross-References addition

> - `WIP.md` — current work state and task plan (see §1.9)

## Subjects & outcomes

- SUBJ-001 (location/filename): agreed — root `WIP.md`; `notes.md` dropped
  from §1.6 list.
- SUBJ-002 (scope boundary): agreed — explicit Scope bullet, "tracking
  entries, not directives".
- SUBJ-003 (update discipline): agreed — same-atomic-commit rule, lone
  update when no commit, subagents barred from direct writes.
- SUBJ-004 (task/plan model): agreed — minimal fields (title, optional
  depends-on), checklist with `[ ]`/`[x]`, `BLOCKER:` protocol, simplified
  archive.
- SUBJ-005 (approval path): agreed — §2 exemption sentence + §1.9 closing
  bullet; rules changes require operator approval, item updates do not.

## Reservations

- Reliability: SUBJ-002/003 mitigated behaviorally only; consistency checker
  (`check_wip_consistency.py`) deferred to backlog under OP-2.
- Architect: single-file format may need tooling at larger scale; not a
  problem today (OP-2).
- HCD: prefers schema entirely out of normative rules; compromise keeps
  title+depends-on in rules, dropped id/status fields.

## Action items

1. Apply AGENTS.md edits (§1.9, §2 sentence, §1.6 list, Cross-References)
   after operator approve; version bump 3.1.0 → 3.2.0.
2. Create `WIP.md` seeded with the current documentation-update task.
3. Backlog (non-binding): WIP consistency checker when tooling justified.

## Critical findings downgraded

None (all criticals carried valid justifications or were raised as
medium/high directly).
