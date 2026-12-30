"""Contract tests for the ``manifest`` module (facade ``tools/gen_manifest.py``).

Written from the module contract (``## manifest``) and target task TC2:
PyYAML -> stdlib YAML-subset dumper. Replaces the previous owned test file
(replacement by equivalence; the oracle — golden manifest, old test
expectations, consumer tests — is recorded in the cycle artifacts).

Covers: public surface and constants; ``build_entries`` traversal / entry
shape / errors / duplicates; ``render`` byte-exactness (golden snapshot) and
the built-in stdlib dumper contract (quoting, booleans/null, nesting,
no wrapping, Unicode verbatim, key order, LF-only); ``generate``;
``check`` (0/1/2, no writes); ``write`` (atomicity, idempotence, fail-loud);
``main`` argparse behaviour; the real CLI as a subprocess. Never touches the
live repository or the live ``docs-manifest.yaml`` (only temp roots, plus
one read-only default-root check). Also covers contract-change C1
(2026-12-30): non-UTF-8 / unreadable corpus files and on-disk manifests are
recorded as ``errors`` / ``ERROR`` + return 2, never a traceback, and
contract-change C5 (2026-12-30): typed error model ``ManifestError`` /
``NoDocumentsError`` (``errors`` elements are never plain strings).

PyYAML is used ONLY as an independent consumer oracle (optional import;
dependent tests skip explicitly when absent — coverage is never hidden).
The tool source must stay stdlib-only; that is asserted via AST below.

Run: ``python -m unittest tests.test_gen_manifest -v`` from the repository
root. Deterministic; no network; no real clock.
"""
import ast
import dataclasses
import inspect
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import gen_manifest

try:
    import yaml  # independent consumer oracle only; optional by design
except ImportError:  # pragma: no cover - host-dependent
    yaml = None

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(TESTS_DIR, "fixtures", "gen_manifest")
CORPUS = os.path.join(FIXTURES, "corpus")
DUAL_CORPUS = os.path.join(FIXTURES, "dual-corpus")
GOLDEN = os.path.join(FIXTURES, "golden_manifest.yaml")
TOOLS_DIR = os.path.join(os.path.dirname(TESTS_DIR), "tools")
FACADE = os.path.join(TOOLS_DIR, "gen_manifest.py")
LIB_DIR = os.path.join(TOOLS_DIR, "gen_manifest_lib")


def _owned_sources():
    """All owned .py sources: the facade plus every gen_manifest_lib module."""
    files = [FACADE]
    for name in sorted(os.listdir(LIB_DIR)):
        if name.endswith(".py"):
            files.append(os.path.join(LIB_DIR, name))
    return files


