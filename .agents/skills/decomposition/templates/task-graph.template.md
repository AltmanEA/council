# Task graph and traceability — <project>

- **Spec:** `<path/to/consensus-doc.md>` (v<N>, approved <YYYY-MM-DD>)
- **Manifest:** `<decomposition-dir>/modules.yaml`
- **Contracts:** `<decomposition-dir>/contracts.md`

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

A contract change is a separate `contract-change` task row (contract + tests +
consumers) with its own named approve.

| Task | Depends on | Acceptance criterion (spec) | Module | Contract | Test |
|---|---|---|---|---|---|
| T1 | — | AC-1 | <module-id> | <decomposition-dir>/contracts.md@<sha256> | <path/to/test_file.py> |
