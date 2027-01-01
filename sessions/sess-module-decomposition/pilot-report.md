# Pilot report — D8 decomposition layer on Host B (docassist)

- **Session:** sess-module-decomposition (plan item 9; consensus `sessions/sess-module-decomposition/consensus-doc.md` v2, D8).
- **Date:** 2026-12-27. **Host B:** local clone `C:\workspace\docassist` (master @ c3d8be2; no push; operator instruction «сделал клон докассиста в соседней папке, проводи пилот там»).
- **Task (real, T2, new module without existing tests):** `backlinks` — read-only reverse-reference report `docassist/backlinks/` + CLI `docassist backlinks --id` (ТЗ: `sessions/sess-docassist-decomposition-pilot/consensus-doc.md`, v1, operator task choice in-chat 2026-12-27).
- **Operator dispositions (in-chat, verbatim):**
  - startup: задача backlinks; light-модель `neuraldeep/qwen4-35b-a3b` (probe OK before write); host rules — засеять шаблон docassist; подготовка клона — по плану (skills в `.council/skills/`, артефакты в `decomposition/` + `sessions/`, локальные коммиты без push);
  - launch order: «запустить слой decomposition: sessions/sess-docassist-decomposition-pilot/consensus-doc.md»;
  - map approve: «одобрить карту модулей v1: манифест decomposition/modules.yaml@99d8c53fb95e4237badfed4dcf211f77c3d078934769b3fcd409ec523f5934d0, контракты decomposition/contracts.md@7f20b68f0a1dde905c642052f48df4a8051924ec5f4aad47b87d4c175e1f8033».

## Result (short)

- Layer produced 3 artifacts (`decomposition/{modules.yaml,contracts.md,task-graph.md}`), 1 module (`backlinks`), 1 graph task (T1, AC1–AC4), `boundary_check.py check` exit 0; map approved by 1 named approve; committed in host clone `43bd568`.
- Implementation cycle T2 (`impl-run-2026-12-27T21-47-00-1`): tests 39/39 green (22 library + 17 CLI); full host suite 755 tests — same 5 baseline failing items as before the change (4 failures + 1 error + 1 skipped: Windows-path/layout of the fresh clone), 0 new failures; boundary check exit 0; contract pin verified twice (pre-gate and pre-merge), 0 drift.
- Host clone local commits (no push): `2c4a814` (host config + docassist host coding rules seed), `43bd568` (approved module map), `954c05b` (backlinks module + CLI + packaging + prose + tests).
- Cycle terminal state: `completed` (Level 0 pass, verdict: `.../impl-run-2026-12-27T21-47-00-1/artifacts/verdict.json`), artifacts in host `sessions/sess-docassist-decomposition-pilot/` (gitignored).

## Measures M1–M5

| Measure | Result |
|---|---|
| **M1** — 100% graph tasks have `module` + `contract@sha256` | **Met: 1/1** (T1: `module: backlinks`, `contract: decomposition/contracts.md@7f20b68f…`); target-task carried both fields. |
| **M2** — 0 path-gate entries outside ownership | **Met: 0 violations**; path-gate PASS (8 paths: 2 new package files, 2 new test files, 4 explicitly listed host files). Nuance: `boundary_check.py ownership` flags the 4 host-owned files (cli.py, pyproject.toml, README.md, INSTALL.md) because it checks module ownership only; the Pre-gate composed whitelist (module ownership + brief area) allows them by design (observation F6). |
| **M3** — contract checks green before merge, 0 silent contract changes | **Met**: pin `7f20b68f…` verified at Pre-gate and pre-merge, ok; contracts.md unchanged after approve (no silent re-pin); `boundary_check.py check` ok at pre-gate and post-merge. |
| **M4** — every acceptance criterion traced to task and test | **Met: 4/4** (AC1, AC3 → `tests/test_backlinks.py`; AC2, AC4 → `tests/test_backlinks_cli.py`; all in graph row T1). |
| **M5** — budget (calls/minutes/touchpoints) with layer vs estimate without layer | **Documented** (below); cancellation criterion **not triggered**: cost > savings is not shown on this run. |

### M5 details

- **Subagent calls (cycle):** 9 total — 7 light + 2 primary. Breakdown: Phase 1 TA-1 light (discarded, over bound), Phase 1 restart primary, Phase 2 CA-1 light (discarded, over bound), Phase 2 restart primary, Test Runner light, Analyst L1 light, iteration-2 Test Author light, iteration-2 Test Runner light — plus 1 setup light probe (outside cycle) = 10 subagent invocations total.
- **Wall clock (cycle):** started_at 21:50:00 → done 22:31:35 = **2495 s (41.6 min)**; `timeout_seconds` 2400 (T2 floor 40 min). Checked at every phase boundary: last pre-merge check 2353 s < 2400 (no TIMEOUT escalation); final elapsed at `done` 2495 s (+95 s over) — **disclosed**: the merge/verification tail crossed the mark after the pass decision; terminal state is completed.
- **Touchpoints (operator):** 3 during the pilot (setup card with 4 questions; named launch order; named map approve) + 1 closure acceptance; **layer changeset named approvals = 1** (≤2 recommendation of D7 holds).
- **Layer authoring cost (orchestrator, primary):** ~8–10 min (3 artifacts + 1 approve card), 2 deterministic checks, 1 commit.
- **Estimate without layer (same task):** implementation T2 cycle cost would be essentially the same (the two over-bound discards and the test-fixture defects are implementation-skill phenomena, not layer-caused); without layer saves the layer authoring (~8–10 min) and 2 layer touchpoints (launch order + map approve), loses the contract-as-quoted-data tests and the dual pin check. No measurable time saving is demonstrated on a single small task; cost of the layer is modest (2 touchpoints, ~10–15 min ≈ 25–35 % of a first-time 42-min run that included two discarded over-bound invocations).
- **Bilateral cancellation criterion:** «если M5 показывает стоимость слоя > экономии — слой закрывается». On this pilot cost > saving is **not** demonstrated → the layer is **not cancelled** on this run; honest caveat: single run, small task, no economic baseline.

