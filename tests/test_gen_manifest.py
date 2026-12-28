"""Contract tests for the ``manifest`` module (facade ``tools/gen_manifest.py``).

Written from the module contract (decomposition/contracts.md#manifest) and the
pilot spec (Appendix A2, C, D3 A3). Replaces the pre-pilot behavioural tests
(replacement-by-equivalence; the oracle — golden manifest, old test
expectations, consumer tests — is recorded in the cycle artifacts).

Covers: public surface and constants; ``build_entries`` traversal / entry
shape / errors / duplicates; ``render`` byte-exactness; ``generate``;
``check`` (0/1/2, no writes); ``write`` (atomicity, idempotence, fail-loud);
``main`` argparse behaviour; the real CLI as a subprocess. Never touches the
live repository or the live ``docs-manifest.yaml`` (only temp roots).

Run: ``python -m unittest tests.test_gen_manifest -v`` from the repository
root. Deterministic; no network; PyYAML use is the operator-approved named
exception (already used by ``gen_manifest``).
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import gen_manifest

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "gen_manifest")
CORPUS = os.path.join(FIXTURES, "corpus")
DUAL_CORPUS = os.path.join(FIXTURES, "dual-corpus")
GOLDEN = os.path.join(FIXTURES, "golden_manifest.yaml")
FACADE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "tools", "gen_manifest.py")


def _write_doc(path, body):
    """Create <path> (parents auto-created) with ``body`` as UTF-8 text."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)


def _mk_root(tmp):
    """Empty temp root with an empty ``docs/`` directory."""
    os.makedirs(os.path.join(tmp, "docs"))
    return tmp


class TempRootMixin:
    """Per-test temp root, removed on cleanup; helpers for byte snapshots."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gen_manifest_test_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def root(self):
        return os.path.join(self.tmp, "repo")

    def snapshot(self, path):
        with open(path, "rb") as fh:
            return fh.read()

    def temp_leftovers(self, root):
        return [n for n in os.listdir(root) if n.startswith(".docs-manifest.")]


# ---------------------------------------------------------------- constants

class Constants(unittest.TestCase):
    def test_gen_marker_exact(self):
        self.assertEqual(
            gen_manifest.GEN_MARKER,
            "# GENERATED \u2014 DO NOT EDIT (sole writer: tools/gen_manifest.py; "
            "see documentation-rules \u00a72.2)\n",
        )

    def test_gen_preamble_exact_shape(self):
        p = gen_manifest.GEN_PREAMBLE
        self.assertIsInstance(p, str)
        lines = p.splitlines()
        self.assertEqual(len(lines), 14)  # incl. the trailing blank separator
        self.assertEqual(lines[0], "# Documentation Manifest")
        self.assertEqual(lines[1],
                         "# Single source of truth for project documentation layout.")
        self.assertEqual(lines[-1], "")  # trailing blank separator line
        self.assertTrue(p.endswith("\n"))


# ----------------------------------------------------------- public surface

class PublicSurface(unittest.TestCase):
    def test_public_names_callable(self):
        for name in ("GEN_PREAMBLE", "GEN_MARKER", "build_entries", "render",
                     "generate", "check", "write", "main"):
            self.assertTrue(hasattr(gen_manifest, name), name)
        for name in ("build_entries", "render", "generate", "check", "write", "main"):
            self.assertTrue(callable(getattr(gen_manifest, name)), name)

    def test_main_signature_default_argv_none(self):
        import inspect
        sig = inspect.signature(gen_manifest.main)
        self.assertEqual(list(sig.parameters), ["argv"])
        self.assertIs(sig.parameters["argv"].default, None)

    def test_docmeta_consumed_only_via_facade(self):
        # Dependency edge manifest -> docmeta: only the facade is imported;
        # docmeta_lib internals never (source-level check).
        with open(FACADE, encoding="utf-8") as fh:
            src = fh.read()
        self.assertNotIn("docmeta_lib", src)
        self.assertIn("import docmeta", src)

    def test_import_time_sys_path_side_effect(self):
        # Contract side effect: importing gen_manifest puts tools/ at the
        # front of sys.path and the docmeta facade is importable with it.
        tools_dir = os.path.dirname(FACADE)
        self.assertEqual(os.path.dirname(os.path.abspath(gen_manifest.__file__)), tools_dir)
        self.assertEqual(sys.path[0], tools_dir)
        import docmeta  # noqa: F401 (importable only thanks to that insert)


# ------------------------------------------------------------------ layout

class ModuleLayout(unittest.TestCase):
    def test_internal_package_exists_beside_facade(self):
        # Contract invariant: the facade stays tools/gen_manifest.py, internal
        # code moves under tools/gen_manifest_lib/ (private package).
        lib = os.path.join(os.path.dirname(FACADE), "gen_manifest_lib")
        self.assertTrue(os.path.isdir(lib), f"missing internal package {lib}")
        self.assertTrue(os.path.isfile(os.path.join(lib, "__init__.py")))


# ----------------------------------------------------------- build_entries

DOC_ALPHA = """# Alpha Document
id: alpha
title: Alpha \u2014 Test Document
Version: 0.2.0-draft
Status: draft
Abstraction: protocol
changelog-path: CHANGELOGS/alpha.changes.md
references: [beta, service-contract]
allow_non_index_paths: true