def _write_doc(path, body):
    """Create <path> (parents auto-created) with ``body`` as UTF-8 text."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)


def _mk_root(tmp):
    """Empty temp root with an empty ``docs/`` directory."""
    os.makedirs(os.path.join(tmp, "docs"))
    return tmp


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _dump_body(entries):
    """Render one entry and return the YAML body after preamble + marker."""
    text = gen_manifest.render(entries)
    prefix = gen_manifest.GEN_PREAMBLE + gen_manifest.GEN_MARKER
    assert text.startswith(prefix), "render must start with preamble + marker"
    return text[len(prefix):]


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


EXPECTED_PREAMBLE = (
    "# Documentation Manifest\n"
    "# Single source of truth for project documentation layout.\n"
    "#\n"
    "# Layout: specs under docs/spec/ (English), guides under docs/guide/ "
    "(Russian).\n"
    "# Legacy translations may still exist under docs/en/ during migration;\n"
    "# these are treated as spec-level documents.\n"
    "# Each entry carries a `type` field (spec / guide) derived from its tree.\n"
    "# Schema change v0.2: has_translation changed from bare filename to relative path\n"
    "# to support separated language directories (ru-restructure consensus, 2026-11-10).\n"
    "# Schema change v0.3: entries carry changelog-path when the frontmatter\n"
    "# declares it (fix plan sess-documenter-fixes, 2026-11-14, decision A).\n"
    "# Schema change v0.4: dual-tree layout (docs/spec / docs/guide) with\n"
    "# per-entry `type` field and `spec_refs` on guide entries (M1 spec-guide "
    "redesign).\n"
    "\n"
)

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


# ------------------------------------------------- stdlib-only (AST, red pre-change)

class StdlibOnlySource(unittest.TestCase):
    def test_no_yaml_import_in_owned_source(self):
        # Contract invariant: stdlib-only YAML; no ``import yaml`` /
        # ``from yaml ...`` in the facade or any gen_manifest_lib module.
        self.assertTrue(os.path.isdir(LIB_DIR), f"missing internal package {LIB_DIR}")
        for path in _owned_sources():
            tree = ast.parse(_read(path), filename=path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    modules = [node.module or ""]
                else:
                    continue
                for mod in modules:
                    self.assertNotEqual(
                        mod.split(".")[0], "yaml",
                        f"yaml import found in {path}")

    def test_no_dynamic_import_tokens_in_owned_code(self):
        # Boundary check tokens in executable code (comments/docstrings
        # excluded; the check is AST-based). Tokens are constructed by
        # concatenation so this file itself carries no banned literals.
        for path in _owned_sources():
            code = ast.unparse(ast.parse(_read(path)))
            for token in ("import" + "lib", "__" + "import" + "__", "ex" + "ec("):
                self.assertNotIn(token, code, f"{token} found in {path}")


# ---------------------------------------------------------------- constants

class Constants(unittest.TestCase):
    def test_gen_marker_exact(self):
        self.assertEqual(
            gen_manifest.GEN_MARKER,
            "# GENERATED \u2014 DO NOT EDIT (sole writer: tools/gen_manifest.py; "
            "see documentation-rules \u00a72.2)\n",
        )

    def test_gen_preamble_exact(self):
        p = gen_manifest.GEN_PREAMBLE
        self.assertIsInstance(p, str)
        self.assertEqual(p, EXPECTED_PREAMBLE)
        self.assertEqual(len(p.splitlines()), 14)  # incl. trailing blank separator
        self.assertTrue(p.endswith("\n"))


# ----------------------------------------------------------- public surface

class PublicSurface(unittest.TestCase):
    def test_public_names_callable(self):
        for name in ("GEN_PREAMBLE", "GEN_MARKER", "build_entries", "render",
                     "generate", "check", "write", "main"):
            self.assertTrue(hasattr(gen_manifest, name), name)
        for name in ("build_entries", "render", "generate", "check", "write", "main"):
            self.assertTrue(callable(getattr(gen_manifest, name)), name)

    def test_no_dunder_all(self):
        # Contract: the module has no __all__; the eight names above are the
        # public surface by fact of imports and tests.
        self.assertFalse(hasattr(gen_manifest, "__all__"))

    def test_signatures(self):
        expected = {"build_entries": ["root"], "render": ["entries"],
                    "generate": ["root"], "check": ["root"], "write": ["root"]}
        for name, params in expected.items():
            sig = inspect.signature(getattr(gen_manifest, name))
            self.assertEqual(list(sig.parameters), params, name)
            for p in sig.parameters.values():
                self.assertIs(p.default, inspect.Parameter.empty, name)
        sig = inspect.signature(gen_manifest.main)
        self.assertEqual(list(sig.parameters), ["argv"])
        self.assertIs(sig.parameters["argv"].default, None)

    def test_docmeta_consumed_only_via_facade(self):
        # Dependency edge manifest -> docmeta: no owned module imports
        # docmeta_lib (source-level AST check; prose mentions in docstrings
        # are not imports). The facade imports the docmeta facade name.
        for path in _owned_sources():
            tree = ast.parse(_read(path), filename=path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    modules = [node.module or ""]
                else:
                    continue
                for mod in modules:
                    self.assertFalse(
                        mod.split(".")[:2] == ["docmeta", "lib"]
                        or mod.startswith("docmeta_lib."),
                        f"docmeta_lib import found in {path}")
        self.assertIn("import docmeta", _read(FACADE))

    def test_import_time_sys_path_side_effect(self):
        # Contract side effect: importing gen_manifest puts tools/ at the
        # front of sys.path and the docmeta facade is importable with it.
        self.assertEqual(os.path.dirname(os.path.abspath(gen_manifest.__file__)), TOOLS_DIR)
        self.assertEqual(sys.path[0], TOOLS_DIR)
        import docmeta  # noqa: F401 (importable only thanks to that insert)


# ------------------------------------------------------------------ layout

class ModuleLayout(unittest.TestCase):
    def test_internal_package_exists_beside_facade(self):
        # Contract invariant: the facade stays tools/gen_manifest.py, internal
        # code moves under tools/gen_manifest_lib/ (private package).
        self.assertTrue(os.path.isdir(LIB_DIR), f"missing internal package {LIB_DIR}")
        self.assertTrue(os.path.isfile(os.path.join(LIB_DIR, "__init__.py")))


# ----------------------------------------------------------- build_entries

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
        self.assertIsInstance(err, gen_manifest.ManifestError)
        self.assertEqual(err.kind, "parse")
        self.assertEqual(err.filename, "docs/en/gamma/broken.md")
        self.assertTrue(str(err).startswith("docs/en/gamma/broken.md: "), str(err))
        self.assertIn("id", err.reason)  # reason names the missing required key

    def test_duplicate_type_id_first_wins_no_stderr_filename_in_errors(self):
        root = self.root()
        _write_doc(os.path.join(root, "docs", "en", "one", "index.md"), DOC_ALPHA)
        _write_doc(os.path.join(root, "docs", "en", "two", "index.md"), DOC_ALPHA)
        _write_doc(os.path.join(root, "docs", "guide", "g", "doc.md"), DOC_BETA)
        err = io.StringIO()
        with redirect_stderr(err):
            entries, errors = gen_manifest.build_entries(root)
        # First entry wins: exactly one alpha, at docs/en/one/index.md.
        alphas = [e for e in entries if e["id"] == "alpha"]
        self.assertEqual(len(alphas), 1)
        self.assertEqual(alphas[0]["path"], "docs/en/one/index.md")
        # C8-B: build_entries prints nothing to stderr on a duplicate.
        self.assertEqual(err.getvalue(), "")
        # C5 contract: errors holds exactly one typed ManifestError for the
        # skipped duplicate file; never the bare id.
        self.assertEqual(len(errors), 1)
        dup = errors[0]
        self.assertIsInstance(dup, gen_manifest.ManifestError)
        self.assertEqual(dup.kind, "duplicate")
        self.assertEqual(dup.filename, "docs/en/two/index.md")
        self.assertTrue(str(dup).startswith("docs/en/two/index.md: "), str(dup))
        self.assertNotEqual(dup, "alpha")
        # The reason part (after the filename prefix) names the conflicting id.
        self.assertIn("alpha", str(dup))
        # generate() on the same corpus: (None, errors) with the same entry.
        err = io.StringIO()
        with redirect_stderr(err):
            text, gen_errors = gen_manifest.generate(root)
        self.assertEqual(err.getvalue(), "")  # C8-B: generate prints nothing
        self.assertIsNone(text)
        self.assertEqual(len(gen_errors), 1)
        gen_err = gen_errors[0]
        self.assertIsInstance(gen_err, gen_manifest.ManifestError)
        self.assertEqual(gen_err.kind, "duplicate")
        self.assertEqual(gen_err.filename, "docs/en/two/index.md")
        self.assertTrue(str(gen_err).startswith("docs/en/two/index.md: "),
                        str(gen_err))

    def test_only_md_files_and_slash_separated_rel_paths(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "d", "index.md"), DOC_BETA)
        _write_doc(os.path.join(root, "docs", "en", "d", "notes.txt"), "not a doc\n")
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        self.assertEqual([e["path"] for e in entries], ["docs/en/d/index.md"])
        self.assertNotIn("\\", entries[0]["path"])

    def test_title_falsy_falls_back_to_h1_no_str_coercion(self):
        # Contract-change C3: string schema fields are taken from the parsed
        # docmeta header as-is (no str() coercion in build_entries); an empty
        # frontmatter title still falls back to the H1 text.
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "t", "index.md"),
                   DOC_BETA.replace("Version: 1.0", "title: \"\"\nVersion: 1.0"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        self.assertEqual(entries[0]["title"], "Beta Document")  # H1 fallback
        self.assertEqual(entries[0]["id"], "beta")
        self.assertEqual(entries[0]["version"], "1.0")
        for key in ("id", "title", "version", "status", "abstraction",
                    "changelog-path"):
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


# ------------------------------- contract-change C3: strict schema types

DOC_BAD_ID = """# Bad Id Doc
id: [a, b]
Version: 1.0
Status: active
Abstraction: conceptual
changelog-path: CHANGELOGS/bad.changes.md

