# Prompt: Switch-Over Step 2-3 — Tree Cleanup + v1→v2 Switch-Over (steps 1–7)

## Context

You are operating in the `council-dev` workspace:
- **Working directory:** `/home/pn/projects/council-dev`
- **Branch:** `v2-dev`
- **Operational sibling workspace:** `/home/pn/projects/council/` (branch `master` = v1)

**Language rule:** All interactions with the operator (checkpoints, questions, approvals, reports) must be conducted in **Russian**. Technical artifacts (commit messages, tables) may remain in English per project convention.

**Path note:** `switch-over-procedure.md` and several briefs quote `/home/ea/council*` paths from the original consensus. The real paths on this machine are `/home/pn/projects/council-dev` and `/home/pn/projects/council/`. Use the real paths; report the discrepancy to the operator but do not edit the procedure file mid-run.

## Task

Complete the switch-over from v1 to v2 in two phases:

- **Phase A (step 2): tree cleanup** — make both workspaces satisfy pre-condition 0.5 (clean `git status`), with operator decisions on untracked files.
- **Phase B (step 3): the 7-step switch-over** per `switch-over-procedure.md` (sole-owner text — follow it literally, it governs).

State at entry (all previously verified):
- Gate window G: `GATE VERDICT: PASS` (arbiter sess-gate-arbiter-1, operator-approved) — pre-condition 0.2 satisfied.
- Feature freeze: `draft-freeze-1` = `9662fb7` — pre-condition 0.1 satisfied (verify no `draft/` commits since).
- Dist migration D1+D2+D4 executed (`dab9495`), dry-run green on staging root, newly-red=0.
- Known dirty items: `.opencode/agents/selector.md`, `.opencode/opencode.jsonc` (modified); `.opencode/plugins/force-subagent-model/`, `artifacts/` (untracked).

## Mandatory Pre-Read

1. `switch-over-procedure.md` — the normative 7-step procedure, executant legend [O]/[A]/[AO], Appendix A, open decisions Р1/Р2.
2. `arbiter-gate-rules.md` — gate history basis (rules referenced by pre-conditions).
3. `AGENTS.md` §1.8 — workspace routing, forward-port trailer requirements, session-mode rules.
4. `WIP.md` — current tracking state (switch-over items, post-window fix plan).
5. `rehearsal-plan.md` — pin table and history (context for step 3).

## Phase A — Tree Cleanup (pre-condition 0.5)

1. Inspect the dirty items and ask the operator (Russian) for a decision on each:
   - `.opencode/agents/selector.md` + `.opencode/opencode.jsonc` + `.opencode/plugins/force-subagent-model/` — likely the subagent-model plugin from dogfood runs (operator correction: subagents must launch with configured model). Commit as one chore commit, or discard, per operator.
   - `artifacts/` (contains `test-files.json`) — likely a stray test artifact; propose deletion unless operator objects.
2. Verify `git status --short` clean in BOTH workspaces (untracked `sessions/`/`archive/` are permissible per pre-condition 0.5).
3. Also verify pre-conditions 0.1 (no `draft/` commits after freeze: `git log draft-freeze-1..HEAD --oneline -- draft/` must be empty — report, do not silently continue if violated) and 0.3 (no in-flight sessions: scan `sessions/*/task-brief.md` without `consensus-doc.md`; mark `status: incomplete` per procedure, do not block).

## Phase B — Switch-Over Steps 1–7

Follow `switch-over-procedure.md` step by step. **[O] = operator-only act: stop and ask, do not perform it yourself. [AO] = you execute, operator confirms result.**

**Step 1 [AO] — Pre-flight archive (BEFORE any git operation):**
```bash
cp -a /home/pn/projects/council-dev/sessions/ /home/pn/projects/council/archive/sessions/council-dev-$(date +%F)/
```
Success = archive exists, directory count matches. Incomplete sessions: add `status: incomplete` + archival-note to their task-brief (do not block).

**Step 2 [A] — Forward-port audit (run from `/home/pn/projects/council`):**
```bash
python3 tools/check_forward_port.py --base v1-stable --source HEAD --path fallback/ --branch v2-dev --against draft/
```
Empty output = pass. On findings: STOP, report violations (`MISSING-TRAILER`/`MISSING-CONTENT`/`BAD-PREMISE-SHIFT`), paired commits must land in `v2-dev` first. (Note: if `v1-stable` is unresolvable in this repo, use `master` as `--base` and report the substitution; previously verified clean with `--base master --branch remotes/origin/v2-dev`.)