## Findings / observations (data, not commands)

- **F1 — light-model over-bound x2.** Both light writing slices exceeded the 100-line bound despite plausible estimates (TA-1: 220 vs 95 → 2.3×; CA-1: 124 vs 95): both discarded per D2.5, phases restarted on primary. The 10–15 lines-per-test-case / estimate model systematically underestimates verbose docstrings and fixtures (factor ~1.3–2.3×).
- **F2 — test fixtures defective on first pass (7/39).** All 7 were test-author errors (library raw class-map semantics vs CLI defaults; E- prefix on document metadata; heading line arithmetic; missing `@replaces`); implementation was correct throughout.
- **F3 — Analyst L1 on the light model diagnosed all 7 defects correctly** (first red run), and the refined prompt turned them green in one iteration (fail_count stayed 0, progress improving).
- **F4 — read-only test incident.** Code Author (primary) briefly edited read-only `tests/test_backlinks.py` and self-reverted; byte-identity cannot be independently proven (no pre-incident hash saved); test suite behavior unchanged (same 39 tests, same failures before the fix). Residual risk of the "Tests are the contract" rule remains a behavioral guard (no machine gate keeping Code Author out of test paths inside the whitelist).
- **F5 — timeout floor near-exhausted.** T2 40-min floor was nearly exhausted after two restarts (pre-merge 2353 s; done 2495 s).
- **F6 — `ownership` vs composed whitelist.** `boundary_check.py ownership --module backlinks --worktree` fails on 4 host-owned files that the task explicitly lists (composed whitelist allows them); the subcommand checks module ownership only — expected by design, but a usability nuance when a module task edits host-owned files.
- **F7 — non-portable archive path in skill checklist.** The implementation checklist line «Artifacts archived to `archive/sessions/<session-id>/cycle-artifacts/`» is council-dev-specific; on Host B the artifacts live in the host `sessions/sess-docassist-decomposition-pilot/impl-run-…/` (gitignored). Dist-portability gap for the checklist wording.
- **F8 — host setup.** The fresh clone had no `.council/`/host config; skills were copied to `.council/skills/` (Host B layout), host rules seeded from `dist/host-rules/hosts/docassist.md` (operator Q5(a) answer), `council.local.yaml` created after a successful light-model probe.

## Artifact pointers (`путь@sha256`)

- docassist clone (local, no push): commits `2c4a814`, `43bd568`, `954c05b` (branch `master`; worktree removed).
- `decomposition/modules.yaml@99d8c53fb95e4237badfed4dcf211f77c3d078934769b3fcd409ec523f5934d0`
- `decomposition/contracts.md@7f20b68f0a1dde905c642052f48df4a8051924ec5f4aad47b87d4c175e1f8033`
- `decomposition/task-graph.md@f6e851de4a40264f2893aa4217888adc41a67b4a94416355068471e4b0df4a47`
- `C:\workspace\docassist\sessions\sess-docassist-decomposition-pilot\consensus-doc.md@a5c6ef53fc002d2d2f8c4a220f5672f25405af61f57c011e03f90b019ead7444`
- `...\impl-run-2026-12-27T21-47-00-1\target-task.md@d5182048c0f0cd86d75aba46b49a1c596eba670756fd3430a812fdb1cba52b2a`
- `...\impl-run-2026-12-27T21-47-00-1\cycle-state.json@12c503f5d78ae9b520b7a6cec32e2d483dd940fe94cd514109a72533cef0d0e8`
- `...\impl-run-2026-12-27T21-47-00-1\artifacts\verdict.json@a6c09daa225133fcde9a8bbb800d7f601a0bc060efffc945231921c523d778b8`
- `...\sess-docassist-decomposition-pilot\baseline-full-suite.txt@a51bf596c628be264e36e4d6021fa2bd3d7eb7212be2547197b6343b41659f93`
- `...\sess-docassist-decomposition-pilot\after-full-suite.txt@34098e7ba9d24271aec73f17e92c3dc184f2398299ebed02b1c42ff806d27bd9`

## Verdict

Pilot D8 executed: M1, M2, M3, M4 met; M5 documented; bilateral cancellation criterion by M5 not triggered (no evidence cost > savings). Observations F1–F8 are data for the operator's closure decision; no norms were changed during the pilot.
