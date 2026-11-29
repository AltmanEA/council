# Architect Review

## Summary Position
Adopt Option X (spec-only ship, preserve Variant-B RU exclusion); remap rules must bifurcate for dual-root resolution but the host corpus under `.council/` remains spec-only and host-owned `docs/spec/` at root, so silent rot is bounded to absent `docs/guide/` — not silently broken.

## Key Findings

- [severity Critical] **Remap rule-set completeness gap** — `FRAMEWORK_DOC_IDS` (SUBJ-001/SUBJ-004) lists `translation-project` (retired, will vanish from build), but has no entry for guides (`docs/guide/`). Under Option Y, guide→spec relative links (`../../spec/...`) inside shipped guide markdown would resolve against host root where `docs/spec/` is at `.council/docs/spec/` — a silent class of dangling links. Affected: SUBJ-001, SUBJ-004.

- [severity High] **Option Y host-side resolution ambiguity** — If guides ship, the host has `.council/docs/spec/` (framework) + optional `docs/guide/` (shipped). A guide referencing its pinned `spec_refs` target must resolve against `.council/docs/spec/` via the same `_DOC_ROOTS`/`--core-root` logic as `check_all.py`. Without explicit build-time verification that every shipped guide's `spec_refs[].version` ≤ the shipped framework spec version (C-5 staleness signal exists only for advisory runtime checks), a stale pin creates silent semantic drift — the guide is valid but wrong. Affected: SUBJ-002, SUBJ-004.

- [severity High] **`update.sh` orphan cleanup for removed core files** — Removing `vendor/`, `translation.lock`, and `defaults/policy.yaml` means these entries exist in the old host manifest but not in the new one. Per the UNION-path logic (test-dry-run.sh line 129–142), they ARE deleted during update. However, `install.sh` AC-7 writes `.council/.gitignore` that includes `vendor/techdoc-translator/.env` and the telemetry section references `.council/vendor/techdoc-translator/` (lines 441, 470–476). A host getting an update without manual intervention gets contradictory state: gitignore mentions `vendor/`, installer prints a translation hint, but the actual files are gone. Affected: SUBJ-003.

- [severity Medium] **Stub tree migration coupling** — `dist/stubs/docs/en/project-concept/` must be moved to `docs/spec/project-concept/`; build.sh copies from either location (line 191–198) making the stub source a dependency. Currently build.sh falls back to `copy_template "docs/en/project-concept"` if the stub is missing, but the council concept doc itself is archived — the fallback becomes a no-op that silently ships nothing useful. Affected: SUBJ-001, SUBJ-005.

- [severity Medium] **Seed CHANGELOGS reference dead ids** — build.sh lines 148–156 seed changelogs for `documentation-rules`, `documenter-service`, `documenter-service-impl-guide`, `glossary`, `protocol-core`, `translation-project`. Post-migration, `translation-project` and `documenter-service-impl-guide` directories are gone (archived/moved), so seeds fall through the placeholder path. Seeds themselves are harmless but the log output misleads operators into thinking retired content shipped. Affected: SUBJ-001, SUBJ-005.

- [severity Low] **Install.sh verbatim path strings** — Lines 590–599 print `.council/docs/en/` and reference `docs/en/project-concept/index.md` in "Next steps". These human-readable strings must follow the path renaming but are not tested by dry-run. Affected: SUBJ-001.

## Recommendations

1. **Adopt Option X, lock variant-B**: Ship only `docs/spec/` framework subset (documentation-rules, documenter-service, protocol-core, glossary, archive guard). Host gets zero Russian prose — operator uses English specs directly. This eliminates guide→spec remap complexity entirely and keeps `_DOC_ROOTS` mapping stable.

2. **Bifurcate `FRAMEWORK_DOC_IDS` in remap rules**: Replace the flat id list with a tree-prefix prefix map: `{"docs/spec/": ["documentation-rules", ...], "docs/guide/": [...]}`. When Option X is chosen, guide map is empty but non-null, so the code structure survives future Option-Y opt-in without deletion/reinsertion. Apply to `remap_host_paths.py`, `build.sh` copy_core, and test assertions simultaneously.

3. **Sync install.sh text + gitignore with translation removal**: In the same commit as removing vendor/lock from build.sh, strip the translation reminder block (install.sh lines 468–477), remove `vendor/techdoc-translator/.env` from `.council/.gitignore` (line 441), and rewrite the "Next steps" / "Where is Council?" output to reference `docs/spec/`.

4. **Add a build-time spec-ref validation gate**: Before shipping any guide, run a quick check that each guide's `spec_refs[].version` ≤ current version of that spec in the shipped corpus. Fail the build if violated. For Option X (no guides shipped), this gate is a no-op, preserving simplicity.

5. **Guard baseline-red tests in dev workspace**: All `test_dist_*` tests assert `fallback/` presence (AGENTS.md §1.8: fallback is intentionally absent here). Add an explicit `skip-if-no-fallback` guard rather than chasing real failures — the dry-run validates the built archive, not the dev workspace structure.

## Open Questions

1. Does any external CI/automation consumer (not internal workspace) depend on the `docs/en/` path convention being available in dist archives? Consensus Q3 assumed none.
2. Should the `.council/.gitignore`'s `vendor/techdoc-translator/.env` entry be conditionally written (only if vendor/ ships), or unconditionally removed from the skeleton?
3. Is there a commitment to implement a `docs/spec/project-concept/` stub as a proper framework doc (not just a neutral template), or does the neutral-stub approach in `dist/stubs/` suffice for all use cases?

## Status
concerns