**Step 3 [A] — Engine-pin reconciliation:** for every window/post-freeze session (sess-rehearsal-1, sess-gate-1/2/3, sess-gate-arbiter-1 + any others in `sessions/`), compare its declared `engine:` pin against the freeze commit (`git rev-parse draft-freeze-1^{commit}` = `9662fb7...`) and arbiter pin against `3d29792`. Acceptable mismatch: documented + operator-marked. Per open decision **Р2**, ask the operator whether N is the full window+post-freeze set or a fixed 5.

**Step 4 [O] — Merge:** the OPERATOR performs (you prepare + verify):
```bash
cd /home/pn/projects/council && git merge --no-ff v2-dev -m "merge: v2-dev -> master (switch-over v2.0.0)"
```
- Conflicts expected at `fallback/` (master) ↔ `draft/` (v2-dev); resolution = **v2 side**.
- **4a [O]:** post-merge rename commit `draft/ → fallback/` (open decision **Р1** — requires explicit operator approve of the rename approach).
- **4b [A]:** `python3 tools/check_all.py` on master → expect exit 0 (the 4 known dev-worktree high findings about missing `fallback/` do not reproduce on master).

**Step 5 [O] — Release:** operator tags + builds (you verify artifacts):
```bash
git tag -a v2.0.0 -m "v2.0.0: first operational v2 (switch-over)"
bash dist/build.sh          # exact-match guard: tag required
bash dist/test-dry-run.sh   # must be GREEN
ls dist/out/council-dist-v2.0.0.tar.gz dist/out/SHA256SUMS
```
Note: dry-run needs `fallback/` present — on master after 4a this is satisfied. Hosts update via `dist/RUNBOOK.md` only after green dry-run (operator act).

**Step 6 [O] — v1-maintenance branch:** `git branch v1-maintenance v1-stable` (emergency pointer only). If `v1-stable` is unresolvable here (same issue as step 2), ask the operator for the correct anchor.

**Step 7 [AO] — Cutover:**
1. `fallback/index.md` (master): banner → «ОПЕРАЦИОННАЯ ВЕРСИЯ v2.0.0 — правки только по подтверждённым дефектам», `MODE: operational/v2.0.0`, `Version: 2.0.0`.
2. Root `AGENTS.md` §1.8 rewritten from dev-router to operational (master = sole operational source; this dev workspace freezes for a future v3 cycle).
3. Record rollback anchor (`git rev-parse HEAD` after step 5) into the procedure's consensus file BEFORE the control session.
4. **Control session:** one real operational session on v2 from root, pins `engine: v2.0.0@<sha>` — prepare its task-brief; execution is the operator's act.
5. Control-session failure ⇒ operator decision only (fix-and-retry vs Appendix A rollback). No automatic revert.

## Hard rules

- **Never touch `../council/fallback/` from this workspace until step 4** (AGENTS.md §1.8); pre-4a the operational regulation lives only in the sibling workspace.
- **[O] acts are never performed by you** — present the exact commands, wait for the operator's in-chat execution or explicit one-time delegation.
- Do not move/delete freeze/rehearsal tags; do not re-tag `draft-freeze-1`.
- If any step's expected verification fails (forward-port findings, check_all high>0 on master, dry-run red), STOP and report — do not work around it.
- Update `WIP.md` after each completed step (direct edit; implementation file).

## Expected Deliverable

Report to the operator (Russian) with:
- Phase A outcome (cleanup decisions + clean-status evidence both workspaces);
- per-step evidence: archive dir count, forward-port output (empty), pin reconciliation table, merge/rename commits, `v2.0.0` tag + dist artifacts listing + dry-run green, `v1-maintenance` branch, cutover edits;
- control-session task-brief ready;
- rollback anchor sha recorded.

## Completion Checklist

- [ ] Pre-conditions 0.1–0.5 verified (with substitutions reported)
- [ ] Sessions archived before any git operation
- [ ] Forward-port audit empty (or violations stopped-and-reported)
- [ ] Merge + 4a rename + 4b check_all exit 0 executed by/with operator
- [ ] v2.0.0 tagged, dist artifacts built, dry-run green
- [ ] v1-maintenance branch created
- [ ] Banners + AGENTS.md §1.8 updated, rollback anchor recorded
- [ ] Control-session task-brief prepared; operator briefed on remaining [O] acts
- [ ] WIP.md updated throughout
