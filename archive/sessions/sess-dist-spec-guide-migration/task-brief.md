# Session Task Brief — Full Spec+Guide Migration of the dist Channel

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-27
session-id: sess-dist-spec-guide-migration
analyzer_enabled: false  # meta-task: distribution/tooling migration plan; Core roster + Operations Engineer

## Session Goal

Produce an approved **plan for the complete migration of the dist channel
(`dist/`, `tests/test_dist_*`, `tests/test_install_hooks`) from the retired
1:1 EN↔RU host layout to the Spec+Guide model** — deciding distribution
content policy (what ships to hosts), the migration of retired translation
machinery out of dist, host path-remap semantics, stub/template changes, test
realignment, and a validated commit sequence.

## Context (verified 2026-11-27)

- The documentation migration to Spec+Guide is COMPLETE in the source repo:
  `docs/spec/` (31 EN specs, authoritative) + `docs/guide/` (6 RU guides,
  derivative via pinned `spec_refs`); `docs/archive/ru-legacy/` history;
  translation machinery archived (`tools/archive/`, `defaults/archive/`,
  `docs/spec/archive/translation-project/`); manifest v0.4 (`type:`/`spec_refs`);
  marker commit `b7b35ee [migration] COMPLETE`.
- The dist channel was intentionally left on the old model and is the sole
  open item of the migration task (WIP.md, follow-up line):
  - `dist/build.sh` (362 lines): copies core `docs/en/{documentation-rules,
    documenter-service, translation-project, protocol-core, glossary}` +
    archive guard `docs/en/archive/index.md`; ships `vendor/techdoc-translator`
    (translation engine) and `defaults/translation.lock`; transforms: strips
    `has_translation:` lines, sanitizes body-text `docs/ru/*.md` refs to
    placeholders, removes service-contract cross-ref; stub
    `dist/stubs/docs/en/project-concept/index.md` as host template.
  - `dist/install.sh` (603): prints `.council/docs/en/` paths, EN→RU
    translation enablement hint (line ~472).
  - `dist/remap_host_paths.py` (124): prefixes framework ids (incl.
    `translation-project`) under `.council/docs/en/`; host-owned `docs/en/<id>/`
    stays at root.
  - `dist/update.sh` (222), `dist/test-dry-run.sh` (184): Variant-B assertions
    (`docs/ru must NOT exist`, `translation.lock present`, `docs/en/archive`
    guard).
  - `dist/RUNBOOK.md` (262), `dist/README.md` (225): host-facing procedure in
    old-model vocabulary.
  - `tests/test_dist_composition.py` (917), `tests/test_dist_isolated_layout.py`
    (745), `tests/test_install_hooks.py` (265): assert old layout.
  - ~5 dist tests already red at baseline in this dev workspace (no `fallback/`
    by design, AGENTS.md §1.8); `test_install_hooks` has 17 known-red
    tearDown ERRORs (pre-existing, do not chase).
- Variant-B composition (consensus sess-dist-content-review, 2026-11-22) is
  the current content policy: ship only 5 framework specs + archive guard +
  fallback + tools + skills; RU mirrors deliberately NOT shipped.
- Isolated-install layout (consensus sess-dist-isolated-install-2026-11-22):
  framework under host `.council/`, host docs at host root,
  `remap_host_paths.py` bridges source-repo paths to `.council/`-prefixed ones.
- Operator principles are binding premises: Instant operator approval; Maximum
  simplicity; Commit audit as primary error control.
- Prose-contract synchronization is binding (AGENTS.md §1.7): RUNBOOK/README/
  SKILL.md must change with behavior in the same changeset.

## Proposal Under Review (draft, for critique — not adopted)

D0. Content policy (the design decision): under Spec+Guide, what ships?
   Option X (spec-only): ship `docs/spec/` framework subset only (as today,
   renamed); guides are source-repo-only (Variant-B "no RU" preserved —
   guides are RU). Host gets zero Russian prose.
   Option Y (spec + guides): ship selected framework guides too (host operator
   is Russian-speaking); reverses Variant-B's RU exclusion with new rationale
   (guides are derivative human content, not parity-critical mirrors).
D1. Paths: `docs/en/` → `docs/spec/` throughout build.sh, install.sh,
   remap_host_paths.py, test-dry-run.sh, stubs tree
   (`dist/stubs/docs/en/project-concept` → `docs/spec/project-concept`);
   update.sh touched-comment fixes.
D2. Translation machinery out of dist: stop shipping `vendor/`
   (techdoc-translator), `defaults/translation.lock`; drop `translation-project`
   from copy_core and remap id list; drop `has_translation:` sanitizer and
   `docs/ru/` ref sanitizer (no such lines/refs in new corpus — verify);
   remove install.sh EN→RU hint.
