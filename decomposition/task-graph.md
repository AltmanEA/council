# Task graph and traceability — Council tools codebase (map v3: pilot + 2026-12-29 backfill + 2026-12-30 header-geometry)

- **Spec (object):** `sessions/sess-tools-redo-pilot/consensus-doc.md` (v2, operator disposition 2026-12-28)
- **Backfill basis:** operator named order 2026-12-29 «запуск слоя декомпозиции (backfill) по отдельному именованному заказу оператора» (confirmed: object `sessions/sess-tools-redo-pilot/consensus-doc.md`, project root `C:\workspace\council`, artifact dir `decomposition/`); scope — `WIP.md` position «Переписывание кодовой базы проекта по новым навыкам — план» (2026-12-29), item «Слой декомпозиции (backfill)».
- **Manifest:** `decomposition/modules.yaml` (map v3: 13 modules)
- **Contracts:** `decomposition/contracts.md`
- **Contract-change package (2026-12-29):** PyYAML replacement in `docmeta` and `manifest` — rows TC1/TC2 below; approved by a separate named approve on its package (contract + tests + consumers).
- **Contract-change package (2026-12-30, C1):** `docmeta` catches `RecursionError` (deeply nested YAML) as `DocMetaError`; `manifest` handles non-UTF-8/read errors on corpus files and the on-disk manifest with errors/`stderr` + exit code 2 instead of tracebacks — rows CC1-A/CC1-B below, separate named approve.
- **Contract-change package (2026-12-30, C2):** `manifest` duplicate `(type, id)` conflicts record `"<filename>: <reason>"` in `errors` (the skipped duplicate file's `rel` included) instead of the bare `id` — row CC2 below, separate named approve.
- **Contract-change package (2026-12-30, C3):** strict types instead of `str()` coercion — `docmeta` enforces string schema types in `parse_header` (numeric `Version` scalar normalized to a string) and strict `validate` rules without `str()`; `manifest` drops `str()` coercion in `build_entries` — rows CC3-A/CC3-B below, separate named approve.
- **Contract-change package (2026-12-30, C4):** the dead public field `HeaderData.warnings` is removed from `docmeta` (`HeaderData` keeps `h1_title` and `fields` only; no `warnings` attribute or keyword) — row CC4 below, separate named approve; `manifest` behavior unchanged (consumer verification only).
- **Contract-change package (2026-12-30, C5):** full typed error model in `manifest` (operator semantics: typed error objects, not strings): `ManifestError(kind, filename, reason)` for parse/read/duplicate errors and `NoDocumentsError()` for the empty-corpus sentinel; `str(err)` preserves the former text; `check`/`write` dispatch on type; consumers `bump-version` and `classify-bump` format errors via `str(e)` (messages unchanged) — rows CC5-A/CC5-B/CC5-C below, separate named approve.
- **Contract-change package (2026-12-30, C6):** `docmeta` rejects duplicate YAML keys fail-closed: a repeated key in any mapping (top-level frontmatter, nested block mapping, flow mapping `{...}`, list-item mapping `- key: value`) raises `DocMetaError` (unparsable YAML metadata block) instead of silent last-wins — row CC6 below, separate named approve; `manifest` and consumers unchanged (a rejected document surfaces as `ManifestError(kind="parse")`).
- **Contract-change package (2026-12-30, C7):** `manifest` `write` flushes and `os.fsync`s the temp file before `os.replace` (operator semantics: temp file only, no directory fsync; an fsync failure is fail-loud, removes the temp file, leaves `docs-manifest.yaml` untouched) — row CC7 below, separate named approve; `docmeta` and consumers unchanged.
- **Contract-change package (2026-12-30, C8-A):** `manifest` `write` normalizes the temp file permissions before `os.replace` (operator semantics: preserve the existing target's mode; otherwise the umask-derived default `0o666 & ~umask`; a `stat`/`chmod`/`umask` failure is fail-loud, removes the temp file, leaves `docs-manifest.yaml` untouched) — row CC8-A below, separate named approve; `docmeta` and consumers unchanged.
- **Contract-change package (2026-12-30, C8-B):** `manifest` `build_entries` no longer prints duplicate `(type, id)` errors to `stderr` (operator semantics: remove only the `build_entries` duplicate print; `check`/`write`/`main` still print one `ERROR <str(err)>` line per error) — row CC8-B below, separate named approve; `docmeta` and consumers unchanged.
- **Contract-change package (2026-12-30, C8-C):** `docmeta` enforces explicit metadata-block limits (operator semantics: container nesting depth <= 50 and line length <= 10000 in the metadata block; exceeding either raises `DocMetaError`, unparsable YAML metadata block) — row CC8-C below, separate named approve; `manifest` surfaces the standard parse error and consumers unchanged.
- **Contract-change package (2026-12-30, C9):** new shared module `header-geometry` (`tools/header_geometry.py` facade + `tools/header_geometry_lib/`) is the single source of header geometry (first raw `# ` H1 line, complete single-line HTML comment predicate, metadata-block span); `docmeta`, `tests-helpers` and `bump-version` consume it through the facade; `tests-helpers.meta_block_span` adopts the `docmeta` comment rule (any complete single-line HTML comment transparent after H1; `DOCASSIST_META_RE` stays narrow for body stamps in `content_line_count`) — rows CC9-A..CC9-D below, separate named approve.
- **Contract-change package (2026-12-30, C10):** `bump-version` migrates from the transitional `docmeta._VERSION_RE` alias to the public `docmeta.VERSION_RE`; then `docmeta` removes the transitional `_VERSION_RE` alias entirely (`docmeta._VERSION_RE` no longer exists) — rows CC10-A/CC10-B below, separate named approve.

One table is the task graph and the traceability
«acceptance criterion of the spec → task → module → test»:

- **Task** — task id; each row is a future `target-task.md` (fields and
  Pre-gate checks are owned by the `implementation` skill).
- **Depends on** — task ids or `—`; task edges form a DAG; tasks execute
  sequentially in ready order (one at a time).
- **Acceptance criterion (spec)** — criterion id from the `consensus-doc`;
  every acceptance criterion of the spec appears in at least one row together
  with a task and a test.
- **Module** — module id from `modules.yaml`; every graph task names one module.
- **Contract** — pinned `contract: <path>@<sha256>` of the contracts file at
  approval; every graph task carries one; a mismatch is a stop (never a silent
  re-pin).
- **Test** — executable test path (contract test or behavior test) proving the
  criterion; tests are written by the Test Author, the decomposition layer
  writes no tests.

| Task | Depends on | Acceptance criterion (spec) | Module | Contract | Test |
|---|---|---|---|---|---|
| T1 — `docmeta` (completed 2026-12-28) | — | A1, A2, A5, A8, A9 | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py; tests/ (full discover) |
| T2 — `manifest` (completed 2026-12-28) | T1 | A3, A4, A5, A6, A7, A8, A9, A10 | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py; tests/test_docmeta.py; tests/ (full discover) |
| T3 — `tests-helpers` (completed 2026-12-29) | — | A5, A8, A9, A10 | tests-helpers | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_tests_helpers.py (new contract test); tests/test_check_all.py; tests/test_classify_bump.py |
| T4 — `bump-version` (completed 2026-12-29) | — | A5, A8, A9, A10 | bump-version | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_bump_version.py; tests/ (full discover) |
| T5 — `check-protocol` (completed 2026-12-29) | T3 | A5, A8, A9, A10 | check-protocol | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_check_all*.py (module-owned set); tests/test_archive_skip.py; tests/test_glossary_parser.py; tests/test_link_integrity.py; tests/ (full discover) |
| T6 — `classify-bump` (completed 2026-12-29) | T3, T5 | A5, A8, A9, A10 | classify-bump | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_classify_bump.py; tests/test_dual_tree.py; tests/ (full discover) |
| T7 — `check-documenter-audit-contract-inventory` (completed 2026-12-29; module moved to council-docs at step 1) | — | A5, A8, A9, A10 | check-documenter-audit-contract-inventory | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_documenter_audit_contract_inventory.py; tests/ (full discover) |
| T8 — `check-engine-sync` (completed 2026-12-29) | — | A5, A8, A9, A10 | check-engine-sync | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_check_engine_sync.py; tests/ (full discover) |
| T9 — `check-forward-port` (completed 2026-12-29) | — | A5, A8, A9, A10 | check-forward-port | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_check_forward_port.py; tests/ (full discover) |
| T10 — `check-gate-preflight` (completed 2026-12-29) | — | A5, A8, A9, A10 | check-gate-preflight | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gate_preflight.py; tests/ (full discover) |
| T11 — `extract-project-findings` (completed 2026-12-29) | — | A5, A8, A9, A10 | extract-project-findings | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_extract_project_findings.py; tests/ (full discover) |
| T12 — `prune-engines` (completed 2026-12-29) | — | A5, A8, A9, A10 | prune-engines | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_prune_engines.py; tests/ (full discover) |
| TC1 — `contract-change`: `docmeta` stdlib YAML-subset parser | — | contract-change (PyYAML replacement, WIP 2026-12-29) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py (rewritten contract tests); tests/test_gen_manifest.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| TC2 — `contract-change`: `manifest` stdlib YAML-subset dumper + golden recreation | TC1 | contract-change (PyYAML replacement, WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (rewritten contract tests; recreated tests/fixtures/gen_manifest/golden_manifest.yaml); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC1-A — `contract-change`: `docmeta` catches `RecursionError` as `DocMetaError` | — | contract-change C1 (WIP 2026-12-29) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py (updated contract tests); tests/test_bump_version.py; tests/ (full discover) |
| CC1-B — `contract-change`: `manifest` non-UTF-8/read errors → errors + exit 2 | CC1-A | contract-change C1 (WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (updated contract tests); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC2 — `contract-change`: `manifest` duplicate `(type, id)` error records the duplicate file name | — | contract-change C2 (WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (updated contract tests); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC3-A — `contract-change`: `docmeta` strict types instead of `str()` coercion | — | contract-change C3 (WIP 2026-12-29) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py (updated contract tests); tests/test_dual_tree.py; tests/test_bump_version.py; tests/ (full discover) |
| CC3-B — `contract-change`: `manifest` `build_entries` drops `str()` coercion (strict types from `docmeta`) | CC3-A | contract-change C3 (WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (updated contract tests); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC4 — `contract-change`: `docmeta` removes dead `HeaderData.warnings` field | — | contract-change C4 (WIP 2026-12-29) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py (updated contract tests); tests/test_gen_manifest.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC5-A — `contract-change`: `manifest` typed error model (`ManifestError` + `NoDocumentsError`) | — | contract-change C5 (WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (updated contract tests); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC5-B — `contract-change`: `bump-version` consumer adaptation to typed manifest errors (`str(e)` formatting; messages unchanged) | CC5-A | contract-change C5 (WIP 2026-12-29) | bump-version | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_bump_version.py (unchanged consumer tests); tests/test_dual_tree.py; tests/ (full discover) |
| CC5-C — `contract-change`: `classify-bump` consumer adaptation to typed manifest errors (`str(e)` formatting; messages unchanged) | CC5-A | contract-change C5 (WIP 2026-12-29) | classify-bump | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_classify_bump.py (unchanged consumer tests); tests/test_dual_tree.py; tests/ (full discover) |
| CC6 — `contract-change`: `docmeta` rejects duplicate YAML keys (`DocMetaError`, fail-closed) | — | contract-change C6 (WIP 2026-12-29) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py (updated contract tests); tests/test_gen_manifest.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC7 — `contract-change`: `manifest` `write` fsyncs the temp file before `os.replace` | — | contract-change C7 (WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (updated contract tests); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC8-A — `contract-change`: `manifest` `write` normalizes temp-file permissions before `os.replace` | — | contract-change C8-A (WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (updated contract tests); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC8-B — `contract-change`: `manifest` `build_entries` does not print duplicate errors to `stderr` | — | contract-change C8-B (WIP 2026-12-29) | manifest | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_gen_manifest.py (updated contract tests); tests/test_docmeta.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC8-C — `contract-change`: `docmeta` metadata block limits (depth <= 50, line length <= 10000) | — | contract-change C8-C (WIP 2026-12-29) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py (updated contract tests); tests/test_gen_manifest.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC9-A — `contract-change`: new shared `header-geometry` module (facade + contract tests) | — | contract-change C9 (WIP 2026-12-30) | header-geometry | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_header_geometry.py (new contract tests); tests/ (full discover) |
| CC9-B — `contract-change`: `docmeta` consumes `header-geometry` facade (geometry single source; behavior unchanged) | CC9-A | contract-change C9 (WIP 2026-12-30) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py; tests/test_gen_manifest.py; tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC9-C — `contract-change`: `tests-helpers` delegates header geometry to `header-geometry`; generic-comment rule | CC9-A | contract-change C9 (WIP 2026-12-30) | tests-helpers | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_tests_helpers.py (updated contract tests); tests/test_check_all.py; tests/test_classify_bump.py; tests/ (full discover) |
| CC9-D — `contract-change`: `bump-version` consumes `header-geometry` facade (geometry single source; behavior unchanged) | CC9-A | contract-change C9 (WIP 2026-12-30) | bump-version | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_bump_version.py; tests/test_dual_tree.py; tests/ (full discover) |
| CC10-A — `contract-change`: `bump-version` migrates to public `docmeta.VERSION_RE` | — | contract-change C10 (WIP 2026-12-30) | bump-version | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_bump_version.py (updated contract tests); tests/test_dual_tree.py; tests/ (full discover) |
| CC10-B — `contract-change`: `docmeta` removes transitional `_VERSION_RE` alias | CC10-A | contract-change C10 (WIP 2026-12-30) | docmeta | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_docmeta.py (updated contract tests); tests/test_gen_manifest.py; tests/test_dual_tree.py; tests/ (full discover) |

| M5 — `tests-helpers` moved to `council-docs` (шаг 2, 2027-01-01) | — | шаг 2 | tests-helpers | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_tests_helpers.py (council-docs) |
| M6 — `check-protocol` (шаг 2, 2027-01-01) | T3 | шаг 2 | check-protocol | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_check_protocol_contract.py; tests/test_check_all_*.py (protocol groups) |
| M7 — `classify-bump` moved to `council-docs` (шаг 3, 2027-01-01) | — | шаг 3 | classify-bump | decomposition/contracts.md@590b6b386eb6c3d38097ebce225f91ac0e1d6d2ae2cce3f4cabc22591df41ed5 | tests/test_classify_bump.py; tests/test_classify_bump_dual_tree.py (council-docs) |

Notes:

- **Criteria A1–A10** are defined in `consensus-doc.md` Appendix D3. T1/T2 are
  the completed pilot rows (2026-12-28) under map v1; they keep the historical
  contract pin `decomposition/contracts.md@40656db4…` approved at that time.
  Map v2 (backfill) re-pins only the new tasks T3–T12 to the current contracts
  pin `decomposition/contracts.md@8c050e89…`; every criterion of the spec still
  appears in at least one row (A1 T1; A2 T1; A3 T2; A4 T2; A6 T2; A7 T2;
  A5/A8/A9/A10 T1–T12). Behavioral acceptance for T3–T12 is the module's seven
  required contract blocks in `contracts.md`; process criteria A5 (consumer
  tests unmodified, 0 new failures vs recorded baseline), A8 (host_rules ok +
  `tools/README.md` row same commit), A9 (`boundary_check.py check` exit 0,
  contract pin verified twice, atomic commits), A10 (report with numbers) apply
  to every backfill task.
- **T1–T12 completed:** pilot closed 2026-12-29; their rows remain for M1/M4
  traceability, not as pending work. **T3/T4 completed 2026-12-29** (backfill
  map v2: `9996a28` tests-helpers, `fc21d9c` bump-version); **T5–T12 completed
  2026-12-29** (backfill map v2); their rows remain for M1/M4 traceability, not
  as pending work. **Map v3 (2026-12-30):** module `header-geometry` added by
  contract-change C9 (13 modules), rows CC9-A..CC9-D above; the current map
  version is recorded in `decomposition/modules.yaml`.
- **Tests and anti-reversed-TDD baseline:** for modules with existing owned
  tests (`test_bump_version.py`, `test_check_all*.py`, `test_classify_bump.py`,
  `test_documenter_audit_contract_inventory.py`, `test_check_engine_sync.py`,
  `test_check_forward_port.py`, `test_gate_preflight.py`,
  `test_extract_project_findings.py`, `test_prune_engines.py`), the recorded
  oracle is their run before edits; new/updated tests are written from the
  module contract and must fail on old code first, then pass; consumer tests
  (unowned paths, including cross-module `tests/test_dual_tree.py`, dist tests,
  hook/telemetry tests) are not modified and must show 0 new failures against
  the recorded baseline. For `tests-helpers`, no dedicated test file existed:
  `tests/test_tests_helpers.py` is created as its contract test first (red
  baseline before code) and the rewrite task preserves that file; the existing
  indirect coverage (`tests/test_check_all.py`, `tests/test_classify_bump.py`)
  stays unchanged.
- **Order and atomicity:** one task at a time in ready order. T3–T12 and
  contract-change packages TC1/TC2 and C1–C10 are complete; no graph task or
  contract-change row is pending.
  Each task is one atomic commit: facade + internal modules under
  `tools/<stem>_lib/` + its tests from the contract + its `tools/README.md` row
  + WIP update as required; `tools/README.md` is a shared path explicitly listed
  in the task's allowed paths. Leftover boundary check and contract pin
  verification: `python .agents/skills/decomposition/helpers/boundary_check.py check --root . --manifest decomposition/modules.yaml`
  and `... contract --root . --task <target-task.md>` at Pre-gate and before
  merge; mismatch stops with `CONTRACT_MISSING`, never a silent re-pin.
- **Tier:** T3–T12 are T2 by the `implementation` activation matrix (each
  creates a new internal package and changes/creates its module tests; large
  diffs); a task may be raised to T3 before start by the orchestrator (e.g.
  `check-protocol`, 3901 lines), never mid-cycle. Slice plans ≤10 lines per
  `target-task.md` per the implementation light boundary.
- **Shell/hook classification (not graph rows):** `tools/gen_engine.sh`,
  `tools/collect_telemetry.sh`, `tools/install-hooks.sh`,
  `tools/hooks/pre-commit` are explicit exceptions to the module model (bash
  CLI scripts, no Python import surface/facade/internal module decomposition).
  They are not rewritten by graph tasks; their dedicated tests
  (`tests/test_gen_engine.py`, `tests/test_collect_telemetry.py`,
  `tests/test_install_hooks.py`, `tests/test_check_all_hook_contract.py`) stay
  unowned consumer tests and are covered by the A5 «0 new failures» criterion.
- **Parked items are not graph rows:** C1 is promoted above as rows CC1-A/CC1-B;
  C2 is promoted above as row
  CC2; C3 is promoted above as rows CC3-A/CC3-B; C4 is promoted above as row CC4;
  C5 is promoted above as rows CC5-A/CC5-B/CC5-C; C6 is promoted above as row
  CC6; C7 is promoted above as row CC7; C8-A is promoted above as row CC8-A;
  C8-B is promoted above as row CC8-B; C8-C is promoted above as row CC8-C; C9
  (header-geometry dedup) is promoted above as rows CC9-A..CC9-D; C10
  (VERSION_RE migration and alias removal) is promoted above as rows
  CC10-A/CC10-B.
- **PyYAML replacement contract-change (TC1/TC2):** promoted from the parked
  list to two module rows (one module per row): TC1 rewrites the `docmeta`
  contract to a built-in stdlib YAML-subset parser, TC2 rewrites the `manifest`
  contract to a built-in stdlib YAML-subset dumper and recreates
  `tests/fixtures/gen_manifest/golden_manifest.yaml`. The package (contracts
  edits + both rows + rewritten owned contract tests + consumer verification)
  is approved by one separate named approve; both rows pin the contracts hash
  above; implementation runs TC1 then TC2 (TC2 depends on TC1). `tools/README.md`
  rows for both modules are updated in the same commits; `docs-manifest.yaml`
  at the repository root stays byte-equal (`gen_manifest.py --check` exit 0).
- **Backfill changeset atomicity:** map v2 + contracts + this task graph are one
  changeset, approved by one named approve on the digest card; the commit is a
  single atomic commit by the orchestrator after approval.
- **Contract-change changeset atomicity (TC1/TC2):** the 2026-12-29 contracts
  edits + these two task-graph rows are one changeset, approved by the separate
  named approve on the contract-change package; the commit is a single atomic
  commit by the orchestrator after approval.
- **Contract-change changeset atomicity (C1):** the 2026-12-30 contracts edits +
  task-graph rows CC1-A/CC1-B are one changeset, approved by the separate named
  approve on the C1 package; the commit is a single atomic commit by the
  orchestrator after approval; implementation runs CC1-A then CC1-B.
- **Contract-change changeset atomicity (C2):** the 2026-12-30 C2 contracts edits
  + task-graph row CC2 are one changeset, approved by the separate named approve
  on the C2 package; the commit is a single atomic commit by the orchestrator
  after approval; implementation runs CC2 (`manifest`, one module; tier per the
  `implementation` activation matrix at the Pre-gate).
- **Contract-change changeset atomicity (C3):** the 2026-12-30 C3 contracts edits
  + task-graph rows CC3-A/CC3-B are one changeset, approved by the separate named
  approve on the C3 package; the commit is a single atomic commit by the
  orchestrator after approval; implementation runs CC3-A then CC3-B (`docmeta`
  then `manifest`; tier per the `implementation` activation matrix at the
  Pre-gate). Numeric `Version` scalars (`0.1`, `1`, `1.0`) stay accepted and are
  normalized to their decimal string form, keeping unchanged consumer tests and
  the golden manifest byte-equal.
- **Contract-change changeset atomicity (C4):** the 2026-12-30 C4 contracts edits
  + task-graph row CC4 are one changeset, approved by the separate named approve
  on the C4 package; the commit is a single atomic commit by the orchestrator
  after approval; implementation runs CC4 (`docmeta`, one module; tier per the
  `implementation` activation matrix at the Pre-gate). Removing the dead
  `HeaderData.warnings` field changes `docmeta` only (`manifest` never read it);
  consumer tests stay unchanged.
- **Contract-change changeset atomicity (C5):** the 2026-12-30 C5 contracts
  edits + task-graph rows CC5-A/CC5-B/CC5-C are one changeset, approved by the
  separate named approve on the C5 package; the commit is a single atomic
  commit by the orchestrator after approval; implementation runs CC5-A, then
  CC5-B and CC5-C (tier per the `implementation` activation matrix at the
  Pre-gate). The typed error model changes `manifest` return types and its
  owned tests; the consumer rows only adapt error formatting to
  `str(e)` (user-facing messages unchanged), consumer tests stay unchanged.
- **Contract-change changeset atomicity (C6):** the 2026-12-30 C6 contracts
  edits + task-graph row CC6 are one changeset, approved by the separate named
  approve on the C6 package; the commit is a single atomic commit by the
  orchestrator after approval; implementation runs CC6 (`docmeta`, one module;
  tier per the `implementation` activation matrix at the Pre-gate). Rejecting
  duplicate YAML keys changes `docmeta` only (`manifest` surfaces the
  `DocMetaError` as its standard parse error); consumer tests stay unchanged;
  the existing corpus and fixtures contain no duplicate keys (probed before
  approval).
- **Contract-change changeset atomicity (C7):** the 2026-12-30 C7 contracts
  edits + task-graph row CC7 are one changeset, approved by the separate named
  approve on the C7 package; the commit is a single atomic commit by the
  orchestrator after approval; implementation runs CC7 (`manifest`, one module;
  tier per the `implementation` activation matrix at the Pre-gate). `write`
  flushes and `os.fsync`s the temp file before `os.replace` (temp file only; no
  directory fsync); an fsync failure propagates (fail-loud), removes the temp
  file, and leaves `docs-manifest.yaml` untouched; `docmeta`, `bump-version`,
  `classify-bump` and consumer tests stay unchanged.
- **Contract-change changeset atomicity (C8-A):** the 2026-12-30 C8-A contracts
  edits + task-graph row CC8-A are one changeset, approved by the separate named
  approve on the C8-A package; the commit is a single atomic commit by the
  orchestrator after approval; implementation runs CC8-A (`manifest`, one
  module; tier per the `implementation` activation matrix at the Pre-gate).
  `write` preserves the existing target's mode or applies `0o666 & ~umask` when
  the target is absent, normalizing the temp file before `os.replace`; a
  `stat`/`chmod`/`umask` failure propagates (fail-loud), removes the temp file,
  and leaves `docs-manifest.yaml` untouched; `docmeta`, `bump-version`,
  `classify-bump` and consumer tests stay unchanged.
- **Contract-change changeset atomicity (C8-B):** the 2026-12-30 C8-B contracts
  edits + task-graph row CC8-B are one changeset, approved by the separate named
  approve on the C8-B package; the commit is a single atomic commit by the
  orchestrator after approval; implementation runs CC8-B (`manifest`, one
  module; tier per the `implementation` activation matrix at the Pre-gate).
  `build_entries` no longer prints duplicate errors to `stderr`; duplicates
  remain in `errors` (`ManifestError(kind="duplicate")`, first-wins) and are
  printed once as `ERROR <str(err)>` by `check`/`write`/CLI; `docmeta`,
  `bump-version`, `classify-bump` and consumer tests stay unchanged.
- **Contract-change changeset atomicity (C8-C):** the 2026-12-30 C8-C contracts
  edits + task-graph row CC8-C are one changeset, approved by the separate named
  approve on the C8-C package; the commit is a single atomic commit by the
  orchestrator after approval; implementation runs CC8-C (`docmeta`, one
  module; tier per the `implementation` activation matrix at the Pre-gate).
  Metadata block lines > 10000 characters and container nesting depth > 50
  raise `DocMetaError` (unparsable YAML metadata block); depth <= 50 and line
  length <= 10000 stay accepted; `manifest` surfaces the standard
  `ManifestError(kind="parse")` and skips the document; `bump-version`,
  `classify-bump` and consumer tests stay unchanged.
- **Contract-change changeset atomicity (C9):** the 2026-12-30 C9 contracts
  edits + modules.yaml update (new `header-geometry` module, dependency edges
  `docmeta -> header-geometry`, `tests-helpers -> header-geometry`,
  `bump-version -> header-geometry`) + task-graph rows CC9-A..CC9-D are one
  changeset, approved by the separate named approve on the C9 package; the
  commit is a single atomic commit by the orchestrator after approval;
  implementation runs CC9-A (new `header-geometry` module), then CC9-B
  (`docmeta`), CC9-C (`tests-helpers`) and CC9-D (`bump-version`), tier per the
  `implementation` activation matrix at the Pre-gate. Geometry semantics are
  the former `docmeta`/`bump-version` rule (any complete single-line HTML
  comment transparent after H1 and inside the block); `tests-helpers` adopts
  that geometry via the facade and keeps `DOCASSIST_META_RE` narrow only for
  body stamps in `content_line_count`; `docmeta` and `bump-version` behavior
  is unchanged; `manifest`, `classify-bump` and other consumer tests stay
  unchanged.
- **Contract-change changeset atomicity (C10):** the 2026-12-30 C10 contracts
  edits + task-graph rows CC10-A/CC10-B are one changeset, approved by the
  separate named approve on the C10 package; the commit is a single atomic
  commit by the orchestrator after approval; implementation runs CC10-A
  (`bump-version`, one module) then CC10-B (`docmeta`, one module), tier per
  the `implementation` activation matrix at the Pre-gate. CC10-A switches
  `bump-version` (versioning + plan + fixture prose + README row + updated
  contract tests) from `docmeta._VERSION_RE` to the public `docmeta.VERSION_RE`
  while behavior is unchanged and the alias still exists; CC10-B removes the
  transitional `_VERSION_RE` alias from `docmeta` (`docmeta._VERSION_RE` no
  longer exists; `VERSION_RE` stays public in `__all__`; internal docmeta
  modules use the public name; updated contract tests + README row);
  `manifest`, `classify-bump` and other consumer tests stay unchanged.