## Purpose

Alpha fixture.
"""

DOC_BETA = """# Beta Document
id: beta
Version: 1.0
Status: active
Abstraction: conceptual
changelog-path: CHANGELOGS/beta.changes.md

## Purpose

Beta fixture; title defaults to the H1.
"""

DOC_GUIDE = """# Guide A
id: guide-a
title: User Guide A
Version: 0.8.0
Status: draft
Abstraction: reference
changelog-path: CHANGELOGS/a.changes.md
spec_refs:
  - id: x-spec
    version: "1.0.0"

## Purpose

Guide fixture.
"""


class BuildEntriesBehaviour(TempRootMixin, unittest.TestCase):
    def _copy(self, corpus):
        dst = self.root()
        shutil.copytree(corpus, dst)
        return dst

    def test_corpus_entries_sorted_with_key_order_and_optional_keys(self):
        root = self._copy(CORPUS)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        self.assertEqual([e["id"] for e in entries], ["alpha", "beta"])
        alpha, beta = entries
        self.assertEqual(list(alpha), ["id", "path", "title", "version", "status",
                                       "abstraction", "type", "changelog-path",
                                       "references", "allow_non_index_paths"])
        self.assertEqual(alpha["path"], "docs/en/alpha/index.md")
        self.assertEqual(alpha["title"], "Alpha \u2014 Test Document")
        self.assertEqual(alpha["type"], "spec")  # legacy en tree -> spec
        self.assertEqual(alpha["references"], ["beta", "service-contract"])
        self.assertIs(alpha["allow_non_index_paths"], True)
        # beta: no optional keys; falsy title falls back to the H1 text.
        self.assertEqual(list(beta), ["id", "path", "title", "version", "status",
                                      "abstraction", "type", "changelog-path"])
        self.assertEqual(beta["title"], "Beta Document")
        self.assertEqual(beta["version"], "1.0")

    def test_traversal_order_and_guide_optional_keys(self):
        root = os.path.join(self.tmp, "repo")
        shutil.copytree(DUAL_CORPUS, os.path.join(root, "docs"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        by_id = {e["id"]: e for e in entries}
        self.assertEqual(set(by_id), {"x-spec", "guidelines-spec", "guide-a", "guide-b"})
        # type derived from the tree root; entries sorted ascending by id.
        self.assertEqual(by_id["x-spec"]["type"], "spec")
        self.assertEqual(by_id["guide-a"]["type"], "guide")
        self.assertEqual(by_id["guide-b"]["type"], "guide")
        self.assertEqual([e["id"] for e in entries],
                         sorted(e["id"] for e in entries))
        guide = by_id["guide-a"]
        self.assertEqual(guide["spec_refs"], [{"id": "x-spec", "version": "1.0.0"}])
        # Key order: fixed 7 keys, then optional keys in contract order
        # (spec_refs, changelog-path, references, allow_non_index_paths).
        self.assertEqual(list(guide), ["id", "path", "title", "version", "status",
                                       "abstraction", "type", "spec_refs",
                                       "changelog-path"])
        self.assertEqual(guide["path"], "docs/guide/a/doc.md")

    def test_empty_root_returns_no_entries_no_errors(self):
        entries, errors = gen_manifest.build_entries(_mk_root(self.tmp))
        self.assertEqual(entries, [])
        self.assertEqual(errors, [])

    def test_broken_file_recorded_and_skipped(self):
        root = self._copy(CORPUS)  # keeps docs/en/gamma/broken.md (no id)
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual([e["id"] for e in entries], ["alpha", "beta"])
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, str)
        self.assertTrue(err.startswith("docs/en/gamma/broken.md: "), err)
        self.assertIn("id", err)  # reason names the missing required key

    def test_duplicate_type_id_first_wins_stderr_and_bare_id_in_errors(self):
        root = self.root()
        _write_doc(os.path.join(root, "docs", "en", "one", "index.md"), DOC_ALPHA)
        _write_doc(os.path.join(root, "docs", "en", "two", "index.md"),
                   DOC_ALPHA.replace("id: alpha", "id: alpha"))
        _write_doc(os.path.join(root, "docs", "guide", "g", "doc.md"), DOC_BETA)
        err = io.StringIO()
        with redirect_stderr(err):
            entries, errors = gen_manifest.build_entries(root)
        # First entry wins: exactly one alpha, at docs/en/one/index.md.
        alphas = [e for e in entries if e["id"] == "alpha"]
        self.assertEqual(len(alphas), 1)
        self.assertEqual(alphas[0]["path"], "docs/en/one/index.md")
        # Conflict reported: ERROR: duplicate ... on stderr; bare id in errors.
        self.assertIn("ERROR: duplicate", err.getvalue())
        self.assertIn("alpha", errors)
        for e in errors:
            self.assertIsInstance(e, str)
            self.assertTrue(e)

    def test_only_md_files_and_slash_separated_rel_paths(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "d", "index.md"), DOC_BETA)
        _write_doc(os.path.join(root, "docs", "en", "d", "notes.txt"), "not a doc\n")
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        self.assertEqual([e["path"] for e in entries], ["docs/en/d/index.md"])
        self.assertNotIn("\\", entries[0]["path"])

    def test_title_falsy_falls_back_to_h1_and_str_coercion(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "t", "index.md"),
                   DOC_BETA.replace("Version: 1.0", "title: \"\"\nVersion: 1.0"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        self.assertEqual(entries[0]["title"], "Beta Document")  # H1 fallback
        for key in ("id", "version", "status", "abstraction"):
            self.assertIsInstance(entries[0][key], str)

    def test_allow_non_index_paths_emitted_only_for_true(self):
        root = _mk_root(self.tmp)
        body = DOC_BETA.replace("changelog-path: CHANGELOGS/beta.changes.md",
                                "changelog-path: CHANGELOGS/beta.changes.md\n"
                                "allow_non_index_paths: false")
        _write_doc(os.path.join(root, "docs", "en", "t", "index.md"), body)
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        self.assertNotIn("allow_non_index_paths", entries[0])


# ------------------------------------------------------------------ render

class RenderBehaviour(TempRootMixin, unittest.TestCase):
    def test_render_byte_exact_against_golden(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        text = gen_manifest.render(entries)
        with open(GOLDEN, "rb") as fh:
            golden = fh.read()
        self.assertEqual(text.encode("utf-8"), golden)
        # LF-only output ending with a newline (byte-exactness invariants).
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("\n"))

    def test_render_has_no_empty_list_guard(self):
        text = gen_manifest.render([])
        self.assertTrue(text.startswith(gen_manifest.GEN_PREAMBLE))
        self.assertIn(gen_manifest.GEN_MARKER, text)
        self.assertIsInstance(text, str)


# ---------------------------------------------------------------- generate

class GenerateBehaviour(TempRootMixin, unittest.TestCase):
    def test_empty_corpus_returns_none_and_no_documents(self):
        text, errors = gen_manifest.generate(_mk_root(self.tmp))
        self.assertIsNone(text)
        self.assertEqual(errors, ["no-documents"])

    def test_errors_prevent_rendering(self):
        root = self.root()
        shutil.copytree(CORPUS, root)  # keeps broken.md
        text, errors = gen_manifest.generate(root)
        self.assertIsNone(text)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("docs/en/gamma/broken.md: "))

    def test_clean_corpus_returns_rendered_text(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        with open(GOLDEN, "rb") as fh:
            self.assertEqual(text.encode("utf-8"), fh.read())


# ------------------------------------------------------------------- check

class CheckBehaviour(TempRootMixin, unittest.TestCase):
    def _clean_root(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        return root

    def test_equal_returns_zero(self):
        root = self._clean_root()
        shutil.copy(GOLDEN, os.path.join(root, "docs-manifest.yaml"))
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 0)
        self.assertEqual(err.getvalue(), "")

    def test_missing_manifest_is_empty_string_and_returns_one(self):
        root = self._clean_root()
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 1)
        out = err.getvalue()
        self.assertIn("docs-manifest.yaml (on disk)", out)
        self.assertIn("docs-manifest.yaml (generated)", out)
        self.assertIn("id: alpha", out)

    def test_drift_returns_one_with_unified_diff(self):
        root = self._clean_root()
        with open(os.path.join(root, "docs-manifest.yaml"), "w", newline="\n") as fh:
            fh.write("documents: []\n")
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 1)
        out = err.getvalue()
        self.assertIn("---", out)
        self.assertIn("+++", out)
        self.assertIn("docs-manifest.yaml (on disk)", out)
        self.assertIn("docs-manifest.yaml (generated)", out)

    def test_generation_errors_print_and_return_two(self):
        root = self.root()
        shutil.copytree(CORPUS, root)  # broken.md present
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR", err.getvalue())
        self.assertIn("docs/en/gamma/broken.md", err.getvalue())

    def test_no_documents_prints_dedicated_error_and_return_two(self):
        root = _mk_root(self.tmp)
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR", err.getvalue())

    def test_check_never_writes(self):
        root = self._clean_root()
        before = sorted(os.listdir(root))
        err = io.StringIO()
        with redirect_stderr(err):
            gen_manifest.check(root)  # missing manifest -> diff path (exit 1)
        self.assertEqual(sorted(os.listdir(root)), before)
        self.assertEqual(self.temp_leftovers(root), [])
        shutil.copy(GOLDEN, os.path.join(root, "docs-manifest.yaml"))
        before = sorted(os.listdir(root))
        with redirect_stderr(err):
            self.assertEqual(gen_manifest.check(root), 0)  # equal path
        self.assertEqual(sorted(os.listdir(root)), before)
        self.assertEqual(self.temp_leftovers(root), [])


# ------------------------------------------------------------------- write

class WriteBehaviour(TempRootMixin, unittest.TestCase):
    def _clean_root(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        return root

    def test_success_writes_golden_bytes_no_temp_leftovers(self):
        root = self._clean_root()
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 0)
        self.assertEqual(self.snapshot(os.path.join(root, "docs-manifest.yaml")),
                         self.snapshot(GOLDEN))
        self.assertEqual(self.temp_leftovers(root), [])

    def test_repeated_write_identical_bytes(self):
        root = self._clean_root()
        target = os.path.join(root, "docs-manifest.yaml")
        self.assertEqual(gen_manifest.write(root), 0)
        first = self.snapshot(target)
        self.assertEqual(gen_manifest.write(root), 0)
        self.assertEqual(self.snapshot(target), first)

    def test_errors_return_two_target_untouched_no_temp_leftovers(self):
        root = self.root()
        shutil.copytree(CORPUS, root)  # broken.md present
        target = os.path.join(root, "docs-manifest.yaml")
        sentinel = "PRE-EXISTING SENTINEL\n"
        with open(target, "w", newline="\n") as fh:
            fh.write(sentinel)
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR", err.getvalue())
        self.assertEqual(self.snapshot(target), sentinel.encode("utf-8"))
        self.assertEqual(self.temp_leftovers(root), [])

    def test_no_documents_does_not_create_target(self):
        root = _mk_root(self.tmp)
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR", err.getvalue())
        self.assertFalse(os.path.exists(os.path.join(root, "docs-manifest.yaml")))
        self.assertEqual(self.temp_leftovers(root), [])

    def test_exception_removes_temp_and_reraises(self):
        # Fail-loud external failure: os.replace blows up; the temp file must
        # be removed and the exception must propagate (not an exit code).
        root = self._clean_root()
        target = os.path.join(root, "docs-manifest.yaml")
        sentinel = "PRE-EXISTING SENTINEL\n"
        with open(target, "w", newline="\n") as fh:
            fh.write(sentinel)
        import tempfile as _tf
        real_replace = os.replace

        def boom(src, dst):
            raise OSError("simulated replace failure")

        os.replace = boom
        try:
            with self.assertRaises(OSError):
                gen_manifest.write(root)
        finally:
            os.replace = real_replace
        self.assertEqual(self.temp_leftovers(root), [])
        self.assertEqual(self.snapshot(target), sentinel.encode("utf-8"))


# -------------------------------------------------------------------- main

class MainBehaviour(TempRootMixin, unittest.TestCase):
    def test_missing_mode_is_usage_error(self):
        err = io.StringIO()
        with redirect_stderr(err):
            with self.assertRaises(SystemExit) as cm:
                gen_manifest.main([])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("usage", err.getvalue().lower())

    def test_missing_mode_is_usage_error(self):
        err = io.StringIO()
        with redirect_stderr(err):
            with self.assertRaises(SystemExit) as cm:
                gen_manifest.main([])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("usage", err.getvalue().lower())

    def test_write_and_check_are_mutually_exclusive(self):
        err = io.StringIO()
        with redirect_stderr(err):
            with self.assertRaises(SystemExit) as cm:
                gen_manifest.main(["--write", "--check"])
        self.assertEqual(cm.exception.code, 2)

    def test_check_flag_returns_check_result(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        shutil.copy(GOLDEN, os.path.join(root, "docs-manifest.yaml"))
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(gen_manifest.main(["--root", root, "--check"]), 0)

    def test_write_flag_returns_write_result(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(gen_manifest.main(["--root", root, "--write"]), 0)
        self.assertEqual(self.snapshot(os.path.join(root, "docs-manifest.yaml")),
                         self.snapshot(GOLDEN))


# ------------------------------------------------------------ real CLI run

class CliSubprocess(TempRootMixin, unittest.TestCase):
    """The facade as a real subprocess: exit codes 0/1/2, byte-exact output."""

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, FACADE, *args],
            capture_output=True, text=True, cwd=self.tmp,
        )

    def _clean_root(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        return root

    def test_check_exit_0_and_1_with_diff(self):
        root = self._clean_root()
        proc = self.run_cli("--root", root, "--check")
        self.assertEqual(proc.returncode, 1, proc.stderr)  # manifest missing
        self.assertIn("docs-manifest.yaml (on disk)", proc.stderr)
        shutil.copy(GOLDEN, os.path.join(root, "docs-manifest.yaml"))
        proc = self.run_cli("--root", root, "--check")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_write_exit_0_byte_exact_and_idempotent(self):
        root = self._clean_root()
        proc = self.run_cli("--root", root, "--write")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        target = os.path.join(root, "docs-manifest.yaml")
        first = self.snapshot(target)
        self.assertEqual(first, self.snapshot(GOLDEN))
        proc = self.run_cli("--root", root, "--write")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.snapshot(target), first)
        self.assertEqual(self.temp_leftovers(root), [])

    def test_usage_error_exit_2(self):
        proc = self.run_cli("--root", self.root())  # no --write/--check
        self.assertEqual(proc.returncode, 2)
        self.assertIn("usage", proc.stderr.lower())

    def test_default_root_is_repository_root_read_only_check(self):
        # Contract: default --root = repository root (parent of tools/),
        # computed from the facade location. Pin read-only: the facade run
        # WITHOUT --root must resolve to this repository (the live manifest
        # is byte-equal to the generated output, so --check exits 0). This
        # reads only; it never writes the live docs-manifest.yaml.
        proc = subprocess.run(
            [sys.executable, FACADE, "--check"],
            capture_output=True, text=True, cwd=self.tmp,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_broken_corpus_exit_2_no_partial_write(self):
        root = self.root()
        shutil.copytree(CORPUS, root)  # keeps broken.md
        target = os.path.join(root, "docs-manifest.yaml")
        sentinel = "PRE-EXISTING SENTINEL\n"
        with open(target, "w", newline="\n") as fh:
            fh.write(sentinel)
        proc = self.run_cli("--root", root, "--write")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("docs/en/gamma/broken.md", proc.stderr)
        self.assertEqual(self.snapshot(target), sentinel.encode("utf-8"))
        self.assertEqual(self.temp_leftovers(root), [])

    def test_no_documents_exit_2(self):
        root = _mk_root(self.tmp)
        proc = self.run_cli("--root", root, "--write")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("ERROR", proc.stderr)
        self.assertFalse(os.path.exists(os.path.join(root, "docs-manifest.yaml")))


if __name__ == "__main__":
    unittest.main()