## Purpose

Bad-id fixture.
"""

DOC_BAD_STATUS = DOC_BETA.replace("Status: active", "Status: [x]")


class BuildEntriesStrictTypes(TempRootMixin, unittest.TestCase):
    """C3: strict schema types; non-string fields surface as parse errors."""

    def test_list_id_field_skipped_and_recorded_as_parse_error(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "bad", "index.md"),
                   DOC_BAD_ID)
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(entries, [])  # file skipped, no stringified-id entry
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, gen_manifest.ManifestError)
        self.assertEqual(err.kind, "parse")
        self.assertEqual(err.filename, "docs/en/bad/index.md")
        self.assertIn("id", err.reason)  # reason names the field

    def test_list_status_field_skipped_and_recorded_as_parse_error(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "bad", "index.md"),
                   DOC_BAD_STATUS)
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(entries, [])
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, gen_manifest.ManifestError)
        self.assertEqual(err.kind, "parse")
        self.assertEqual(err.filename, "docs/en/bad/index.md")
        self.assertIn("Status", err.reason)

    def test_non_string_title_recorded_and_file_skipped(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "bad", "index.md"),
                   DOC_BETA.replace("Version: 1.0", "title: 123\nVersion: 1.0"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(entries, [])
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, gen_manifest.ManifestError)
        self.assertEqual(err.kind, "parse")
        self.assertEqual(err.filename, "docs/en/bad/index.md")
        self.assertIn("title", err.reason)

    def test_numeric_version_scalars_normalized_to_strings(self):
        root = _mk_root(self.tmp)
        for i, ver in enumerate(("1", "0.1", "1.0")):
            _write_doc(
                os.path.join(root, "docs", "en", f"d{i}", "index.md"),
                DOC_BETA.replace("Version: 1.0", f"Version: {ver}")
                .replace("id: beta", f"id: v{i}"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        self.assertEqual([e["id"] for e in entries], ["v0", "v1", "v2"])
        self.assertEqual([e["version"] for e in entries], ["1", "0.1", "1.0"])
        for e in entries:
            self.assertIsInstance(e["version"], str)


# ---------------------------------------- contract-change C1: read failures

BAD_BYTES = b"# Bad\n\xff\xfe\x00\n"  # undecodable as UTF-8


def _write_bytes(path, data):
    """Create <path> (parents auto-created) with raw ``data`` bytes."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def _faulty_open(target_rel, fail_path):
    """open() delegating wrapper raising PermissionError for one exact path."""
    real_open = open

    def faulty(path, *args, **kwargs):
        if (isinstance(path, str)
                and os.path.normpath(path) == fail_path):
            raise PermissionError("denied")
        return real_open(path, *args, **kwargs)

    faulty.target_rel = target_rel
    return faulty


class ReadFailureEntries(TempRootMixin, unittest.TestCase):
    """C1+C5: unreadable corpus file -> typed ManifestError (kind "read")."""

    def _root_with_bad(self, bad_bytes=BAD_BYTES):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "good", "index.md"),
                   DOC_BETA)
        bad = os.path.join(root, "docs", "en", "bad", "index.md")
        _write_bytes(bad, bad_bytes)
        return root, bad

    def test_non_utf8_file_recorded_and_skipped(self):
        root, _ = self._root_with_bad()
        entries, errors = gen_manifest.build_entries(root)  # no exception
        self.assertEqual([e["id"] for e in entries], ["beta"])
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, gen_manifest.ManifestError)
        self.assertEqual(err.kind, "read")
        self.assertEqual(err.filename, "docs/en/bad/index.md")
        self.assertTrue(str(err).startswith("docs/en/bad/index.md: "), str(err))

    def test_deep_yaml_corpus_file_recorded_no_traceback(self):
        # Integration with CC1-A: deeply nested flow YAML (RecursionError in
        # docmeta) surfaces as a recorded parse error, never a traceback.
        root, _ = self._root_with_bad(
            ("# T\ndeep: " + "[" * 2000 + "\n").encode("utf-8"))
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual([e["id"] for e in entries], ["beta"])
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, gen_manifest.ManifestError)
        self.assertEqual(err.kind, "parse")
        self.assertTrue(str(err).startswith("docs/en/bad/index.md: "), str(err))

    def test_generate_with_non_utf8_file_returns_none_and_errors(self):
        root, _ = self._root_with_bad()
        text, errors = gen_manifest.generate(root)
        self.assertIsNone(text)  # no rendered text
        self.assertTrue(errors)
        for err in errors:
            self.assertIsInstance(err, gen_manifest.ManifestError)
            self.assertTrue(str(err), str(err))

    def test_oserror_corpus_read_recorded_and_skipped(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "good", "index.md"),
                   DOC_BETA)
        _write_doc(os.path.join(root, "docs", "en", "locked", "index.md"),
                   DOC_BETA)  # real, decodable file; access denied below
        rel = "docs/en/locked/index.md"
        fail_path = os.path.normpath(os.path.join(root, *rel.split("/")))
        err = io.StringIO()
        with mock.patch("builtins.open", _faulty_open(rel, fail_path)):
            with redirect_stderr(err):
                entries, errors = gen_manifest.build_entries(root)
        self.assertNotIn("denied", err.getvalue())  # no traceback
        self.assertEqual([e["id"] for e in entries], ["beta"])
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], gen_manifest.ManifestError)
        self.assertEqual(errors[0].kind, "read")
        self.assertEqual(errors[0].filename, rel)
        self.assertTrue(str(errors[0]).startswith(rel + ": "), str(errors[0]))