D3. Guide-specific policy (only under Option Y): which guide ids ship
   (e.g. getting-started, operator-workflow, troubleshooting); guide→spec
   relative links (`../../spec/...`) break under isolated layout — need remap
   rule or sanitization; `spec_refs` pins vs host check_all (host has no spec
   for pinned versions?); guide changelogs seeds.
D4. Test realignment: test_dist_composition, test_dist_isolated_layout,
   test_install_hooks, test-dry-run.sh assertions rewritten for chosen layout;
   baseline-broken dist tests in dev workspace handled explicitly (skip guard
   or layout-conditional) without touching fallback/ or the frozen window state.
D5. Sequence: single atomic commit vs staged; version/tag implications for
   dist artifacts (council-dist VERSION); RUNBOOK/README/SKILL.md prose
   contract sync in same changeset.

## Focus Areas
- Content-policy decision X vs Y (SUBJ-002) — the only genuine design choice;
  everything else is consequence.
- Isolation correctness: what happens on a host when guide→spec relative links,
  `spec_refs` versions, and manifest tooling meet the `.council/` split.
- Removal safety of translation machinery from the delivery channel (any host
  still depending on shipped vendor/ or lock?).
- Test strategy where the build is structurally broken in the dev workspace.
- Sequencing vs v2 switch-over and engine pins; reversibility.

## Questionnaire per Role

**Architect:**
- Q1: Is the host layout (`.council/` framework vs host root docs) still
  coherent under two doc types? Where must `remap_host_paths.py` semantics
  change, and what is the minimal coherent rule set?
- Q2: Option X vs Y — which keeps source-of-truth authority intact on the host
  (host has partial spec corpus + possibly guides with pinned spec_refs that
  resolve to nothing)?

**Reliability & Security Specialist:**
- Q1: Failure modes of shipping partial corpora: dangling guide→spec links,
  `spec_refs` pointing at versions absent from host, check_all.py on host
  reporting false-criticals. What host-side invariants must the build enforce?
- Q2: Risks of removing vendor/translation machinery from new dists while old
  hosts update via update.sh — orphaned files, update.sh core-manifest diff
  behavior, rollback path.

**Human-Centric Designer:**
- Q1: For the host operator (RU-speaking): is an English-only host docs set
  acceptable, or do guides materially change first-run experience? Which guide
  ids earn the shipping cost (Option Y subset)?
- Q2: RUNBOOK/install output vocabulary migration — what must the operator
  see differently so the transition is not silent?

**Operations Engineer:**
- Q1: Commit sequencing vs the frozen migration window, engine pins, and v2
  switch-over; can dist migration land pre-switch-over in dev workspace given
  the structural `fallback/` absence, or is it strictly a switch-over step?
- Q2: Test realignment strategy (baseline-red handling), dist VERSION/tag
  policy, and dry-run gate design so broken-in-dev does not mean broken-on-host.

## Output Limits
- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role

## Expected Discussion Rounds
Complex task: up to 2 rounds.

## Subject List
- SUBJ-001: Core corpus remap `docs/en/` → `docs/spec/` in build.sh,
  install.sh, update.sh, test-dry-run.sh, remap_host_paths.py, dist/stubs/
- SUBJ-002: Content policy — ship guides to hosts or not (Option X vs Y);
  successor to Variant-B RU exclusion
- SUBJ-003: Removal of translation machinery from dist (vendor/,
  translation.lock, translation-project, has_translation/ru-sanitizers,
  install.sh hint) and update.sh migration of existing hosts
- SUBJ-004: Host path-remap semantics for two doc types (framework ids under
  `.council/docs/spec/`, host docs at root; guide refs resolution under Option Y)
- SUBJ-005: Stubs/templates (project-concept stub relocation; guide stubs if
  Option Y; seed changelogs set)
- SUBJ-006: Test realignment (composition, isolated layout, install hooks,
  dry-run) and handling of baseline-broken build in the dev workspace
- SUBJ-007: Sequencing, reversibility, VERSION/tag policy, prose-contract sync
  (RUNBOOK/README) within or beside the switch-over procedure

## Additional Context / Constraints
- Migration window is closed (`b7b35ee`); this session plans NEW work; nothing
  here reopens docs/ artifacts. dist/, tests/, tools/ are implementation files
  (AGENTS.md §1.6) — outside Documenter control, but their prose contracts
  (RUNBOOK, SKILL.md, tools/README) must sync in the same changeset.
- The output of this session is the PLAN itself (consensus = approved plan),
  per operator request "проведи консилиум, нужен план на выполнение полной
  миграции". Execution afterwards requires operator step-(5) approval.
- Do not propose changing `fallback/`, the frozen engine, or draft/ protocol
  text; dist ships fallback/ as-is.
