---
name: implementation
description: When a task requires writing or changing program code for a project element — new module, tool, or tests under tools/, documenter_service/ (Tier 0-1), or tests/. Runs a tiered orchestrated TDD cycle (T1 light: test author + code author; T2 full: test author → code author → test runner → analyst; T3 adds a phase-0 Option Planner and a pre-merge Code Reviewer on the primary model) with worktree isolation, deterministic verification, and escalation to the operator after three unsuccessful iterations. Writing subagents run on the local model within bounded scope (≤100 lines, ≤2 files per invocation). Do NOT use for documentation, config, typo fixes, or changes of 2 files / 50 lines or less.
metadata:
  version: "1.1.0"
---

# Implementation Worker

## Configuration

<!-- CONFIG — single source of truth for the light subagent model. All launch
     instructions in this skill reference {LIGHT_MODEL}; to retarget the writing
     subagents, change the value below and nowhere else. -->
- **Light model:** `neuraldeep/qwen4-35b-a3b` — referred to below as **`{LIGHT_MODEL}`**. Launched via `subagent(agent="general", model="{LIGHT_MODEL}")`. Quality-critical judgment roles run on the primary model (launched without a `model` override).

## Overview

You are an **Implementation Worker** — an orchestration skill that produces program code for project elements via a tiered TDD cycle of subagents, while the primary agent (you) retains all control decisions: tier selection, prompt refinement, verdict acceptance, review, merging, and escalation. You are NOT the Documentation Worker: any change touching `docs/`, `docs-manifest.yaml`, or `CHANGELOGS/` is out of scope and must be routed to `skill("documentation")`.

You never write target code yourself **in T2/T3 cycles** (in T1 you may run the test command and Level-0 checks yourself — see Model Policy and the T1 relaxation). Subagents write code; you orchestrate, verify deterministically, and merge. Subagents run through the `subagent` tool with `agent=general`; the model per role is fixed by the Model Policy below (one concurrent subagent — the pipeline is strictly sequential, never parallel).

Cost is tier-dependent: T1 ≈ 2–6 subagent invocations; a full T2 cycle of 4 phases × 3 iterations ≈ 12 invocations, roughly 20–30 minutes on the local model; T3 adds 2 primary-model invocations (Option Planner + Code Reviewer). Warn the operator before starting if the estimated scope exceeds 10 minutes.

---

## Model Policy (primary vs. light model)

**Light local model** `{LIGHT_MODEL}` (see §Configuration; default `neuraldeep/qwen4-35b-a3b`) (`agent="general"`) does the **writing work** — test authoring, code authoring, test running — but only within a **bounded scope**:

- **One subagent invocation = expected diff ≤ 100 lines AND ≤ 2 files.** This is a per-invocation bound on the writing subagent's outputs, checked by you at launch time and enforced at the phase boundary via `git diff --stat` in the worktree.
- If a phase would exceed the bound, you MUST either **decompose the phase into several bounded subagent invocations** (each with its own bounded slice of the target files, prompts versioned separately), **or run that phase on the primary model** (same role prompt, launched without the `model` override).

**Primary model** (your own model) runs all **quality-critical judgment**:

- target-task composition and planning — including accounting for the light-model bounds up front: a task whose phases cannot be decomposed into ≤100-line/≤2-file slices is planned on the primary model from the start;
- the T3 **Option Planner** (phase 0) and the T3 **Code Reviewer** (pre-merge) — both are judgment roles and run on the primary model;
- prompt refinement between iterations, verdict acceptance, diff review, merge decisions, escalation.

---

## Activation (tiered)

Activate only when the operator explicitly asks to implement a programmatic element of the project. Choose the tier **deterministically** from the three selection criteria — expected diff size, file count, and test coverage of the target module:

| Tier | Criteria (apply in order, first match wins) | Mode |
|---|---|---|
| **T0 direct** | ≤ 2 files **or** ≤ 50 lines of expected diff; typos; logging; config values; documentation | **NO skill** — do the work directly |
| **T1 light TDD** | ≤ 3 files **and** the target module already has tests under `tests/` **and** expected diff ≤ 150 lines | Test Author + Code Author on the light model (bounded); **you run the tests and Level-0 checks yourself** — no separate Test Runner / Analyst subagents (explicit relaxation, see below) |
| **T2 full cycle** | > 3 files **or** the target module has no existing tests (and the work is not genuinely complex) | Full 4-phase pipeline: Test Author → Code Author → Test Runner → Analyst |
| **T3 full cycle + planning + review** | genuinely complex work: new modules with no existing tests; multiple interacting new components | Phase 0 **Option Planner** (primary model) + the T2 pipeline + pre-merge **Code Reviewer** (primary model) |