class ReadFailureCheck(TempRootMixin, unittest.TestCase):
    """C1: non-UTF-8 / unreadable on-disk manifest -> ERROR + return 2."""

    def _clean_root_with_golden(self):
        root = os.path.join(self.tmp, "repo")
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        shutil.copy(GOLDEN, os.path.join(root, "docs-manifest.yaml"))
        return root

    def test_non_utf8_manifest_returns_two_no_writes(self):
        root = self._clean_root_with_golden()
        manifest = os.path.join(root, "docs-manifest.yaml")
        _write_bytes(manifest, b"\xff\xfe\x00\n")
        before = self.snapshot(manifest)
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 2)
        out = err.getvalue()
        self.assertIn("ERROR", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.snapshot(manifest), before)
        self.assertEqual(self.temp_leftovers(root), [])

    def test_unreadable_manifest_returns_two_no_writes(self):
        # A directory in place of the manifest: open() raises OSError on
        # both Windows and Linux.
        root = os.path.join(self.tmp, "repo")
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        os.makedirs(os.path.join(root, "docs-manifest.yaml"))
        before = sorted(os.listdir(root))
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 2)
        out = err.getvalue()
        self.assertIn("ERROR", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(sorted(os.listdir(root)), before)  # no writes
        self.assertEqual(self.temp_leftovers(root), [])


class ReadFailureWrite(TempRootMixin, unittest.TestCase):
    """C1: non-UTF-8 corpus file -> write returns 2, target untouched."""

    def test_non_utf8_corpus_write_returns_two_target_untouched(self):
        root = _mk_root(self.tmp)
        _write_doc(os.path.join(root, "docs", "en", "good", "index.md"),
                   DOC_BETA)
        _write_bytes(os.path.join(root, "docs", "en", "bad", "index.md"),
                     BAD_BYTES)
        target = os.path.join(root, "docs-manifest.yaml")
        sentinel = "PRE-EXISTING SENTINEL\n"
        with open(target, "w", newline="\n") as fh:
            fh.write(sentinel)
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 2)
        out = err.getvalue()
        self.assertIn("ERROR", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.snapshot(target), sentinel.encode("utf-8"))
        self.assertEqual(self.temp_leftovers(root), [])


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

    def test_render_deterministic(self):
        entries = [{"id": "a", "title": "\u2014тест", "spec_refs": [{"id": "x"}]}]
        self.assertEqual(gen_manifest.render(entries), gen_manifest.render(entries))

    def test_render_has_no_empty_list_guard(self):
        text = gen_manifest.render([])
        self.assertTrue(text.startswith(gen_manifest.GEN_PREAMBLE))
        self.assertIn(gen_manifest.GEN_MARKER, text)
        self.assertIsInstance(text, str)


# ------------------------------------------- built-in stdlib YAML-subset dumper

class DumperScalars(unittest.TestCase):
    """Scalar formatting contract of the built-in dumper (no PyYAML needed)."""

    def test_numeric_looking_string_quoted(self):
        body = _dump_body([{"id": "t", "version": "1.0"}])
        self.assertIn("version: '1.0'", body)

    def test_booleans_render_true_false(self):
        # Contract: booleans true/false. PyYAML's plain-scalar resolver
        # force-quotes the key ``off`` (YAML 1.1 bool lookalike) but not
        # ``false``; both spellings are accepted here.
        body = _dump_body([{"id": "t", "flag": True, "off": False}])
        self.assertIn("flag: true", body)
        self.assertRegex(body, r"('off'|off): false")

    def test_none_renders_null(self):
        body = _dump_body([{"id": "t", "note": None}])
        self.assertIn("note: null", body)

    def test_ints_and_floats_canonical(self):
        body = _dump_body([{"id": "t", "n": 42, "f": 2.5}])
        self.assertIn("n: 42", body)
        self.assertIn("f: 2.5", body)

    def test_colon_space_string_quoted(self):
        body = _dump_body([{"id": "t", "note": "a: b"}])
        self.assertIn("note: 'a: b'", body)

    def test_empty_string_quoted(self):
        body = _dump_body([{"id": "t", "note": ""}])
        self.assertRegex(body, r"note: (''|\"\")")

    def test_leading_special_char_quoted(self):
        body = _dump_body([{"id": "t", "hash": "#x", "at": "@x"}])
        for key in ("hash", "at"):
            line = next(l for l in body.splitlines()
                        if l.strip().startswith(f"{key}:"))
            value = line.split(":", 1)[1].strip()
            self.assertTrue(value.startswith(("'", '"')), f"{key}: {value}")

    def test_quote_char_safely_round_trips(self):
        # Quoting style may be plain/single/double; the contract requirement
        # is a SAFE round trip (the value must come back unchanged).
        values = ["it's \"quoted\"", "'single' start", "say \"hi\"", "mix 'a\"b"]
        entry = {"id": "t"}
        entry.update({f"v{i}": v for i, v in enumerate(values)})
        body = _dump_body([entry])
        self.assertNotIn("\r", body)
        if yaml is not None:
            self.assertEqual(yaml.safe_load(body)["documents"][0], entry)

    @unittest.skipIf(yaml is None, "PyYAML oracle unavailable on this host")
    def test_ambiguous_strings_round_trip_as_strings(self):
        # Values that a plain dump would re-resolve (bool/null/float lookalikes)
        # must be quoted so the round trip returns the original string.
        values = ["yes", "no", "on", "off", "null", "~", "1.0", "0x10",
                  "12:30", "2026-12-29", "-x", "*a", "&x", "!x", "%x"]
        entry = {"id": "amb"}
        entry.update({f"v{i}": v for i, v in enumerate(values)})
        body = _dump_body([entry])
        self.assertEqual(yaml.safe_load(body)["documents"][0], entry)


