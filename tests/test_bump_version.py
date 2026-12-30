"""Contract tests for the ``bump-version`` module (facade ``tools/bump_version.py``).

Written from the module contract ``decomposition/contracts.md`` section
``## bump-version`` (pinned @ 8c050e8). Everything asserted here is public
surface or externally observable behaviour: ``__all__``, ``BumpError``,
``bump_version``, ``main``, the CLI, the three-artifact write with rollback,
newline preservation, dry-run zero writes, and the module-layout invariant
(private package ``tools/bump_version_lib/`` beside a thin facade).

Fixtures live under ``tests/fixtures/bump_version/`` and are copied into
tempdirs; the live repo root and the live ``docs-manifest.yaml`` are never
touched. Unittest only, stdlib (+ PyYAML via the facades, as everywhere in
this repo), deterministic, independent of test order.
"""
from __future__ import annotations

import ast
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

import yaml

TOOLS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import bump_version  # noqa: E402
import gen_manifest  # noqa: E402

FIXTURES = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "fixtures", "bump_version")
CORPUS = os.path.join(FIXTURES, "corpus")
BROKEN = os.path.join(FIXTURES, "broken")

#: The contract's normative write order (document, changelog, manifest),
#: keyed by destination basename within the fixture corpus.
TARGET_BASENAMES = {"index.md": 0,
                    "alpha.changes.md": 1,
                    "docs-manifest.yaml": 2}


def _copy_corpus() -> str:
    """Copy the fixture corpus to a temp root, normalize it to LF (git blob
    newlines; the working tree may carry CRLF), and generate its manifest."""
    root = tempfile.mkdtemp(prefix="bv-repo-")
    repo = os.path.join(root, "repo")
    shutil.copytree(CORPUS, repo)
    for dirpath, _, filenames in os.walk(repo):
        for name in filenames:
            if name.endswith(".md"):
                path = os.path.join(dirpath, name)
                with open(path, "rb") as fh:
                    data = fh.read()
                with open(path, "wb") as fh:
                    fh.write(data.replace(b"\r\n", b"\n"))
    assert gen_manifest.main(["--root", repo, "--write"]) == 0
    return repo


def _snapshot(root: str) -> dict:
    """repo-relative path -> raw bytes for every file under *root*."""
    out = {}
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            abs_path = os.path.join(dirpath, name)
            rel = os.path.relpath(abs_path, root).replace("\\", "/")
            with open(abs_path, "rb") as fh:
                out[rel] = fh.read()
    return out