Selection is recorded in `cycle-state.json` (`tier` field) at the pre-gate; if the actual diff during the run exceeds the T1 bound (150 lines / 3 files), **escalate the cycle to T2** mid-run (add Test Runner and Analyst phases) rather than continuing under the relaxed T1 gates.

### T1 explicit relaxations

T1 is a gate relaxation, stated here so it is never implicit:

- **No Test Runner subagent:** you execute the test command yourself and record verbatim output to `artifacts/test-output-<n>.txt` + `artifacts/test-results.json` (same contracts).
- **No Analyst subagent:** the Analyst's **Level 0 (deterministic script checks)** still runs — executed by you: `exit_code == 0`, pass-count growth, signature grep, diff-path check. `verdict.json` is written by you from Level 0 only; `progress` is computed deterministically as before.
- **No Level-1 LLM diagnosis:** on red, you feed the failing test output directly to the responsible author role's refined prompt (equivalent to a `stalled` rework). If the same role fails twice in a row without Level-1 insight, escalate to T2 (Analyst enters) or to the operator per the escalation policy.
- All other gates — worktree isolation, path gate, ADR-013 scan, anti-reversed-TDD baseline, escalation after `fail_count >= 3`, no auto-commit — apply **unchanged**.

### When NOT to call

- Any edit to `docs/`, `docs-manifest.yaml`, `CHANGELOGS/` → use the `documentation` skill (Write Rule, `AGENTS.md` §2).
- Fixes of `fallback/`, `AGENTS.md`, `.opencode/`, `defaults/`, `archive/`, `.agents/skills/documentation/` → forbidden (see §Governance Gates); require explicit operator handling.
- Tier 2+ Documenter functionality (write branch, registry activation, Operator Ingress, formerly Operator Surface) → dormant per ADR-013; escalate, do not implement.
- One-line or cosmetic changes (T0); the cycle's cost is unjustified.

### Pre-gate (mandatory before cycle start)

1. Compose a **target task** (primary-model judgment) and write it to the cycle workspace: goal, acceptance criteria, target files, allowed paths, test command. Planning MUST account for the Model Policy bounds: sketch how the work decomposes into ≤100-line/≤2-file subagent slices; if it cannot, plan the affected phases on the primary model from the start.
2. Select the **tier** per the activation matrix and record it in `cycle-state.json`.
3. Confirm the target areas are within the operator-approved default whitelist: **new files** under `tools/`, `documenter_service/` (Tier 0–1 only, ADR-011), and `tests/` (new `test_*.py`). Existing files are writable **only if the operator listed them explicitly in the task**.
4. Static ADR-011/013 check: if the task references Tier 2+ surface (`write_handler`, registry activation, `OperatorSurface`, changes to `documenter_policy.yml`), STOP — escalate to the operator, do not start the cycle.

---

## Cycle Workspace and Isolation

Each cycle gets an isolated **git worktree** — subagents write only inside it, never in the main working tree:

- Create: `tools.opencode.worktree_create({name: "impl-run-<run-id>"})` where `run-id = <YYYY-MM-DDTHH-mm>-<seq>`.
- All subagent phases run with the worktree as working directory.
- Cycle artifacts live in `sessions/<session-id>/impl-run-<run-id>/`:
  - `target-task.md` — the operator-approved task
  - `cycle-state.json` — checkpoint + progress record incl. `tier` (updated after every phase)
  - `artifacts/` — per-phase outputs (`options.json` (T3), `test-files.json`, `code-files.json`, `test-output-<n>.txt`, `test-results.json`, `verdict.json`, `review.json` (T3))
  - `prompts/` — every subagent prompt actually used, versioned (`prompt-<role>-v<n>.md`)
- Merge is performed by **you** (the primary agent), only after a verified pass **and, in T3, a Reviewer `approve`**: inspect `git diff` in the worktree, apply only whitelisted paths to the repository, then `tools.opencode.worktree_remove()`. Merge without diff review is prohibited. Subagents never commit and never touch the main tree.