class DumperLayout(unittest.TestCase):
    """Layout contract: block style, indent, order, no wrap, LF, Unicode."""

    def test_lf_only_trailing_newline_no_cr(self):
        text = gen_manifest.render([{"id": "t", "title": "x"}])
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("\n"))

    def test_documents_key_first_then_entry_key_order(self):
        entry = {"id": "t", "path": "p", "title": "T", "version": "1.0",
                 "status": "s", "abstraction": "a", "type": "spec"}
        lines = _dump_body([entry]).splitlines()
        self.assertEqual(lines[0], "documents:")
        self.assertEqual(lines[1], "  - id: t")
        keys = []
        for line in lines[2:]:
            self.assertTrue(line.startswith("    "), line)
            self.assertFalse(line.startswith("     "), line)  # exactly 4 spaces
            keys.append(line.split(":", 1)[0].strip())
        self.assertEqual(keys, ["path", "title", "version", "status",
                                "abstraction", "type"])

    def test_blank_line_between_entries_only(self):
        text = gen_manifest.render([{"id": "a", "title": "A"},
                                    {"id": "b", "title": "B"}])
        self.assertIn("documents:\n  - id: a\n", text)
        self.assertIn("\n\n  - id: b\n", text)

    def test_no_wrapping_of_long_scalars(self):
        long200 = "x" * 250
        long1000 = "y" * 1200
        body = _dump_body([{"id": "t", "title": long200, "note": long1000}])
        for chunk in (long200, long1000):
            hits = [l for l in body.splitlines() if chunk in l]
            self.assertEqual(len(hits), 1, "scalar must stay on a single line")

    def test_unicode_verbatim_cyrillic_and_em_dash(self):
        body = _dump_body([{"id": "t",
                           "title": "Alpha \u2014 \u041f\u0440\u0438\u0432\u0435\u0442, \u043c\u0438\u0440"}])
        self.assertIn("title: Alpha \u2014 \u041f\u0440\u0438\u0432\u0435\u0442, \u043c\u0438\u0440", body)
        self.assertNotIn("\\u", body)

    def test_spec_refs_list_of_mappings_block_layout(self):
        entry = {"id": "g", "title": "G",
                 "spec_refs": [{"id": "x", "version": "1.0"}, {"id": "y"}]}
        lines = _dump_body([entry]).splitlines()
        # indent 2 for entry items; entry keys at 4; nested list items at 6;
        # nested continuation keys at 8.
        self.assertIn("  - id: g", lines)
        self.assertIn("    spec_refs:", lines)
        self.assertIn("      - id: x", lines)
        self.assertIn("        version: '1.0'", lines)
        self.assertIn("      - id: y", lines)

    def test_nested_mapping_block_style(self):
        body = _dump_body([{"id": "t", "meta": {"a": "1", "b": "two"}}])
        lines = body.splitlines()
        self.assertIn("    meta:", lines)
        self.assertIn("      a: '1'", lines)
        self.assertIn("      b: two", lines)

    def test_scalar_list_block_style_indented(self):
        body = _dump_body([{"id": "t", "references": ["beta", "service-contract"]}])
        lines = body.splitlines()
        self.assertIn("    references:", lines)
        self.assertIn("      - beta", lines)
        self.assertIn("      - service-contract", lines)


class DumperValidity(unittest.TestCase):
    """Independent consumer oracle: rendered text is valid, faithful YAML.

    Uses PyYAML only as the oracle (optional; skips explicitly when absent).
    """

    def _entries(self):
        return [
            {"id": "alpha", "path": "docs/en/alpha/index.md",
             "title": "Alpha \u2014 Test Document", "version": "1.0",
             "status": "draft", "abstraction": "protocol", "type": "spec",
             "changelog-path": "CHANGELOGS/alpha.changes.md",
             "references": ["beta", "service-contract"],
             "allow_non_index_paths": True},
            {"id": "guide-a", "path": "docs/guide/a/doc.md",
             "title": "\u0420\u0443\u043a\u043e\u0432\u043e\u0434\u0441\u0442\u0432\u043e",
             "version": "0.8.0", "status": "active",
             "abstraction": "reference", "type": "guide",
             "spec_refs": [{"id": "x-spec", "version": "1.0.0"}],
             "changelog-path": "CHANGELOGS/a.changes.md"},
        ]

    @unittest.skipIf(yaml is None, "PyYAML oracle unavailable on this host")
    def test_render_output_parseable_by_pyyaml(self):
        text = gen_manifest.render(self._entries())
        data = yaml.safe_load(text)  # whole text: comments are YAML comments
        self.assertEqual(list(data), ["documents"])
        self.assertEqual(data["documents"], self._entries())

    @unittest.skipIf(yaml is None, "PyYAML oracle unavailable on this host")
    def test_round_trip_structure_equality(self):
        entries = self._entries()
        body = _dump_body(entries)
        self.assertEqual(yaml.safe_load(body)["documents"], entries)

    @unittest.skipIf(yaml is None, "PyYAML oracle unavailable on this host")
    def test_control_character_string_double_quoted_round_trip(self):
        entry = {"id": "t", "note": "tab\there"}
        body = _dump_body([entry])
        self.assertEqual(yaml.safe_load(body)["documents"][0], entry)


