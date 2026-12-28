# Task graph and traceability — Council tools redo pilot (`docmeta`, `manifest`)

- **Spec:** `sessions/sess-tools-redo-pilot/consensus-doc.md` (v2, operator disposition 2026-12-28)
- **Manifest:** `decomposition/modules.yaml`
- **Contracts:** `decomposition/contracts.md`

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
| T1 — `docmeta` | — | A1, A2, A5, A8, A9 | docmeta | decomposition/contracts.md@40656db4bbdfe7b3c8cd49cfde8590c23f3ebf733689e008d6c41d117fcf8eb9 | tests/test_docmeta.py; tests/ (full discover) |
| T2 — `manifest` | T1 | A3, A4, A5, A6, A7, A8, A9, A10 | manifest | decomposition/contracts.md@40656db4bbdfe7b3c8cd49cfde8590c23f3ebf733689e008d6c41d117fcf8eb9 | tests/test_gen_manifest.py; tests/test_docmeta.py; tests/ (full discover) |

Notes:

- **Criteria A1–A10** are defined in `consensus-doc.md` Appendix D3. This table
  refines the Appendix B2 draft: A2 stays with its module (`docmeta`/T1), A3 and
  A6 are assigned to `manifest`/T2 (they prove `gen_manifest` tests and CLI),
  A4 (both pilot test modules green) is checked on T2, A5 and A8 and A9 are
  repeated on both tasks (checked again after each task's commit), A1 is the
  layer precondition checked at T1 Pre-gate, A10 is the final report on T2.
- **Test replacement exception** (`consensus-doc.md` Appendix D2): only
  `tests/test_docmeta.py` (34 old tests) and `tests/test_gen_manifest.py` (7
  old tests) may be replaced. Replacement-by-equivalence: the oracle is
  recorded before any edits (run of the old 34 + 7 tests, hash of
  `tests/fixtures/gen_manifest/golden_manifest.yaml`, baseline failure list of
  the full `tests/` run); `golden_manifest.yaml` is normalized to LF before the
  oracle is fixed (operator decision Q3); new tests are written from these
  contracts and must fail on the old code first (anti-reversed-TDD baseline);
  consumer tests are not edited; acceptance is 0 new failures of
  `python -m unittest discover tests` against the recorded baseline.
- **Order and atomicity:** T1 → T2 strictly, one task at a time. Each task is
  one atomic commit: facade + internal modules + replaced tests for that module
  + its `tools/README.md` row (+ the LF golden normalization with T2).
- **Tier:** both tasks are T2 by the `implementation` activation matrix; T1 may
  be raised to T3 before start (two interacting new modules), never mid-cycle.
- **Parked items are not graph rows:** `contract-change` candidates from
  operator decision point 6 (uncaught non-UTF-8/`RecursionError` → exit 2,
  duplicate file name in `errors`, strict types, `warnings`, typed
  `no-documents`, duplicate YAML keys, `fsync`), `PyYAML` replacement,
  rewriting other tools / backfill, header-geometry dedup and
  `bump_version.py` migration to `VERSION_RE` are outside this pilot; each
  becomes a separate `contract-change` row with its own named approve.
- **Contract pin:** the `decomposition/contracts.md@<sha256>` value above is
  verified by `helpers/boundary_check.py contract --root <root> --task
  <target-task.md>` at the Pre-gate and again before merge; a mismatch or
  missing pin stops with `CONTRACT_MISSING`, never a silent re-pin.