Machine-readable contracts (schemas in `helpers/`): `cycle-state.json` per `helpers/cycle-state.schema.json`, `verdict.json` per `helpers/verdict.schema.json`; `options.json` and `review.json` shapes are defined in their role prompts (`roles/option-planner.md`, `roles/reviewer.md`). Subagents receive the relevant role prompt from `roles/` plus the current `cycle-state.json` and prior artifacts by path. Free-text is never a phase interface — every handoff is a JSON file.

---

## The Pipeline (sequential, one subagent at a time)

Tier composition: **T1** = Phase 1 → Phase 2 → orchestrator-run Level 0. **T2** = Phases 1–4. **T3** = Phase 0 → Phases 1–4 → Phase 5 (Reviewer). Phases below are the full set; skip per tier.

### Phase 0 — Option Planner (T3 only, primary model) (`roles/option-planner.md`)

Before any TDD cycle: formulates **2–3 candidate solution approaches** for the target task (architecture, files touched, risks, testability), recommends one.

- Output: `artifacts/options.json` (see role prompt for the schema).
- **You** (or the operator, when the options materially change scope) select one variant and record it in `options.json` (`selected` + `selection_rationale`); refinement questions back to the Planner are allowed once (prompt re-versioned). The cycle then proceeds **on the chosen variant**: the target task's acceptance criteria are read against it. Merging a cycle whose work diverges from the selected variant is prohibited.

### Phase 1 — Test Author (`roles/test-author.md`) — light model, bounded

Writes tests for the target task **before** any implementation.

- Writes NEW test files under `tests/` (never modifies existing `test_*.py` unless the task lists them).
- Framework detection is mandatory: this repository uses **unittest** (`python3 -m unittest tests.<module> -v`), not pytest. Detect via `import unittest` / `import pytest` in `tests/*.py`; default to unittest.
- **Anti-reversed-TDD baseline:** immediately after writing, the tests are run against the CURRENT (pre-implementation) code. Expected: new tests fail. If they pass without implementation, the tests assert nothing — the Analyst (T2/T3) will flag this, or in T1 you re-prompt the Test Author directly; the Test Author prompt is refined.
- Output: `artifacts/test-files.json` (list of created files + intended test command).
- Bound (Model Policy): ≤ 100 lines and ≤ 2 test files per invocation; a larger test suite is decomposed into bounded invocations.

### Phase 2 — Code Author (`roles/code-author.md`) — light model, bounded

Writes the implementation satisfying the tests.