# ---------------------------------------------------------------- generate

class GenerateBehaviour(TempRootMixin, unittest.TestCase):
    def test_empty_corpus_returns_none_and_no_documents(self):
        text, errors = gen_manifest.generate(_mk_root(self.tmp))
        self.assertIsNone(text)
        self.assertEqual(errors, [gen_manifest.NoDocumentsError()])
        self.assertNotIsInstance(errors[0], str)

    def test_errors_prevent_rendering(self):
        root = self.root()
        shutil.copytree(CORPUS, root)  # keeps broken.md
        text, errors = gen_manifest.generate(root)
        self.assertIsNone(text)
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, gen_manifest.ManifestError)
        self.assertEqual(err.kind, "parse")
        self.assertEqual(err.filename, "docs/en/gamma/broken.md")
        self.assertTrue(str(err).startswith("docs/en/gamma/broken.md: "),
                        str(err))

    def test_clean_corpus_returns_rendered_text(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        with open(GOLDEN, "rb") as fh:
            self.assertEqual(text.encode("utf-8"), fh.read())


# ------------------------------------------- contract-change C5: typed errors

class TypedErrorModelC5(TempRootMixin, unittest.TestCase):
    """C5: typed error model on the facade; errors are never plain strings."""

    def _check_root_with_broken(self):
        root = self.root()
        shutil.copytree(CORPUS, root)  # keeps docs/en/gamma/broken.md
        return root

    def test_facade_exposes_typed_error_classes(self):
        for name in ("ManifestError", "NoDocumentsError"):
            obj = getattr(gen_manifest, name)
            self.assertTrue(isinstance(obj, type), name)

    def test_manifest_error_attributes_str_and_keyword_construction(self):
        err = gen_manifest.ManifestError("parse", "a.md", "bad")
        self.assertEqual((err.kind, err.filename, err.reason),
                         ("parse", "a.md", "bad"))
        self.assertEqual(str(err), "a.md: bad")
        kw = gen_manifest.ManifestError(kind="parse", filename="a.md",
                                        reason="bad")
        self.assertEqual(err, kw)

    def test_manifest_error_value_equality_and_inequality(self):
        e1 = gen_manifest.ManifestError("parse", "a.md", "bad")
        e2 = gen_manifest.ManifestError("parse", "a.md", "bad")
        self.assertEqual(e1, e2)
        self.assertNotEqual(
            e1, gen_manifest.ManifestError("read", "a.md", "bad"))
        self.assertNotEqual(
            e1, gen_manifest.ManifestError("parse", "b.md", "bad"))

    def test_manifest_error_frozen(self):
        err = gen_manifest.ManifestError("parse", "a.md", "bad")
        for attr, value in (("kind", "read"), ("filename", "b.md"),
                            ("reason", "worse")):
            with self.assertRaises((AttributeError, dataclasses.FrozenInstanceError)):
                setattr(err, attr, value)

    def test_no_documents_error_shape(self):
        e = gen_manifest.NoDocumentsError()
        self.assertEqual(str(e), "no-documents")
        self.assertEqual(e, gen_manifest.NoDocumentsError())
        with self.assertRaises(AttributeError):
            e.kind = "x"

    def test_build_entries_errors_never_plain_strings(self):
        # Broken document -> one parse ManifestError; non-UTF-8 file -> one
        # read ManifestError; every element is a typed object.
        root = self._check_root_with_broken()
        _write_bytes(os.path.join(root, "docs", "en", "zbad", "index.md"),
                     BAD_BYTES)
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual([e["id"] for e in entries], ["alpha", "beta"])
        self.assertEqual(len(errors), 2)
        for err in errors:
            self.assertNotIsInstance(err, str)
            self.assertIsInstance(err, gen_manifest.ManifestError)
        kinds = {(err.filename, err.kind) for err in errors}
        self.assertIn(("docs/en/gamma/broken.md", "parse"), kinds)
        self.assertIn(("docs/en/zbad/index.md", "read"), kinds)

    def test_check_empty_corpus_dedicated_message_no_traceback(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(_mk_root(self.tmp))
        self.assertEqual(rc, 2)
        out = err.getvalue()
        self.assertIn("ERROR: no documentation root found under", out)
        self.assertIn("docs/spec/", out)
        self.assertIn("docs/guide/", out)
        self.assertIn("docs/en/", out)
        self.assertNotIn("Traceback", out)

    def test_write_empty_corpus_dedicated_message_target_untouched(self):
        root = _mk_root(self.tmp)
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 2)
        out = err.getvalue()
        self.assertIn("ERROR: no documentation root found under", out)
        self.assertFalse(os.path.exists(os.path.join(root, "docs-manifest.yaml")))
        self.assertEqual(self.temp_leftovers(root), [])

    def test_check_corpus_errors_print_str_of_typed_error(self):
        root = self._check_root_with_broken()
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 2)
        text, errors = gen_manifest.generate(root)
        self.assertIsNone(text)
        out = err.getvalue()
        self.assertNotIn("Traceback", out)
        lines = [l for l in out.splitlines() if l.startswith("ERROR ")]
        self.assertEqual(len(lines), len(errors))
        self.assertIn("ERROR " + str(errors[0]), out)

    def test_write_corpus_errors_target_untouched(self):
        root = self._check_root_with_broken()
        target = os.path.join(root, "docs-manifest.yaml")
        sentinel = "PRE-EXISTING SENTINEL\n"
        with open(target, "w", newline="\n") as fh:
            fh.write(sentinel)
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 2)
        out = err.getvalue()
        self.assertIn("ERROR docs/en/gamma/broken.md: ", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.snapshot(target), sentinel.encode("utf-8"))
        self.assertEqual(self.temp_leftovers(root), [])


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


