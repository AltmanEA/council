# Consensus Document — Full Spec+Guide Migration of the dist Channel

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-27
session-id: sess-dist-spec-guide-migration
analyzer_enabled: false

## Decision

**ADOPT — plan approved with amendments.** The dist channel migrates to the
Spec+Guide model as a **single atomic commit (D1+D2+D4)** now, with the
guide-shipping content policy (**D3**) deferred to the switch-over window.
Distribution content policy: **Option X** (ship `docs/spec/` framework subset
only; no RU guides on host), with code structure kept forward-compatible for
a later Option-Y opt-in.

Final statuses: Architect — agree; RelSec — concerns (all residual asks
accepted into the plan as C-3/C-6 requirements; none blocking); HCD — agree;
Ops — agree. No escalations sustained.

## Rationale (condensed)

- Fact-check during Round 1 withdrew the shared Phase-2 premise that guide→spec
  relative links (`../../spec/...`) break under `.council/` isolation — depth
  is preserved. The genuine guide hazards (guide↔guide dead links under
  partial subsets; `spec_refs` pins resolving to unshipped specs) only
  materialize under Option Y and are deferred with D3.
- Single-owner host model (no external fleet, RUNBOOK §1) makes atomic removal
  of the translation subsystem safe; no staged rollout needed.
- `check_all.py` already implements the RelSec-requested advisory-not-critical
  semantics for guide staleness (LOW `guide-stale` per consensus
  `sess-doc-redesign-spec-guide` C-5) — no tool change needed.
- The dev workspace is structurally broken for dist builds by design (no
  `fallback/`, AGENTS.md §1.8); skip-guards + synthetic-root dry-run separate
  dev-noise from real regressions.

## Amended Plan (C-1 … C-8)

**C-1. Content policy (SUBJ-002).** Option X now: core ships
`docs/spec/{documentation-rules, documenter-service, protocol-core, glossary}`
+ archive guard `docs/spec/archive/index.md` (renamed from `docs/en/...`).
No guides ship. `remap_host_paths.py` `FRAMEWORK_DOC_IDS` becomes a
**bifurcated tree-prefix map** (`docs/spec/`: [ids]; `docs/guide/`: [] —
empty but present), so Option-Y opt-in later is additive, not a rewrite.
Future Option-Y preconditions (recorded, not implemented now): closed guide
subset (all guide↔guide links satisfied) or build-time link sanitization;
build-time gate `spec_refs[].version` ≤ shipped spec version.

**C-2. D1 — path remap `docs/en/` → `docs/spec/` (SUBJ-001, SUBJ-004, SUBJ-005).**
`dist/build.sh` copy_core list + archive guard + stub copy/fallback branches;
stub tree move `dist/stubs/docs/en/project-concept/` →
`dist/stubs/docs/spec/project-concept/`; `install.sh` verbatim strings
(lines ~566, 590–599: Where-is-Council banner, Next-steps); `update.sh`
header comment (line 17); `remap_host_paths.py` prefix rules (docs/spec,
bifurcated map, drop `translation-project`); `test-dry-run.sh` assertions;
all `tests/test_dist_*` path expectations.

**C-3. D2 — translation machinery out of dist (SUBJ-003).**
Stop shipping `vendor/` (techdoc-translator) and `defaults/translation.lock`;
remove `translation-project` from copy_core and remap id list; drop the
`has_translation:` sanitizer and the `docs/ru/` body-text sanitizer (first
verify the shipped spec corpus contains neither — otherwise convert
sanitizers, don't delete them); remove install.sh EN→RU enablement hint
(lines ~468–477) and the `vendor/techdoc-translator/.env` entry from the
`.council/.gitignore` skeleton; fix the seed-CHANGELOGS id list (drop
`translation-project`, `documenter-service-impl-guide`).
Host-transition requirements (RelSec, accepted): (a) update.sh prints an
explicit one-line credential advisory when any path under
`.council/vendor/techdoc-translator/` is removed (`.env` preserved in
backup dir); (b) update.sh prints an `[action required]` banner when the
old core-manifest contained `docs/en/` paths absent from the new one,
listing files the operator should re-check in their hand-edited
AGENTS.md/skill files (notice, not a fail-stop gate).

**C-4. D4 — test realignment (SUBJ-006).** Skip-guards in
`test_dist_composition.BuildHelper` and
`test_dist_isolated_layout.BaseIsolatedLayout.setUpClass`:
`skipTest("dev workspace: no fallback/")` when required source dirs are
absent (guard prints the reason; exit not counted as failure).
Representative validation stays possible from dev: materialize a synthetic
minimal staging tree in `$TMPDIR` (placeholder `fallback/`, `docs/spec/`,
etc.) and run build.sh + dry-run against it with `COUNCIL_ALLOW_DIRTY=1` —
build.sh derives ROOT_DIR from its own location, so a copied `dist/` in the
staging root is self-contained. Heavy end-to-end layout tests are gated in
CI-on-master. `test-dry-run.sh` gains Spec+Guide assertions: no `docs/en`
anywhere on host; no `vendor/` in core-manifest; `.council/docs/spec/`
entries present; no `defaults/translation.lock`. The 17 pre-existing
`test_install_hooks` tearDown ERRORs are known-red and out of scope.

**C-5. VERSION (SUBJ-007).** First Spec+Guide dist is explicitly
**council-dist 0.2.0** (passed as VERSION or tagged at release); existing
0.1.x hosts will not hit the update.sh equal-version skip. RUNBOOK gains a
version-compatibility note; install banner prints the distribution model
(HCD rec: e.g. `council-dist 0.2.0 (Spec+Guide model)`).

**C-6. Prose-contract sync in the SAME commit (SUBJ-007, AGENTS.md §1.7).**
RUNBOOK.md (translation section removed/replaced by spec-reference note;
rollback paragraph: backup dir + `update.sh <old.tar.gz> --force`), README.md
(path table), install.sh terminal vocabulary. RUNBOOK preamble adds one line
acknowledging the model change and that RU guides are not yet shipped.

**C-7. Sequencing.** One atomic commit D1+D2+D4 (+ stub move + prose sync).
Touches only implementation files (`dist/`, `tests/`); does not touch
`draft/`, engine pins, or `docs/` project documents — rehearsal/gate windows
unaffected. D3 (guide shipping policy X-final vs Y) executes inside the
switch-over window per `rehearsal-plan.md`, not before. The WIP migration
task's dist follow-up item closes when this commit lands.

**C-8. Stub comment (SUBJ-005).** Stub header comment rewritten to point the
operator to the framework docs (`docs/spec/glossary`) and note RU guides
follow post-upgrade; AGENTS.md.template Next-steps block gains the same
one-liner. Documentation text only — no functional dependency on guides.

## Accepted Risks

- Dev workspace cannot run the full dist suite until C-4 guards land;
  mitigation: synthetic-root dry-run remains the dev-representative check.
- Host-authored files (operator-edited AGENTS.md/skills) referencing
  `docs/en/` drift silently; bounded by the small shipped-id set and covered
  by the update.sh `[action required]` notice. No automated host rewrite is
  performed (silent rewrite rejected — would destroy operator edits).
- Option-Y content policy is decided later, at switch-over; if reversed to Y,
  the C-1 preconditions (closed subset, build-time spec_refs gate) become
  mandatory then.

## Execution Gate

Execution of C-1…C-8 is a separate implementation changeset requiring the
operator's step-(5) in-chat approval (implementation files — outside
Documenter §2, but the operator approval principle applies to the session's
outcome). This document IS the approved plan; nothing here authorizes code
changes by itself.