- Writable paths = target-task whitelist only (see Pre-gate). All other paths are read-only.
- Must read `artifacts/test-files.json` and the new test files; must not modify them.
- Output: `artifacts/code-files.json` (created/modified files, key signatures exported).
- Bound (Model Policy): ≤ 100 lines and ≤ 2 files per invocation; decompose the implementation into bounded slices (one coherent component per invocation, each slice's own prompts version) or run the phase on the primary model. Check `git diff --stat` after each invocation; over-bound ⇒ treat the invocation as failed and re-decompose.

### Phase 3 — Test Runner (T2/T3) (`roles/test-runner.md`) — light model

Executes tests, collects raw evidence. Interprets nothing.

- Discovers modules: `ls tests/test_*.py`; runs `python3 -m unittest tests.<module> -v` per relevant module (no `discover`).
- Output: `artifacts/test-output-<n>.txt` (verbatim) + `artifacts/test-results.json` (`exit_code`, `passed`, `failed`, `errors`, `collection_error`).
- Cleans `__pycache__` / temp artifacts it produced.
- **T1 relaxation:** this phase is executed by **you** (the orchestrator), producing the identical `test-output-<n>.txt` and `test-results.json` contracts — see §T1 explicit relaxations.

### Phase 4 — Analyst (two-level) (T2/T3) (`roles/analyst.md`)

- **Level 0 (script, not LLM):** `exit_code == 0`; pass-count grew versus previous iteration; grep check that code-files.json signatures exist in the produced files; diff-path check (see Governance Gates). This level is deterministic and authoritative for `pass`. **In T1 you run these checks yourself** — the sole `pass` source remains Level 0, whoever executes it.
- **Level 1 (LLM, only if Level 0 failed):** diagnoses causes, formulates hypotheses and `next_steps`; NEVER issues `pass`. **T1 relaxation: Level 1 does not run** — on red, the failing output goes directly to the responsible author role; two consecutive red iterations without diagnosis ⇒ escalate to T2 or the operator.
- Output: `artifacts/verdict.json` — `pass`, `progress` (`improving|stalled|regressing`), `reasons`, `next_steps`, `critical_blocker`.
- `progress` is computed deterministically, not by LLM opinion: pass-count strictly increased → `improving`; worktree diff identical to previous iteration → `stalled`; otherwise no improvement for ≥ 2 consecutive iterations → `regressing`.

### Phase 5 — Code Reviewer (T3 only, primary model) (`roles/reviewer.md`)

Runs **after a green Level-0 verdict and before merge**. Reviews the full worktree diff for quality, style, and security; interprets test results but does not re-run them.

- Output: `artifacts/review.json` (see role prompt for the schema): `verdict: approve | rework`, `issues[]` (severity, file, description, suggested change).
- `approve` → proceed to merge (after your own diff review).
- `rework` → the cycle goes back for **another iteration** instead of merging: the Reviewer's `issues` feed prompt refinement for the responsible roles exactly like Analyst `next_steps` (count `fail_count` per the outer-loop policy). The same `review.json` may not be ignored twice; after two consecutive `rework` verdicts on the same issues, escalate to the operator.
- The Reviewer cannot issue `pass` (that belongs to Level 0) and cannot override a failed Level 0 — it only gates merge on top of it.

---

## Outer Loop (primary agent)

After each full cycle (per tier's phase set):

1. Read `verdict.json` + `test-results.json`. Update `cycle-state.json` (`iteration`, `fail_count`, `progress`, prompt version references).
2. **pass (Level 0)** → in **T3** first run Phase 5 (Code Reviewer): `rework` → treat as an iteration per §Phase 5, do not merge. On `approve` (or in T1/T2, directly on Level-0 pass) → diff-review and merge whitelisted files, then **re-run the target tests in the main working tree** — a green verdict inside the worktree is not sufficient: environment-dependent tests (CWD, existing repo data) may only fail post-merge. Green in both trees → archive artifacts, report to operator; failure in the main tree → roll back the merged files and treat as an iteration (refine prompts, count `fail_count`). Final acceptance of functionality always belongs to the operator.
3. **not pass** → refine prompts per policy:
   - `improving` → refine only the failing role's `constraints` section; do NOT increment `fail_count`.
   - `stalled` → rework that role's `context` (feed it the Analyst's hypotheses — or, in T1, the raw failing output — and the failing test names).
   - `regressing` → consider re-scoping: the task statement itself may be ambiguous; state your reasoning before relaunching. In T3, consider whether the selected variant (Phase 0) is the wrong one — re-running Phase 0 requires operator consent.
   - Increment `fail_count` for `stalled`/`regressing` iterations.
4. Save each refined prompt under `prompts/` with a new version — never silently reuse an unchanged prompt for a second iteration (a retry with identical prompt is invalid).

### Escalation to operator

Escalate when ANY holds:

- `fail_count >= 3` (three iterations without `improving`);
- `verdict.critical_blocker == true`;
- hard timeout 20 minutes total cycle time;
- governance stop (`BLOCKED_GOVERNANCE`);
- two consecutive Reviewer `rework` verdicts on the same issues (T3).

Escalation payload (`escalation-payload.md` in the cycle workspace, mandatory sections): stop reason `TIMEOUT | GOVERNANCE | MAX_ITERATIONS | CRITICAL_BLOCKER | REVIEW_REWORK_EXHAUSTED`; per-iteration verdicts; diff of target code; last 3 test outputs; all prompt versions used; Analyst hypotheses; Reviewer issues (T3); checksums of target files. Present it to the operator and STOP — do not start a fourth cycle on your own.

### Operator controls

- **Early acceptance:** if the operator says the current implementation is sufficient, write `operator-approve` in the cycle workspace, set `status: "operator-approved"`, merge after diff-review (in T3 this supersedes a pending Reviewer verdict — record the operator decision verbatim in `review.json` `override`).
- **Checkpoint recovery:** on restart, if `cycle-state.json` shows an unfinished `run_id`, resume at `phase` recorded there — do not restart from scratch.

---

## Governance Gates

Enforced BEFORE merge and at every phase boundary; violation → immediate stop with verdict `BLOCKED_GOVERNANCE` (this is a protective stop, not a failure — label it as such to the operator). All four gates apply to **every tier** (no tier relaxes them):

1. **Path gate** (`helpers/path-gate.sh <worktree> <whitelist-file>`): every changed path in `git diff` must match the whitelist and must NOT match the unconditional deny list: `docs/`, `fallback/`, `AGENTS.md`, `CHANGELOGS/`, `defaults/`, `.opencode/`, `documenter_policy.yml`, `archive/`, `sessions/`, `.agents/skills/documentation/`. Existing `tests/test_*.py` are read-only unless the task lists them. Non-zero exit → stop.
2. **ADR-013 Tier 2+ scan:** grep the diff for Tier 2+ markers (`write_handler`, registry activation calls, `OperatorSurface`, `active_tier`, `allowed_operations`, `briefing_ref`). Any hit → stop.
3. **MCP guard:** the skill never invokes `council.*` / `documenter.*` MCP tools and never registers the Documenter MCP server (`AGENTS.md` §1.7).
4. **No auto-commit, no policy edits.** Subagents never commit; `documenter_policy.yml` is untouchable.

---

## Subagent Prompt Contract

Each role prompt (templates in `roles/`) is composed of:

```
role identity + responsibility        (fixed, from roles/<role>.md)
inputs:  absolute paths to read       (from cycle-state.json + artifacts)
outputs: absolute paths to write      (fixed per role)
constraints                          (task-specific; refined between iterations)
forbidden: deny-list + "write only your outputs"
```

Launch per the Model Policy:

| Role | Model | Bound per invocation |
|---|---|---|
| Test Author | `subagent(agent="general", model="{LIGHT_MODEL}")`, workdir = cycle worktree | ≤ 100 lines, ≤ 2 files |
| Code Author | same light-model launch | ≤ 100 lines, ≤ 2 files |
| Test Runner | same light-model launch (T2/T3; T1: orchestrator) | read-only except its two artifacts |
| Analyst (Level 1) | same light-model launch (T2/T3; T1: not run) | writes only `verdict.json` |
| Option Planner (T3) | `subagent(agent="general")` — primary model, no model override | writes only `options.json` |
| Code Reviewer (T3) | `subagent(agent="general")` — primary model, no model override | writes only `review.json` |

Validate the role's output file parses against its schema (or its role-prompt shape for `options.json` / `review.json`) before advancing the phase; malformed output = phase retry once, then count as iteration failure. For bounded light-model roles, additionally check `git diff --stat` against the bound; over-bound = failed invocation, re-decompose.

---

## Compliance Checklist

- [ ] Pre-gate done: task written (planning accounted for the ≤100-line/≤2-file bounds), whitelist operator-confirmed, ADR check passed
- [ ] Tier selected deterministically from the activation matrix and recorded in `cycle-state.json` (`tier`)
- [ ] Every light-model writing invocation within bound (≤ 100 lines, ≤ 2 files) or decomposed / moved to the primary model; `git diff --stat` checked per invocation
- [ ] T3: Phase 0 Option Planner ran (primary model); variant selected and recorded in `options.json`; work matches the selected variant
- [ ] Worktree created; all subagents ran inside it; main tree untouched until merge
- [ ] Every phase output validated against schema (incl. `options.json`, `review.json` where applicable)
- [ ] Anti-reversed-TDD baseline recorded (tests ran before implementation)
- [ ] Level 0 (deterministic script checks — Analyst-executed in T2/T3, orchestrator-executed in T1) was the sole source of `pass`
- [ ] T1 relaxations observed as stated: identical test artifact contracts produced by the orchestrator; two-red-iterations rule escalated (no silent skipping of diagnosis)
- [ ] `progress` computed deterministically; prompt refinement matches the policy
- [ ] No unchanged prompt reused between iterations
- [ ] T3: Reviewer `approve` (or operator override, recorded) obtained before merge; `rework` verdicts routed as iterations
- [ ] Path gate + Tier 2+ scan passed before merge (every tier)
- [ ] Merge: whitelisted paths only, after diff review; worktree removed
- [ ] Artifacts archived to `archive/sessions/<session-id>/cycle-artifacts/`; summary given to operator
- [ ] No commits by subagents; no `documenter_policy.yml` or MCP registration

---

## References

- `sessions/sess-implement-skill/consensus-doc.md` — design consensus this skill implements (2026-11-15)
- `AGENTS.md` §1.5–§1.7 — project stage, ADR-011/013 boundaries, tooling separation
- `fallback/index.md` — Council protocol (this skill is separate; its escalation follows the fallback escalation semantics)
- `roles/` — the six role prompts (`test-author`, `code-author`, `test-runner`, `analyst`, `option-planner`, `reviewer`); `helpers/` — contracts and path gate