# ------------------------- contract-change C8-B: one ERROR line per duplicate

class DuplicateCheckWriteOneLineC8B(TempRootMixin, unittest.TestCase):
    """C8-B: check/write print exactly one ERROR line for a duplicate."""

    def _dup_root(self):
        root = self.root()
        _write_doc(os.path.join(root, "docs", "en", "one", "index.md"), DOC_ALPHA)
        _write_doc(os.path.join(root, "docs", "en", "two", "index.md"), DOC_ALPHA)
        return root

    def _dup_lines(self, out):
        lines = [l for l in out.splitlines() if "duplicate" in l]
        self.assertEqual(len(lines), 1)  # no extra line from build_entries
        self.assertTrue(lines[0].startswith("ERROR docs/en/two/index.md: "),
                        lines[0])
        return lines

    def test_check_duplicate_one_error_line_return_two(self):
        root = self._dup_root()
        before = sorted(os.listdir(root))
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.check(root)
        self.assertEqual(rc, 2)
        self._dup_lines(err.getvalue())
        self.assertEqual(sorted(os.listdir(root)), before)  # check never writes
        self.assertEqual(self.temp_leftovers(root), [])

    def test_write_duplicate_one_error_line_target_untouched(self):
        root = self._dup_root()
        target = os.path.join(root, "docs-manifest.yaml")
        with open(target, "w", newline="\n") as fh:
            fh.write("PRE-EXISTING SENTINEL\n")
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 2)
        self._dup_lines(err.getvalue())
        self.assertEqual(self.snapshot(target), b"PRE-EXISTING SENTINEL\n")
        self.assertEqual(self.temp_leftovers(root), [])


# ------------------------------- contract-change C7: fsync before os.replace