def _read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def _run(root: str, *argv):
    """Run ``bump_version.main``; returns (rc, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = bump_version.main(["--root", root, *argv])
    return rc, out.getvalue(), err.getvalue()


def _doc_path(root: str, doc_id: str) -> str:
    return os.path.join(root, "docs", "en", doc_id, "index.md")


def _changelog_path(root: str, doc_id: str) -> str:
    return os.path.join(root, "CHANGELOGS", f"{doc_id}.changes.md")


def _manifest_path(root: str) -> str:
    return os.path.join(root, "docs-manifest.yaml")


def _manifest_entry(root: str, doc_id: str):
    with open(_manifest_path(root), encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return next((e for e in data["documents"] if e["id"] == doc_id), None)


def _frontmatter_version(root: str, doc_id: str) -> str:
    header = bump_version.docmeta.parse_header(
        _read_bytes(_doc_path(root, doc_id)).decode("utf-8"))
    return str(header.fields["Version"])


def _first_line(data: bytes) -> str:
    """First line of *data*, newline-agnostic (trailing \\r stripped)."""
    line = data.split(b"\n")[0]
    if line.endswith(b"\r"):
        line = line[:-1]
    return line.decode("utf-8")


def _write_crlf(path: str) -> None:
    """Rewrite *path* with CRLF endings (binary; no newline translation)."""
    data = _read_bytes(path).replace(b"\n", b"\r\n")
    with open(path, "wb") as fh:
        fh.write(data)


def _owned_source_files() -> list:
    """Facade plus internal package: every .py owned by bump-version."""
    paths = [os.path.join(TOOLS_DIR, "bump_version.py")]
    lib = os.path.join(TOOLS_DIR, "bump_version_lib")
    if os.path.isdir(lib):
        paths.extend(os.path.join(dirpath, name)
                     for dirpath, _, filenames in os.walk(lib)
                     for name in filenames if name.endswith(".py"))
    return paths


#: Names of the dynamic-import constructs the boundary check bans; built by
#: concatenation so this test file itself carries no banned literal token.
_DYN_NAMES = ("import" + "lib", "__" + "import__", "exe" + "c")


def _module_level_imports(source: str) -> list:
    """(module, via_dynamic_import) for every module-level import node."""
    tree = ast.parse(source)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.extend((alias.name, False) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.append((node.module, False))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in _DYN_NAMES):
            out.append((node.func.id, True))
    return out


class PublicSurface(unittest.TestCase):
    """Contract block «Exported symbols» + «Signatures»."""

    def test_all_exact_public_surface(self):
        self.assertEqual(bump_version.__all__, ["BumpError", "bump_version", "main"])

    def test_bump_error_is_exception_with_message(self):
        self.assertTrue(issubclass(bump_version.BumpError, Exception))
        exc = bump_version.BumpError("some reason")
        self.assertEqual(str(exc), "some reason")

    def test_bump_version_signature(self):
        import inspect
        sig = inspect.signature(bump_version.bump_version)
        self.assertEqual([p.name for p in sig.parameters.values()], ["version", "kind"])

    def test_main_signature_and_return(self):
        import inspect
        sig = inspect.signature(bump_version.main)
        self.assertEqual([p.name for p in sig.parameters.values()], ["argv"])
        self.assertIs(sig.parameters["argv"].default, None)
        rc, _, _ = _run(_copy_corpus(), "--id", "alpha", "--kind", "patch",
                        "--note", "sig probe")
        self.assertIsInstance(rc, int)
        self.assertEqual(rc, 0)

    def test_docmeta_and_gen_manifest_are_module_attributes(self):
        import types
        self.assertIsInstance(bump_version.docmeta, types.ModuleType)
        self.assertIsInstance(bump_version.gen_manifest, types.ModuleType)

    def test_import_time_sys_path_side_effect_preserved(self):
        """Importing bump_version inserts tools/ at the front of sys.path
        (contract side effect), even when the caller never put it there.
        Loads the facade by path with tools/ absent from sys.path (runpy)."""
        code = (
            "import sys, os, runpy\n"
            f"tools = {TOOLS_DIR!r}\n"
            "sys.path[:] = [p for p in sys.path\n"
            "               if os.path.abspath(p or os.curdir) != os.path.abspath(tools)]\n"
            f"runpy.run_path(os.path.join(tools, 'bump_version.py'))\n"
            "print(os.path.abspath(sys.path[0]))\n")
        proc = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True,
            timeout=60, cwd=tempfile.gettempdir())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(os.path.abspath(proc.stdout.strip()),
                         os.path.abspath(TOOLS_DIR))


class BumpArithmetic(unittest.TestCase):
    """Contract block «Input/output types» — pure version arithmetic."""

    def test_patch_minor_major_with_draft_suffix(self):
        self.assertEqual(bump_version.bump_version("0.2.0-draft", "patch"), "0.2.1-draft")
        self.assertEqual(bump_version.bump_version("0.15.1-draft", "minor"), "0.16.0-draft")
        self.assertEqual(bump_version.bump_version("0.9.9-draft", "major"), "1.0.0-draft")

    def test_three_component_result_and_missing_components_zero(self):
        self.assertEqual(bump_version.bump_version("2.0.0", "major"), "3.0.0")
        self.assertEqual(bump_version.bump_version("1", "minor"), "1.1.0")
        self.assertEqual(bump_version.bump_version("1", "patch"), "1.0.1")
        self.assertEqual(bump_version.bump_version("1.5", "major"), "2.0.0")
        self.assertEqual(bump_version.bump_version("1.5", "patch"), "1.5.1")

    def test_invalid_version_raises_bump_error(self):
        for bad in ("1.2.3.4", "x.y", "1.2-", "", "-draft", "1..2"):
            with self.subTest(version=bad):
                with self.assertRaises(bump_version.BumpError):
                    bump_version.bump_version(bad, "patch")

    def test_unknown_kind_raises_bump_error(self):
        for kind in ("hotfix", "PATCH", "", None):
            with self.subTest(kind=kind):
                with self.assertRaises(bump_version.BumpError):
                    bump_version.bump_version("1.0.0", kind)


class HappyPath(unittest.TestCase):
    """Three-artifact write: patch/minor/major end-to-end on fixture docs."""

    def _assert_bumped(self, root, doc_id, new, note):
        data = _read_bytes(_changelog_path(root, doc_id))
        self.assertEqual(_first_line(data), f"<!-- CHANGES v{new}: {note} -->")
        self.assertEqual(_frontmatter_version(root, doc_id), new)
        entry = _manifest_entry(root, doc_id)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["version"], new)
        self.assertEqual(entry["version"], _frontmatter_version(root, doc_id))
        self.assertEqual(gen_manifest.main(["--root", root, "--check"]), 0)

    def test_patch_preserves_draft_suffix(self):
        root = _copy_corpus()
        rc, _, err = _run(root, "--id", "alpha", "--kind", "patch", "--note", "patched it")
        self.assertEqual(rc, 0, err)
        self._assert_bumped(root, "alpha", "0.2.1-draft", "patched it")

    def test_minor_resets_patch_preserves_draft(self):
        root = _copy_corpus()
        rc, _, err = _run(root, "--id", "delta", "--kind", "minor", "--note", "added section")
        self.assertEqual(rc, 0, err)
        self._assert_bumped(root, "delta", "0.16.0-draft", "added section")

    def test_minor_on_partial_version(self):
        root = _copy_corpus()
        rc, _, err = _run(root, "--id", "beta", "--kind", "minor", "--note", "parts -> 0")
        self.assertEqual(rc, 0, err)
        self._assert_bumped(root, "beta", "1.1.0", "parts -> 0")

    def test_major_resets_minor_and_patch(self):
        root = _copy_corpus()
        rc, _, err = _run(root, "--id", "gamma", "--kind", "major", "--note", "rewrite")
        self.assertEqual(rc, 0, err)
        self._assert_bumped(root, "gamma", "3.0.0", "rewrite")

    def test_note_written_verbatim_first_line(self):
        root = _copy_corpus()
        note = "Fixed refs -- see §2.1; kept `<!-- markup -->` verbatim"
        rc, _, err = _run(root, "--id", "alpha", "--kind", "patch", "--note", note)
        self.assertEqual(rc, 0, err)
        lines = _read_bytes(_changelog_path(root, "alpha")).decode("utf-8").splitlines()
        self.assertEqual(lines[0], f"<!-- CHANGES v0.2.1-draft: {note} -->")
        self.assertIn("<!-- CHANGES v0.2.0-draft: initial fixture changelog (alpha). -->",
                      lines)  # previous newest entry shifted down, still present

    def test_only_metadata_version_line_changed(self):
        root = _copy_corpus()
        before = _snapshot(root)
        rc, _, err = _run(root, "--id", "alpha", "--kind", "minor",
                          "--note", "one line only")
        self.assertEqual(rc, 0, err)
        after = _read_bytes(_doc_path(root, "alpha")).decode("utf-8").splitlines()
        old = before["docs/en/alpha/index.md"].decode("utf-8").splitlines()
        self.assertEqual(len(old), len(after))
        diffs = [i for i, (a, b) in enumerate(zip(old, after)) if a != b]
        self.assertEqual(len(diffs), 1)
        self.assertEqual(old[diffs[0]], "Version: 0.2.0-draft")
        self.assertEqual(after[diffs[0]], "Version: 0.3.0-draft")

    def test_comment_line_tolerated_between_h1_and_block(self):
        """D7-a: a complete single-line HTML comment after H1 must not break
        the Version-line locator (docmeta.parse_header block geometry)."""
        root = _copy_corpus()
        doc = _doc_path(root, "alpha")
        lines = _read_bytes(doc).decode("utf-8").splitlines(keepends=True)
        h1 = next(i for i, ln in enumerate(lines) if ln.startswith("# "))
        lines.insert(h1 + 1, "<!-- @id: D-TESTTEST11 | @annotation: injected -->\n")
        with open(doc, "w", encoding="utf-8", newline="") as fh:
            fh.write("".join(lines))
        rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                          "--note", "comment-line tolerance")
        self.assertEqual(rc, 0, err)
        text = _read_bytes(doc).decode("utf-8")
        self.assertIn("Version: 0.2.1-draft", text)
        self.assertIn("<!-- @id: D-TESTTEST11", text)


class NewlinePreservation(unittest.TestCase):
    """CRLF document/changelog keep CRLF (no double translation, no lone LF);
    manifest stays LF."""

    def test_crlf_document_and_changelog_stay_crlf(self):
        root = _copy_corpus()
        for p in (_doc_path(root, "alpha"), _changelog_path(root, "alpha")):
            _write_crlf(p)
        rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                          "--note", "crlf preserved")
        self.assertEqual(rc, 0, err)
        for p in (_doc_path(root, "alpha"), _changelog_path(root, "alpha")):
            data = _read_bytes(p)
            self.assertIn(b"\r\n", data)
            self.assertEqual(data.replace(b"\r\n", b"").count(b"\n"), 0)
        cl = _read_bytes(_changelog_path(root, "alpha"))
        self.assertEqual(
            cl.split(b"\r\n")[0].decode("utf-8"),
            "<!-- CHANGES v0.2.1-draft: crlf preserved -->")
        self.assertEqual(_frontmatter_version(root, "alpha"), "0.2.1-draft")
        self.assertNotIn(b"\r\n", _read_bytes(_manifest_path(root)))

    def test_lf_document_and_changelog_stay_lf(self):
        root = _copy_corpus()
        rc, _, err = _run(root, "--id", "delta", "--kind", "patch",
                          "--note", "lf kept")
        self.assertEqual(rc, 0, err)
        for p in (_doc_path(root, "delta"), _changelog_path(root, "delta")):
            self.assertNotIn(b"\r\n", _read_bytes(p))


class OutputReports(unittest.TestCase):
    """Contract block «Output»: plan lines on stdout, DRY RUN header."""

    def test_dry_run_prints_header_and_plan_lines(self):
        root = _copy_corpus()
        rc, out, err = _run(root, "--id", "alpha", "--kind", "patch",
                            "--note", "dry-run smoke", "--dry-run")
        self.assertEqual(rc, 0, err)
        self.assertIn("DRY RUN — no files will be changed", out)
        self.assertIn("0.2.0-draft -> 0.2.1-draft", out)
        self.assertIn("docs/en/alpha/index.md", out)
        self.assertIn("CHANGELOGS/alpha.changes.md", out)
        self.assertIn("<!-- CHANGES v0.2.1-draft: dry-run smoke -->", out)
        self.assertIn("docs-manifest.yaml", out)

    def test_normal_run_prints_plan_report_without_dry_header(self):
        root = _copy_corpus()
        rc, out, err = _run(root, "--id", "alpha", "--kind", "patch",
                            "--note", "real run")
        self.assertEqual(rc, 0, err)
        self.assertNotIn("DRY RUN", out)
        self.assertIn("0.2.0-draft -> 0.2.1-draft", out)
        self.assertIn("<!-- CHANGES v0.2.1-draft: real run -->", out)


class Refusals(unittest.TestCase):
    """Contract block «Error model»: every refusal path -> rc 2, zero writes."""

    def test_unknown_id_refused(self):
        root = _copy_corpus()
        before = _snapshot(root)
        rc, _, err = _run(root, "--id", "nonexistent", "--kind", "patch",
                          "--note", "nope")
        self.assertEqual(rc, 2)
        self.assertIn("nonexistent", err)
        self.assertEqual(_snapshot(root), before)

    def test_malformed_version_refused(self):
        """Fixture zeta carries Version 1.2.3.4 -> high version-format finding."""
        root = _copy_corpus()
        before = _snapshot(root)
        rc, _, err = _run(root, "--id", "zeta", "--kind", "patch",
                          "--note", "should refuse")
        self.assertEqual(rc, 2)
        self.assertIn("version-format", err)
        self.assertEqual(_snapshot(root), before)

    def test_missing_required_key_refused(self):
        """Broken fixture (no Abstraction) copied in: refusal via the manifest
        build error path; a healthy id refuses too while the corpus is broken."""
        root = _copy_corpus()
        doc_dir = os.path.join(root, "docs", "en", "epsilon")
        os.makedirs(doc_dir)
        shutil.copy(os.path.join(BROKEN, "epsilon_missing_abstraction.md"),
                    os.path.join(doc_dir, "index.md"))
        with open(_changelog_path(root, "epsilon"), "wb") as fh:
            fh.write(b"<!-- CHANGES v0.1.0: seeded. -->\n")
        before = _snapshot(root)
        rc, _, err = _run(root, "--id", "epsilon", "--kind", "minor",
                          "--note", "should refuse")
        self.assertEqual(rc, 2)
        self.assertIn("Abstraction", err)
        self.assertEqual(_snapshot(root), before)
        rc, _, _ = _run(root, "--id", "alpha", "--kind", "patch",
                        "--note", "also refuse")
        self.assertEqual(rc, 2)
        self.assertEqual(_snapshot(root), before)

    def test_deleted_document_refused(self):
        """Document file deleted after manifest generation: the id no longer
        resolves in the corpus walk -> refusal, zero writes."""
        root = _copy_corpus()
        os.remove(_doc_path(root, "alpha"))
        before = _snapshot(root)
        rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                          "--note", "gone")
        self.assertEqual(rc, 2)
        self.assertIn("alpha", err)
        self.assertEqual(_snapshot(root), before)

    def test_unresolved_changelog_path_refused(self):
        root = _copy_corpus()
        os.remove(_changelog_path(root, "alpha"))
        before = _snapshot(root)
        rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                          "--note", "no changelog")
        self.assertEqual(rc, 2)
        self.assertIn("CHANGELOGS/alpha.changes.md", err)
        self.assertEqual(_snapshot(root), before)

    def test_blank_note_rc2_stderr_mentions_flag(self):
        root = _copy_corpus()
        before = _snapshot(root)
        rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                          "--note", "   ")
        self.assertEqual(rc, 2)
        self.assertIn("--note", err)
        self.assertEqual(_snapshot(root), before)

    def test_argparse_missing_note_system_exit_2(self):
        root = _copy_corpus()
        before = _snapshot(root)
        with self.assertRaises(SystemExit) as ctx:
            _run(root, "--id", "alpha", "--kind", "patch")
        self.assertEqual(ctx.exception.code, 2)
        self.assertEqual(_snapshot(root), before)

    def test_argparse_invalid_kind_system_exit_2(self):
        root = _copy_corpus()
        before = _snapshot(root)
        with self.assertRaises(SystemExit) as ctx:
            _run(root, "--id", "alpha", "--kind", "huge", "--note", "x")
        self.assertEqual(ctx.exception.code, 2)
        self.assertEqual(_snapshot(root), before)

    def test_dry_run_refusal_rc2_zero_writes(self):
        root = _copy_corpus()
        before = _snapshot(root)
        rc, _, _ = _run(root, "--id", "zeta", "--kind", "patch",
                        "--note", "x", "--dry-run")
        self.assertEqual(rc, 2)
        self.assertEqual(_snapshot(root), before)


class DryRunZeroWrites(unittest.TestCase):
    """`--dry-run` leaves every file byte- and mtime-identical."""

    def test_dry_run_byte_and_mtime_identical(self):
        root = _copy_corpus()
        targets = [_doc_path(root, "delta"), _changelog_path(root, "delta"),
                   _manifest_path(root)]
        before_bytes = {p: _read_bytes(p) for p in targets}
        before_mtime = {p: os.stat(p).st_mtime_ns for p in targets}
        rc, out, err = _run(root, "--id", "delta", "--kind", "minor",
                            "--note", "dry-run", "--dry-run")
        self.assertEqual(rc, 0, err)
        self.assertIn("DRY RUN — no files will be changed", out)
        for p in targets:
            self.assertEqual(_read_bytes(p), before_bytes[p])
            self.assertEqual(os.stat(p).st_mtime_ns, before_mtime[p])
        self.assertEqual(sorted(_snapshot(root)), sorted(
            {"docs/en/delta/index.md", "CHANGELOGS/delta.changes.md",
             "docs-manifest.yaml", "docs/en/alpha/index.md",
             "docs/en/beta/index.md", "docs/en/gamma/index.md",
             "docs/en/zeta/index.md", "CHANGELOGS/alpha.changes.md",
             "CHANGELOGS/beta.changes.md", "CHANGELOGS/gamma.changes.md",
             "CHANGELOGS/zeta.changes.md"}))


class WriteOrderRollbackAndAtomicity(unittest.TestCase):
    """Contract blocks «Side effects» / «Invariants»: normative write order,
    rollback to originals, temp files removed. Failure is driven through
    public/external seams only (os.replace, the gen_manifest facade)."""

    def _order_witness(self, root):
        """os.replace call order while a successful bump runs on *root*."""
        real_replace = os.replace
        calls = []

        def witness(src, dst):
            calls.append(os.path.basename(dst))
            return real_replace(src, dst)

        with mock.patch("os.replace", side_effect=witness):
            rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                              "--note", "order probe")
        self.assertEqual(rc, 0, err)
        observed = [TARGET_BASENAMES[c] for c in calls if c in TARGET_BASENAMES]
        self.assertEqual(observed, sorted(observed))

    def test_write_order_document_changelog_manifest(self):
        root = _copy_corpus()
        self._order_witness(root)

    def test_rollback_when_changelog_replace_fails(self):
        """os.replace fails on the changelog write (document write already
        landed): all files restored byte-identical, rc 2, no temp leftovers.
        The seam fails exactly once so the rollback write itself can land."""
        root = _copy_corpus()
        before = _snapshot(root)
        real_replace = os.replace
        cl_abs = os.path.normpath(_changelog_path(root, "alpha"))
        state = {"armed": True}

        def failing(src, dst, *a, **kw):
            if state["armed"] and os.path.normpath(dst) == cl_abs:
                state["armed"] = False
                raise OSError("simulated changelog replace failure")
            return real_replace(src, dst, *a, **kw)

        with mock.patch("os.replace", side_effect=failing):
            rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                              "--note", "boom")
        self.assertEqual(rc, 2)
        self.assertIn("rolled back", err)
        self.assertEqual(_snapshot(root), before)
        self.assertEqual(_read_bytes(_doc_path(root, "alpha")),
                         before["docs/en/alpha/index.md"])
        self.assertEqual(_read_bytes(_manifest_path(root)),
                         before["docs-manifest.yaml"])
        leftovers = [name for dirpath, _, names in os.walk(root)
                     for name in names if name.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    def test_rollback_when_manifest_regeneration_fails(self):
        """gen_manifest.generate facade raises during manifest regeneration:
        document and changelog (already written) are restored."""
        root = _copy_corpus()
        before = _snapshot(root)
        with mock.patch("gen_manifest.generate",
                        side_effect=RuntimeError("simulated manifest failure")):
            rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                              "--note", "manifest boom")
        self.assertEqual(rc, 2)
        self.assertIn("rolled back", err)
        self.assertEqual(_snapshot(root), before)

    def test_rollback_when_manifest_write_fails(self):
        """os.replace fails on the manifest write (document + changelog
        already landed): everything restored. Fails exactly once so the
        rollback write itself can land."""
        root = _copy_corpus()
        before = _snapshot(root)
        real_replace = os.replace
        mf_abs = os.path.normpath(_manifest_path(root))
        state = {"armed": True}

        def failing(src, dst, *a, **kw):
            if state["armed"] and os.path.normpath(dst) == mf_abs:
                state["armed"] = False
                raise OSError("simulated manifest write failure")
            return real_replace(src, dst, *a, **kw)

        with mock.patch("os.replace", side_effect=failing):
            rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                              "--note", "mf boom")
        self.assertEqual(rc, 2)
        self.assertIn("rolled back", err)
        self.assertEqual(_snapshot(root), before)

    def test_temp_file_removed_when_replace_fails_on_first_write(self):
        """A failed replace leaves no temp file behind (contract: temp files
        removed on failure)."""
        root = _copy_corpus()
        before = _snapshot(root)
        real_replace = os.replace
        doc_abs = os.path.normpath(_doc_path(root, "alpha"))

        def failing(src, dst, *a, **kw):
            if os.path.normpath(dst) == doc_abs:
                raise OSError("simulated first-write failure")
            return real_replace(src, dst, *a, **kw)

        with mock.patch("os.replace", side_effect=failing):
            rc, _, err = _run(root, "--id", "alpha", "--kind", "patch",
                              "--note", "temp probe")
        self.assertEqual(rc, 2)
        self.assertIn("rolled back", err)
        self.assertEqual(_snapshot(root), before)


class ModuleLayout(unittest.TestCase):
    """Module-layout invariant (the required red cause on pre-change code):
    private package ``tools/bump_version_lib/`` beside a thin facade;
    facade-only imports; no dynamic imports in owned code."""

    def test_internal_package_exists(self):
        lib = os.path.join(TOOLS_DIR, "bump_version_lib")
        self.assertTrue(os.path.isdir(lib),
                        f"missing internal package {lib}")
        inits = os.path.join(lib, "__init__.py")
        self.assertTrue(os.path.isfile(inits), "bump_version_lib/__init__.py missing")

    def test_facade_reexports_via_internal_package(self):
        """The facade is a thin re-export: its public surface is imported
        from ``bump_version_lib`` (contract: internals live in the package)."""
        facade = _read_bytes(os.path.join(TOOLS_DIR, "bump_version.py")).decode("utf-8")
        modules = [m for m, _ in _module_level_imports(facade)]
        self.assertTrue(any(m.startswith("bump_version_lib") for m in modules),
                        "facade does not re-export from bump_version_lib")

    def test_no_internal_lib_imports_in_owned_code(self):
        """Contract dependency edges: docmeta/manifest consumed only through
        their facades — never ``docmeta_lib`` / ``gen_manifest_lib``."""
        banned = ("docmeta_lib", "gen_manifest_lib", "header_geometry_lib")
        for path in _owned_source_files():
            source = _read_bytes(path).decode("utf-8")
            for module, _dynamic in _module_level_imports(source):
                top = module.split(".")[0]
                self.assertNotIn(top, banned,
                                 f"{os.path.basename(path)} imports {module}")

    def test_textops_uses_header_geometry_facade(self):
        """C9: Version-line geometry is delegated to the shared
        ``header_geometry`` facade — never ``header_geometry_lib`` — via
        ``locate_header`` (contract-change C9)."""
        path = os.path.join(TOOLS_DIR, "bump_version_lib", "textops.py")
        source = _read_bytes(path).decode("utf-8")
        modules = [m for m, _ in _module_level_imports(source)]
        self.assertIn("header_geometry", modules,
                      "textops does not import the header_geometry facade")
        self.assertNotIn("header_geometry_lib", modules)
        calls = [node.func.attr for node in ast.walk(ast.parse(source))
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
        self.assertIn("locate_header", calls,
                      "textops does not call header_geometry.locate_header")

    def test_no_dynamic_imports_in_owned_code(self):
        for path in _owned_source_files():
            source = _read_bytes(path).decode("utf-8")
            dynamic = [m for m, d in _module_level_imports(source) if d]
            self.assertEqual(dynamic, [],
                             f"{os.path.basename(path)} uses {dynamic}")

    def test_version_matching_uses_public_docmeta_version_re(self):
        """C10: version matching goes through the public ``docmeta.VERSION_RE``
        in both modules; the transitional ``_VERSION_RE`` alias is gone."""
        for name in ("versioning.py", "plan.py"):
            path = os.path.join(TOOLS_DIR, "bump_version_lib", name)
            source = _read_bytes(path).decode("utf-8")
            self.assertNotIn("_VERSION_RE", source,
                             f"{name} still references the transitional alias")
            self.assertIn("docmeta.VERSION_RE", source,
                          f"{name} does not name the public docmeta.VERSION_RE")
            calls = [node.func for node in ast.walk(ast.parse(source))
                     if isinstance(node, ast.Call)]
            self.assertTrue(any(
                isinstance(f, ast.Attribute) and f.attr == "match"
                and isinstance(f.value, ast.Attribute)
                and f.value.attr == "VERSION_RE"
                and isinstance(f.value.value, ast.Name)
                and f.value.value.id == "docmeta" for f in calls),
                f"{name} does not call docmeta.VERSION_RE.match")

    def test_facade_thin_facade_size(self):
        """Facade stays thin: a re-export surface, not the implementation
        (internal logic lives in the package). Counts physical lines,
        excluding blanks and comment-only lines."""
        source = _read_bytes(os.path.join(TOOLS_DIR, "bump_version.py")).decode("utf-8")
        tree = ast.parse(source)
        docstring_lines = set()
        for node in ast.walk(tree):
            if (isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef,
                                  ast.ClassDef)) and node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)):
                docstring_lines.update(
                    range(node.body[0].lineno,
                          (node.body[0].value.end_lineno or node.body[0].lineno) + 1))
        code_lines = [
            ln for i, ln in enumerate(source.splitlines(), start=1)
            if ln.strip() and not ln.strip().startswith("#")
            and i not in docstring_lines]
        self.assertLess(len(code_lines), 120,
                        "facade looks thick; move internals to bump_version_lib/")


class CliSubprocess(unittest.TestCase):
    """The facade as a real subprocess: exit codes, byte-exact results,
    --dry-run and --help zero writes. Temp dirs only; live repo untouched."""

    FACADE = os.path.join(TOOLS_DIR, "bump_version.py")

    def _invoke(self, root, *argv, expect_ok=True):
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", self.FACADE,
             "--root", root, *argv],
            capture_output=True, text=True, encoding="utf-8", timeout=60)
        if expect_ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc

    def test_subprocess_patch_exit0_byte_exact(self):
        root = _copy_corpus()
        proc = self._invoke(root, "--id", "alpha", "--kind", "patch",
                            "--note", "sub smoke")
        self.assertEqual(_frontmatter_version(root, "alpha"), "0.2.1-draft")
        with open(_changelog_path(root, "alpha"), "rb") as fh:
            self.assertEqual(
                fh.read().split(b"\n")[0].decode("utf-8"),
                "<!-- CHANGES v0.2.1-draft: sub smoke -->")
        self.assertEqual(_manifest_entry(root, "alpha")["version"], "0.2.1-draft")
        self.assertIn("0.2.0-draft -> 0.2.1-draft", proc.stdout)

    def test_subprocess_refusal_exit2_no_writes(self):
        root = _copy_corpus()
        before = _snapshot(root)
        proc = self._invoke(root, "--id", "zeta", "--kind", "patch",
                            "--note", "refuse", expect_ok=False)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(_snapshot(root), before)

    def test_subprocess_dry_run_zero_writes(self):
        root = _copy_corpus()
        before = _snapshot(root)
        proc = self._invoke(root, "--id", "alpha", "--kind", "patch",
                            "--note", "dry", "--dry-run")
        self.assertIn("DRY RUN — no files will be changed", proc.stdout)
        self.assertEqual(_snapshot(root), before)

    def test_subprocess_help_exit0_zero_writes(self):
        root = _copy_corpus()
        before = _snapshot(root)
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", self.FACADE, "--root", root, "--help"],
            capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--dry-run", proc.stdout)
        self.assertEqual(_snapshot(root), before)

    def test_subprocess_missing_args_exit2(self):
        root = _copy_corpus()
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", self.FACADE, "--root", root,
             "--id", "alpha"],
            capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()