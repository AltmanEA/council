# Prompt: Dist Spec+Guide Migration (D1+D2+D4) — switch-over step 1

## Context

You are operating in the `council-dev` workspace:
- **Working directory:** `/home/pn/projects/council-dev`
- **Branch:** `v2-dev`
- **This is a Council framework development workspace.**

**Language rule:** All interactions with the operator (approvals, questions, summaries) must be conducted in **Russian**. Technical artifacts (code, commit messages, checklists) may remain in English per project convention.

## Task

Execute the **approved** dist migration plan — one atomic commit implementing **D1 + D2 + D4** plus prose-contract sync:

- **Authoritative checklist:** `dist-migration-plan.md` (repo root) — follow every item of sections D1, D2, D4, «Проза-контракты», «Версия», and the «Gate перед коммитом» section.
- **Authoritative decisions (C-1…C-8):** `sessions/sess-dist-spec-guide-migration/consensus-doc.md` — consult when the plan summary is ambiguous.
- **Status context:** gate window G passed (arbiter verdict PASS, operator-approved); this work precedes `switch-over-procedure.md` step 5 (dist build). The plan was operator-deferred until after the test councils — the councils are done.

## Scope boundaries (hard rules)

- **Touches ONLY:** `dist/` (build.sh, install.sh, update.sh, remap_host_paths.py, test-dry-run.sh, stubs, README, RUNBOOK) and `tests/` (test_dist_composition.py, test_dist_isolated_layout.py), plus the Documenter-owned spec update `docs/spec/planned-architecture/council-distribution.md` (0.1.0 → 0.2.0) with its changelog and manifest regen.
- **Do NOT touch:** `draft/`, `.engine/`, `docs/guide/`, other `docs/spec/` files, `fallback/` (absent by design here). Any `draft/` edit shifts the engine pin and invalidates the passed gate — never do it.
- **Pin invariance check before finishing:** `git rev-parse draft-freeze-1^{commit}` must still equal `9662fb7`.
- Option X is final (no guides shipped to host); do not ship RU guides (D3 deferred to switch-over).

## Key plan items not to miss

1. **D1** — path remap `docs/en/` → `docs/spec/` across build.sh copy_core list, stubs relocation (`dist/stubs/docs/en/project-concept/` → `docs/spec/...`), install.sh banners, update.sh comment, remap_host_paths.py prefixes, test-dry-run asserts, test path expectations.
2. **D2** — translation machinery out of dist: no `vendor/`, no `defaults/translation.lock`, drop `translation-project` from copy_core and seed-CHANGELOGs (+ drop `documenter-service-impl-guide` from seed list); sanitize/remove `has_translation:` sanitizer per its stated condition; install.sh EN→RU hint removal; remap FRAMEWORK_DOC_IDS split map (empty guide-map preserved for Option Y); update.sh credential-advisory + old/new core-manifest drift notice.
3. **РЕГИСТРАЦИЯ items (vendor chain already deleted, commit 41f21be):** remove stale dry-run asserts (translation.lock present, `.env` exclusion), stale test asserts in both dist test files, dead `copy_core "vendor"` / `.env` rm lines in build.sh; update spec `council-distribution.md` §Core + §7 via the **Documentation Worker skill** (`skill("documentation")`) with council-dist 0.2.0.
4. **D4** — skip-guards for the dev workspace (no `fallback/` at baseline): `skipTest("dev workspace: no fallback/")` in BuildHelper and BaseIsolatedLayout.setUpClass; representative verification via staging-tree in `$TMPDIR` with synthetic `fallback/` + `docs/spec/` + `COUNCIL_ALLOW_DIRTY=1`; new dry-run asserts (no `docs/en` on host, no `vendor/` in core-manifest, `.council/docs/spec/` present, no translation.lock).
5. **Prose contracts (C-6, same commit):** RUNBOOK translation→spec-reference note, rollback paragraph, version-compat note (C-5), Spec+Guide preamble; README path table; install.sh banner `council-dist 0.2.0 (Spec+Guide model)`; stub comment + AGENTS.md.template next-steps glossary pointer.

## Process

1. **Pre-read:** this prompt → `dist-migration-plan.md` (full) → `sessions/sess-dist-spec-guide-migration/consensus-doc.md` → `docs/spec/planned-architecture/council-distribution.md` → affected `dist/` scripts and `tests/test_dist_*.py` files.
2. **Request operator approval** (in Russian) before any writes: present the changeset outline (files to change, spec bump 0.2.0, single atomic commit) and obtain the chat `approve` act (Instant operator approval). The plan is pre-approved as a whole; this is the step-(5) go-ahead for execution.
3. **Implement D1 + D2 + D4 + prose contracts.** Documentation changes (the one spec file + changelog + manifest regen via `tools/gen_manifest.py`/`bump_version.py`) go **exclusively through the Documentation Worker skill** — never hand-edit specs or the manifest.
4. **Gate before commit (from the plan):**
   - `bash dist/test-dry-run.sh` green on the staging root;
   - `python3 -m unittest tests.test_dist_composition tests.test_dist_isolated_layout` — skip-guards fire, remainder green;
   - `python3 tools/check_all.py` — high=0 (no docs regressions);
   - prose-contract sync verified (RUNBOOK/README vs actual script behavior).
   - **Baseline known-red (do not chase):** `tests/test_install_hooks.py` tearDown ERRORs (~17) pre-exist; verify **newly-red = 0** against the pre-change baseline (stash-and-run comparison), not total-red = 0.
5. **Land as ONE atomic commit** (both write phases together; abort both on failure), message referencing the consensus `sess-dist-spec-guide-migration` and the D1/D2/D4 checklist, trailers: `premise-shift: none` (draft/ untouched).
6. **Update `WIP.md`** (implementation file, direct edit): mark the dist-migration item executed with the commit sha and gate results.

## Constraints

- No edits to `draft/`, `.engine/`, `fallback/`, or any spec except `council-distribution.md` via the Documentation Worker after operator approve.
- Do not move or create freeze/rehearsal tags.
- `dist/out/` artifacts are gitignored; do not commit build outputs.
- If any gate check fails in a way you cannot fix within scope, STOP and report to the operator (in Russian) rather than weakening an assert to pass.

## Expected Deliverable

- One atomic commit on `v2-dev`: dist migration D1+D2+D4 + prose contracts + spec `council-distribution` 0.2.0 + manifest regen + `WIP.md` update.
- Verification evidence in your final report: dry-run green, dist tests green/skipped as designed, `check_all.py` high=0, newly-red=0 vs baseline, `draft-freeze-1` pin unchanged (`9662fb7`).