class WriteFsyncBeforeReplaceC7(TempRootMixin, unittest.TestCase):
    """C7: the temp file is flushed + os.fsync'd before os.replace (temp only)."""

    def _clean_root(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        return root

    def test_success_fsyncs_temp_file_once_before_replace(self):
        root = self._clean_root()
        order, fds = [], []
        real_fsync, real_replace = os.fsync, os.replace

        def rec_fsync(fd):
            order.append("fsync")
            fds.append(fd)
            return real_fsync(fd)

        def rec_replace(src, dst):
            order.append("replace")
            return real_replace(src, dst)

        os.fsync, os.replace = rec_fsync, rec_replace
        try:
            rc = gen_manifest.write(root)
        finally:
            os.fsync, os.replace = real_fsync, real_replace
        self.assertEqual(rc, 0)
        self.assertEqual(self.snapshot(os.path.join(root, "docs-manifest.yaml")),
                         self.snapshot(GOLDEN))
        self.assertEqual(self.temp_leftovers(root), [])
        self.assertEqual(order, ["fsync", "replace"])  # temp file only
        self.assertEqual(len(fds), 1)
        self.assertIsInstance(fds[0], int)

    def test_fsync_failure_propagates_replace_not_reached_target_untouched(self):
        root = self._clean_root()
        target = os.path.join(root, "docs-manifest.yaml")
        sentinel = "PRE-EXISTING SENTINEL\n"
        with open(target, "w", newline="\n") as fh:
            fh.write(sentinel)
        real_fsync, real_replace = os.fsync, os.replace

        def boom(fd):
            raise OSError("simulated fsync failure")

        def rec_replace(src, dst):
            raise AssertionError("os.replace must not be reached on fsync failure")

        os.fsync, os.replace = boom, rec_replace
        try:
            with self.assertRaises(OSError):
                gen_manifest.write(root)
        finally:
            os.fsync, os.replace = real_fsync, real_replace
        self.assertEqual(self.snapshot(target), sentinel.encode("utf-8"))
        self.assertEqual(self.temp_leftovers(root), [])


# ------------------------- contract-change C8-A: temp-file mode normalization

class ModeNormalizingWrite(TempRootMixin, unittest.TestCase):
    """C8-A: ``os.chmod(tmp, mode)`` between fsync and replace; fail-loud."""

    SENTINEL = "PRE-EXISTING SENTINEL\n"

    def _clean_root(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        return root

    def _sentinel(self, root):
        target = os.path.join(root, "docs-manifest.yaml")
        with open(target, "w", newline="\n") as fh:
            fh.write(self.SENTINEL)
        return target

    def _write_ok(self, root):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.write(root)
        self.assertEqual(rc, 0)
        self.assertEqual(self.snapshot(os.path.join(root, "docs-manifest.yaml")),
                         self.snapshot(GOLDEN))
        self.assertEqual(self.temp_leftovers(root), [])

    @staticmethod
    def _rec(rec, name, fn):
        def wrapper(*a, **kw):
            rec["calls"].append((name,) + a)
            return fn(*a, **kw)
        return wrapper

    def _recorder(self, target_path, missing=False):
        """Record stat/chmod/fsync/replace/umask; delegate to the real fns.

        ``missing``: the fake ``os.stat`` raises FileNotFoundError for the
        target path; otherwise it reports ``st_mode = 0o100640`` for it.
        """
        rec = {"calls": [], "state": {"umask": 0o027}}
        real = {n: getattr(os, n) for n in
                ("stat", "chmod", "fsync", "replace", "umask")}

        def rec_stat(path, *a, **kw):
            rec["calls"].append(("stat", path))
            if os.path.normpath(path) == os.path.normpath(target_path):
                if missing:
                    raise FileNotFoundError(path)
                return type("S", (), {"st_mode": 0o100640})()
            return real["stat"](path, *a, **kw)

        def rec_umask(mask):
            rec["calls"].append(("umask", mask))
            prev = rec["state"]["umask"]
            rec["state"]["umask"] = mask
            return prev

        os.stat, os.umask = rec_stat, rec_umask
        for name in ("chmod", "fsync", "replace"):
            setattr(os, name, self._rec(rec, name, real[name]))
        return rec, real

    def _restore(self, real):
        for n, fn in real.items():
            setattr(os, n, fn)

    def _chmod_once(self, rec):
        chmods = [a for a in rec["calls"] if a[0] == "chmod"]
        self.assertEqual(len(chmods), 1)
        self.assertTrue(os.path.basename(chmods[0][1]).startswith(".docs-manifest."))
        return chmods[0][2]

    def _order(self, rec):
        return [a[0] for a in rec["calls"]
                if a[0] in ("fsync", "chmod", "replace")]

    def _failure(self, root, target, patches):
        """OSError propagates, temp removed, target untouched/absent."""
        real = {n: getattr(os, n) for n in patches}
        for n, fn in patches.items():
            setattr(os, n, fn)
        try:
            with self.assertRaises(OSError):
                gen_manifest.write(root)
        finally:
            self._restore(real)
        if target is None:
            self.assertFalse(os.path.exists(os.path.join(root, "docs-manifest.yaml")))
        else:
            self.assertEqual(self.snapshot(target), self.SENTINEL.encode("utf-8"))
        self.assertEqual(self.temp_leftovers(root), [])

    def test_existing_target_keeps_target_mode_fsync_chmod_replace_order(self):
        root = self._clean_root()
        target = self._sentinel(root)
        rec, real = self._recorder(target)
        try:
            self._write_ok(root)
        finally:
            self._restore(real)
        self.assertIn(("stat", target), rec["calls"])
        self.assertEqual(self._chmod_once(rec), 0o100640 & 0o7777)
        self.assertEqual(self._order(rec), ["fsync", "chmod", "replace"])

    def test_absent_target_uses_umask_default_and_restores_it(self):
        root = self._clean_root()
        rec, real = self._recorder(os.path.join(root, "docs-manifest.yaml"),
                                   missing=True)
        try:
            self._write_ok(root)
        finally:
            self._restore(real)
        umasks = [a for a in rec["calls"] if a[0] == "umask"]
        self.assertEqual(umasks, [("umask", 0), ("umask", 0o027)])
        self.assertEqual(rec["state"]["umask"], 0o027)
        self.assertEqual(self._chmod_once(rec), 0o666 & ~0o027)
        self.assertEqual(self._order(rec), ["fsync", "chmod", "replace"])

    def test_stat_failure_propagates_chmod_replace_not_called(self):
        root = self._clean_root()
        target = self._sentinel(root)
        real_stat = os.stat

        def boom_stat(path, *a, **kw):
            if os.path.normpath(path) == target:
                raise OSError("simulated stat failure")
            return real_stat(path, *a, **kw)

        def never(*a, **kw):
            raise AssertionError("chmod/replace must not be reached")

        self._failure(root, target,
                      {"stat": boom_stat, "chmod": never, "replace": never})

    def test_chmod_failure_propagates_replace_not_called_target_untouched(self):
        root = self._clean_root()
        target = self._sentinel(root)

        def boom_chmod(path, mode):
            raise OSError("simulated chmod failure")

        def never(src, dst):
            raise AssertionError("replace must not be reached")

        self._failure(root, target, {"chmod": boom_chmod, "replace": never})

    def test_umask_failure_propagates_chmod_replace_not_called_target_absent(self):
        root = self._clean_root()

        def boom_umask(mask):
            raise OSError("simulated umask failure")

        def never(*a, **kw):
            raise AssertionError("chmod/replace must not be reached")

        self._failure(root, None,
                      {"umask": boom_umask, "chmod": never, "replace": never})


# -------------------------------------------------------------------- main

class MainBehaviour(TempRootMixin, unittest.TestCase):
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

    # ---- contract-change C1: unreadable input exits 2 with ERROR ----

    def _root_with_bad_corpus(self):
        root = self.root()
        _write_doc(os.path.join(root, "docs", "en", "good", "index.md"),
                   DOC_BETA)
        _write_bytes(os.path.join(root, "docs", "en", "bad", "index.md"),
                     BAD_BYTES)
        return root

    def test_check_non_utf8_corpus_exit_2_error_no_traceback(self):
        root = self._root_with_bad_corpus()
        proc = self.run_cli("--root", root, "--check")
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("ERROR", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_write_non_utf8_corpus_exit_2_target_untouched(self):
        root = self._root_with_bad_corpus()
        target = os.path.join(root, "docs-manifest.yaml")
        sentinel = "PRE-EXISTING SENTINEL\n"
        with open(target, "w", newline="\n") as fh:
            fh.write(sentinel)
        proc = self.run_cli("--root", root, "--write")
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("ERROR", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(self.snapshot(target), sentinel.encode("utf-8"))
        self.assertEqual(self.temp_leftovers(root), [])

    def test_check_non_utf8_manifest_exit_2_error_no_traceback(self):
        root = self.root()
        shutil.copytree(CORPUS, root)
        os.remove(os.path.join(root, "docs", "en", "gamma", "broken.md"))
        _write_bytes(os.path.join(root, "docs-manifest.yaml"),
                     b"\xff\xfe\x00\n")
        proc = self.run_cli("--root", root, "--check")
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("ERROR", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()