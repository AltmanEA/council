<!-- Council-seeded host coding rules: host-owned after seeding; Council never overwrites this file. -->

## For all

- Minimal reversible diff: change only what the task requires; do not reformat, rename, or
  refactor unrelated code. Follow the repository's existing conventions and style;
  project-specific rules may add stack-specific style.
- Honesty: verify every API, path, flag, and behavior against the repository; never invent
  them. When facts are missing or conflicting, state the gap explicitly and refuse to guess;
  never swallow a failure silently or return a misleading default.
- Tests are the contract: never delete, disable, skip, or weaken existing tests to make a
  change pass. Added or changed tests must be deterministic (no network, wall clock, real
  randomness, or environment-dependent ordering), and a reproduced defect gets a test that
  fails before the fix and passes after it.
- Security by default: keep secrets out of source code, logs, and test fixtures; validate
  input crossing a trust boundary; never execute data as code or as a shell command.
- Descriptions stay in sync: when behavior changes, update its description (README,
  docstring, prose contract, or changelog per project conventions) in the same changeset.
- Dependencies: do not add or remove a dependency without an explicit reason; before
  removing one, verify every remaining use is gone.
- Size limits: a new or changed function stays within 30 code lines and a new file within
  300; count physical code lines, excluding blank, comment-only, and docstring lines; a
  file generated wholly by a tool and a data file are exempt. Limits govern new and changed
  units only, never pre-existing violations. A host rules file may restate these numbers
  with different values (a named override wins); a Reviewer records a breach as a
  non-blocking finding, never an automatic stop.
- Functional error handling: a failure is an explicit value or a declared type, never an
  accident. For every operation that can fail, list the error kinds it can produce before
  writing it and handle each declared kind explicitly and completely; silently swallowing a
  failure or replacing it with a plausible default value is forbidden. The recognized error
  kinds: invalid input, not found, access denied, state conflict, external failure
  (network, disk, or another service), and internal error. Host templates add concrete error
  types under these kinds. A catch-all handler that only logs and continues is a violation;
  error messages never carry secrets or other people's data. Exceptions are a legitimate
  language-specific implementation, provided the contract still declares the error kinds.
- Retry-safe side effects: an operation with a side effect (a write, a send, an external
  call) must be safe to repeat — either idempotent or guarded by a state check before the
  effect lands. Do not assume a retried operation runs exactly once; when the process may
  retry it, make the retry harmless.
- Project profile: Python 3.12, standard library only; tools live in `tools/` (`*.py` +
  `*.sh`); tests are `tests/test_*.py` run with `python3 -m unittest`; never add a dependency or assume pytest.
- Prose contracts: `tools/README.md` is the single canonical tool inventory and prose
  contract; a behavior change updates the tool's row in the same changeset.

## Code Author

- Read the files you will change and their tests before editing; base decisions on the actual
  code, not on names or assumptions.
- Implement the smallest change that makes the required behavior true; stop when it does. Add
  no abstraction, option, or boilerplate that no requirement or test asks for.
- Climb the Ponytail ladder before writing any new code; stop at the first rung that holds:
  1. Does this need to be built at all? (YAGNI)
  2. Does it already exist in this codebase? Reuse the existing helper, utility, or pattern.
  3. Does the language's standard library already do this? Use it.
  4. Does a native platform feature cover it? Use it.
  5. Does an already-installed dependency solve it? Use it.
  6. Can this be one line? Make it one line.
  7. Only then: write the minimum code that works.
  The ladder runs after you understand the problem: read the task and the code it touches
  and trace the real flow end to end, then climb. The ladder shortens code, never checks:
  never be lazy about understanding the problem, input validation at trust boundaries,
  error handling that prevents data loss, security, or anything explicitly requested, and
  never trade a required verification step for a shorter diff. Rules: no unrequested
  abstractions, no new dependency that can be avoided, no unasked-for boilerplate; deletion
  over addition, boring over clever, fewest files possible; when two same-size standard
  library approaches compete, pick the edge-case-correct one. Mark a deliberate
  simplification that cuts a real corner with a known ceiling with a `ponytail:` comment
  naming the ceiling and the upgrade path, if the host repository's conventions accept such
  a marker tag. Non-trivial logic leaves one runnable check behind — the smallest thing
  that fails if the logic breaks; a process-required test (acceptance case or reproduced
  defect) is never traded for a shorter diff. A bug fix repairs the root cause: fix the
  shared function once for all its callers, not one symptom.
- CLI contract: tools exit 0 (ok), 1 (advisory finding or refusal, nothing written),
  2 (usage); advisory checks print a verdict and never block.
- Read-only git: git invoked from tool code is an advisory probe only (`status`, `log`,
  `ls-files`, `cat-file`); a tool never runs state-changing git commands.

## Test Author

- Test public behavior and contract outputs, not private implementation details.
- Cover the task's acceptance cases and every declared error path; keep tests independent and
  safe to run in any order.
- Derive expected values from the task or a verified source, not from the implementation under
  test.
- An error-path test asserts the declared error kind and that no silent fallback value or
  stray side-effect output was produced.
- Unittest-only: write tests as `unittest.TestCase` in `tests/test_<name>.py`; run
  them with `python3 -m unittest tests.<module> -v`; do not assume pytest.
- Shared fixtures: reuse `tools/tests_helpers.py`; build fixtures in temporary directory
  trees; invoke tool CLIs as real subprocesses and assert exit codes.

## Reviewer

- Verify the whole diff against the rules delivered with this prompt; each violation is a
  finding that names the rule and points to the offending lines.
- Inspect the changed code beyond the tests for logic errors, uncovered error paths, edge
  cases, and security risks.
- Check the diff for code the task did not require — unrequested abstractions, dependencies,
  or boilerplate — and record every breach of the ladder and size rules as a non-blocking
  finding that names the rule.
- Stack check: Python 3.12 stdlib-only, unittest fixtures, tools follow the 0/1/2 exit
  convention; reject third-party dependencies and pytest assumptions.
- Sync check: a behavior change in `tools/` updates its `tools/README.md` row in the same
  diff; tool code performs only read-only git operations.
