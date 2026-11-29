#!/usr/bin/env python3
"""test_gate_preflight.py — tests for tools/check_gate_preflight.py

Pins the blocking gate-workflow pre-flight link check (consensus
sess-fix-gate-preflight-links / BLG-sess-doc-4). Subprocess-style (direct CLI
invocation → assert stdout verdict + exit code), matching tests/test_check_engine_sync.py.

Verdict table (contract):
    OK      clean pin engine              exit 0
    BROKEN  broken §7.9 links found       exit 1
    SKIPPED v1/anchor-pinned engine        exit 0 (exempt by policy)
    MISSING no engine dir supplied/absent  exit 1 (SKIPPED-as-clean bypass guard)

No git repo required: the tool reads DIST-SOURCE tag + .md files only. Spec-ref
resolvability is checked under --root. No writes outside the tmpdir.
"""

import os
import subprocess
import tempfile
import unittest

WORKTREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK_GATE = os.path.join(WORKTREE, "tools", "check_gate_preflight.py")


def _run(args, cwd=None):
    return subprocess.run(
        ["python3", CHECK_GATE] + args, capture_output=True, text=True, cwd=cwd,
    )


def _make_engine(tmpdir, tag, files, root=None):
    """Create a materialized engine tree under tmpdir/.engine/<name>.

    ``tag`` is written to DIST-SOURCE (None → no DIST-SOURCE file). ``files`` is a
    dict of filename → content. Returns (engine_dir, root_for_specrefs)."""
    engine_dir = os.path.join(tmpdir, ".engine", "pin")
    os.makedirs(engine_dir)
    if tag is not None:
        with open(os.path.join(engine_dir, "DIST-SOURCE"), "w") as fh:
            fh.write(f"tag={tag}\ncommit=deadbeefdeadbeef\n")
    for name, content in files.items():
        with open(os.path.join(engine_dir, name), "w") as fh:
            fh.write(content)
    root = root or tmpdir
    return engine_dir, root


class TestGatePreflightVerdicts(unittest.TestCase):
    def test_clean_engine_ok(self):
        """Case 1: clean engine → OK, exit 0."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "# Engine\n\nSee `protocol-core.md`.\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 0)
            self.assertIn("preflight-links: OK", r.stdout)

    def test_forbidden_docs_form_broken(self):
        """Case 2: `../docs/…md` forbidden form → BROKEN 1, exit 1."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "See `../docs/protocol-core/index.md`.\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 1)
            self.assertIn("preflight-links: BROKEN 1", r.stdout)
            self.assertIn("../docs/protocol-core/index.md", r.stdout)

    def test_forbidden_draft_form_broken(self):
        """Case 3: `draft/…md` forbidden form → BROKEN 1, exit 1."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "See `draft/session-brief.md`.\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 1)
            self.assertIn("preflight-links: BROKEN 1", r.stdout)
            self.assertIn("draft/session-brief.md", r.stdout)

    def test_v1_exempt_engine_skipped(self):
        """Case 4: origin/-pinned engine with forbidden forms → SKIPPED, exit 0."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "origin/master",
                {"index.md": "See `../docs/protocol-core/index.md`.\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 0, "v1-exempt must never gate")
            self.assertIn("preflight-links: SKIPPED", r.stdout)
            self.assertIn("v1 exempt", r.stdout)

    def test_v1_alias_exempt(self):
        """Case 4b: v1-latest alias tag → SKIPPED, exit 0."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "v1-latest",
                {"index.md": "See `../docs/glossary/index.md`.\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 0)
            self.assertIn("preflight-links: SKIPPED", r.stdout)

    def test_draft_pinned_engine_scanned(self):
        """Case 5: draft-pinned engine with forbidden forms → BROKEN, exit 1."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"a.md": "`../docs/x/index.md`\n", "b.md": "`draft/y.md`\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 1)
            self.assertIn("preflight-links: BROKEN", r.stdout)

    def test_missing_engine_dir_fails(self):
        """Case 6: absent engine dir → MISSING, exit 1 (bypass guard)."""
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, ".engine", "ghost")
            r = _run(["--engine-dir", missing])
            self.assertEqual(r.returncode, 1, "absent engine must not read as clean")
            self.assertIn("preflight-links: MISSING", r.stdout)

    def test_no_engine_dir_arg_fails(self):
        """Case 6b: no --engine-dir arg at all → MISSING, exit 1."""
        with tempfile.TemporaryDirectory() as tmp:
            r = _run([], cwd=tmp)
            self.assertEqual(r.returncode, 1)
            self.assertIn("preflight-links: MISSING", r.stdout)

    def test_multi_broken_count_matches(self):
        """Case 7: multiple distinct broken links → count matches actual."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "`../docs/a/index.md` and `../docs/b/index.md`\n"
                             "and `draft/c.md`\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 1)
            self.assertIn("preflight-links: BROKEN 3", r.stdout)

    def test_clean_mixed_content_ok(self):
        """Case 8: sibling refs + existing spec refs → OK, exit 0."""
        with tempfile.TemporaryDirectory() as tmp:
            # create a real spec file so the docs/spec ref resolves
            spec = os.path.join(tmp, "docs", "spec", "protocol-core", "index.md")
            os.makedirs(os.path.dirname(spec))
            with open(spec, "w") as fh:
                fh.write("# spec\n")
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "See `other-engine.md` and `docs/spec/protocol-core/index.md`.\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 0)
            self.assertIn("preflight-links: OK", r.stdout)

    def test_unresolvable_spec_ref_broken(self):
        """Extra: docs/spec/…md that does not exist under root → BROKEN, exit 1."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "See `docs/spec/ghost/index.md`.\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 1)
            self.assertIn("preflight-links: BROKEN 1", r.stdout)

    def test_no_dist_source_scanned_not_exempt(self):
        """Fail-safe: engine dir with no DIST-SOURCE is scanned (not exempt)."""
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, None,
                {"index.md": "`../docs/ghost/index.md`\n"},
            )
            r = _run(["--engine-dir", engine, "--root", root])
            self.assertEqual(r.returncode, 1,
                             "no DIST-SOURCE must not be treated as v1-exempt")
            self.assertIn("preflight-links: BROKEN", r.stdout)


if __name__ == "__main__":
    unittest.main()
