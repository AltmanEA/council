# Session Task Brief — AGENTS.md wording for the Work-in-Progress tracker

### Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f

### Session Goal
Agree on the exact wording to be inserted into `AGENTS.md` for the new
**Work-in-Progress (WIP) tracker document** — a constantly-updated,
non-Documenter implementation file describing the current work state of the
project, plus the working rules (parallel tasks, plan items, completion marks).

### Context

Operator requirement (verbatim intent):
- Create a document describing the current work on the project.
- It changes after every session, therefore it is **not** under Documenter.
- `AGENTS.md` keeps only a **link** to it plus **short working rules**.
- Rules: one or more tasks that may be executed **in parallel**.
- Per task: a brief plan — **only items**, plus info about completed items.
- Current task: bringing docs up to date with the new concept published in
  `docs/en/project-concept/` (done: project-concept, protocol-core, scenario
  → fallback re-think where CA-2 forms the scenario, service-contract,
  project-reference (link to principle 5/6), glossary (Service Agent, CA-1,
  CA-2, Scenario Preview, Locked-Core Invariant) + RU mirrors).
- Next in order: glossary update → planned architecture → document-state
  check and planning of further edits.

### Proposed AGENTS.md insertion (draft under review)

New section `### 1.9 Work-in-Progress Tracker`:

> The current work state lives in `WIP.md` (repository root, implementation
> file, outside Documenter). Read it before starting any task.
>
> - `WIP.md` holds one or more **tasks**; tasks without blocking dependencies
>   are executed in parallel.
> - Each task has a **plan**: a numbered list of items and nothing else.
> - Item state is marked in place (`[x]` done / `[ ]` pending). No narrative
>   sections, no history — history is git + `CHANGELOGS/`.
> - After every Council session the orchestrating agent updates `WIP.md` in
>   the same commit as the session artifacts: mark completed items, add newly
>   discovered items.
> - `WIP.md` is edited directly by the operator's agent; it is never routed
>   through the Documentation Worker (it is not a documentation artifact).

Plus: add `WIP.md` to the implementation-files example list in §1.6.

### Subject List
- `SUBJ-001`: Location & filename of the tracker (`WIP.md` at root vs
  reusing `notes.md` vs `sessions/`-style layout).
- `SUBJ-002`: Scope boundary — what belongs in the tracker vs in `docs/`
  project documents (avoid the tracker becoming a shadow spec).
- `SUBJ-003`: Update discipline — who updates, when, commit coupling with
  session artifacts, interaction with the single-commit invariant (§2).
- `SUBJ-004`: Task/plan data model — parallel-task notation, item-state
  notation, whether completed tasks stay or move to a Done section.
- `SUBJ-005`: Approval path — confirming the tracker is outside OP-1
  approval and the §2 Write Rule; risk of agents misrouting it.

### Output Limits
- Max findings per role: 5–7; recommendations: 3–5; open questions: 2–3.

### Expected Discussion Rounds
- 1 round (medium task).
