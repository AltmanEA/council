# Operations Engineer Review

## Summary Position

Dist migration can land pre-switch-over as a single atomic commit; the 12 red baseline tests are structural (dev workspace lacks `fallback/`, `docs/en/`, `defaults/translation.lock`) and must be handled via explicit skip guards — they do not indicate real host-build failure, only dev-workspace artifact absence.

## Key Findings

- [HIGH] **DIST BUILD IS STRUCTURALLY BROKEN IN DEV** (SUBJ-001, SUBJ-006): build.sh copies from `docs/en/` (line 118–132), `fallback/` (line 139), and `defaults/translation.lock` (line 108) — all absent in this dev workspace post-migration. This produces a 0-core archive that makes install.sh exit non-zero at line 54 of install.sh's core check, cascading to 6+ test failures across both suites (SUBJ-001: path remap targets missing; SUBJ-006: composition/layout tests fail at the build stage). Verified: `.council/fallback/index.md` absent from manifest, install returns exit 1, `check_all.py --root .` exits 1. These are **dev-broken, not-host-broken**.

- [HIGH] **VERSION/TAG POLICY CONFLICT** (SUBJ-007): build.sh requires either an exact git tag or explicit VERSION arg. The Spec+Guide migration has no dist-specific version yet (`council-dist VERSION`). If shipped alongside v1-stable tags, hosts will receive mismatched spec-guide dists against v1 engine pins — risk of silent semantic drift on update.sh if no version bump occurs.

- [MEDIUM] **TEST STRATEGY GAP FOR DEV-BROKEN BASELINE** (SUBJ-006): 12 test failures include AC-2 (install fails entirely), AC-5 (verification passes never reached), AC-7 (.gitignore block missing because install bails early), AC-11 (`check_all.py --root .` exits 1 without docs/en). No conditional skip guards exist today. Without them, CI on master would also go red if it lacked these source dirs — but more critically, dry-run cannot validate post-migration behavior from dev.

- [MEDIUM] **UPDATE.SH MIGRATION RISK FOR EXISTING HOSTS** (SUBJ-003): removing `vendor/` (translation engine) and `translation.lock` from new dists while old hosts still reference them creates orphan files that update.sh's UNION mechanism would correctly report as `[removed]`, but hosts with operational translators depending on `vendor/techdoc-translator` may lose functionality silently. The dry-run covers removal warnings but doesn't model gradual rollout.

- [LOW] **GUIDE CONTENT DECISION UNRESOLVED AFFECTS DIST SCOPE** (SUBJ-002, SUBJ-004): Option X (specs-only) means minimal change — just rename `docs/en/` → `docs/spec/`. Option Y adds guide shipping, which introduces guide→spec relative link breakage under isolated layout (subdirectories ship separately, so `../../spec/...` anchors resolve incorrectly). Dry-run test-dry-run.sh has no Variant-Y assertions.

## Recommendations

1. **Ship as single atomic commit D1+D2+D4 (no D3 until switch-over):** Remap paths (`docs/en/` → `docs/spec/`), remove translation machinery (vendor/, translation.lock, sanitizers), and realign tests — all in one commit. Defer D3 (guide shipping decision) to the switch-over window where content policy X vs Y gets final sign-off. This isolates the risky parts (code path changes) from the content-policy question.

2. **Add dev-environment skip guards to dist tests:** In `test_dist_composition.py` BuildHelper.build_archive() and `test_dist_isolated_layout.py` BaseIsolatedLayout.setUpClass(), add an early-skip when required source paths are absent: `self.skipTest("dist sources not present in dev workspace")`. This preserves test meaning on operational hosts while preventing dev-workspace noise. Move heavy layout/end-to-end tests to post-commit CI-on-master gating only.

3. **Bump council-dist VERSION to 0.2.0 in the migration commit:** The current version is implied v1.x tied to engine. The Spec+Guide migration changes the hosted corpus semantics; any future backport from v1-stable to this branch would carry stale EN-layout dist artifacts. Explicit version prevents ambiguity and gives operators a clear upgrade target. Add a version-compatibility note in RUNBOOK.md §Version.

4. **Add test-dry-run.sh dry-run gate for Spec+Guide assertions:** Extend step [2/6] with three checks: (a) `docs/en` does NOT appear on host (replaced by `docs/spec`), (b) `vendor/` directory absent from core-manifest, (c) `.council/docs/spec/` paths listed in Where-is-Council banner. This ensures broken-in-dev doesn't mean broken-on-host by validating the transformed output.

5. **Sync prose contracts (RUNBOOK.md + README.md + install.sh output) atomically:** AGENTS.md §1.7 binding rule — all behavioral-vocabulary changes in build/install/update scripts must be reflected in same-changeset documentation. Current RUNBOOK.md references "EN↔RU translation", "docs/en/", "translation-project" — all must be updated. Cost estimate: ~40 lines of text changes across RUNBOOK.md (§Translation section → §Spec Reference, §Legacy removed) and install.sh welcome banner (~10 lines). Include in the same commit as D1+D2.

## Open Questions

1. **Can the atomic dist-migration commit coexist with an active rehearsal window (R)?** Rehearsal-plan.md §Пин table locks engine pins to draft shas. The dist migration is an implementation-file change (per AGENTS.md §1.6) that does not touch `draft/` — so pin integrity is preserved. However, if the arbiter session re-runs test-dry-run.sh or check_all.py as part of gate evaluation, the dev workspace's structurally broken build could produce false-negative findings unrelated to draft content. Recommendation: explicitly note that dist-test failures are dev-artifact-related and should be ignored during rehearsal gate assessment.

2. **Does any operational host still depend on shipped `vendor/techdoc-translator`?** The task brief notes translation machinery is archived but does not inventory live hosts running it. If even one host depends on vendor/, the removal becomes a breaking change requiring staged rollout (ship vendor as deprecated-first, remove in next version) rather than an atomic cut.

3. **If Option Y (spec + guides) is chosen later, how does guide→spec linking work under isolated layout?** Guides in `docs/guide/<id>/` contain relative links like `../../spec/documentation-rules/index.md`. Under `.council/` isolation (framework at `.council/`, host docs at root), these resolve to different depths. Is there a remap rule needed, or should guides ship absolute `<host-root>/.council/docs/spec/...` paths? This affects D3 scope significantly.

## Status
concerns

Reason: The structural dev-broken state masks whether the actual migration code is correct. Tests pass on operational hosts but fail here — and the 12 failures provide insufficient signal about what the post-migration archive actually contains. The proposed skip guards solve the testing problem, but without a way to validate the transformed build locally, the first real-world validation happens on a host operator's machine. This is acceptable if accepted as a risk of dev/workspace asymmetry, but it warrants explicit acknowledgment.
