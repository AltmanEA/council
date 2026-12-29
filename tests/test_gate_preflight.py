#!/usr/bin/env python3
"""test_gate_preflight.py — contract tests for the check-gate-preflight module.

Written from the module contract (## check-gate-preflight) and target task T10.
Unittest only; deterministic; temp dirs only; no network; no real-clock
dependence. Layout import: ``tools/`` on ``sys.path``, top-level
``import check_gate_preflight`` — works on the PRE-CHANGE monolith (collection
never errors). Module-layout invariants are REQUIRED RED on the monolith and
pass after the rewrite; behaviour tests pin the preserved contract on both.
Banned-token names are built by concatenation so this file never carries a
literal occurrence.
"""
import ast
import inspect
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import check_gate_preflight

HERE = os.path.dirname(os.path.abspath(__file__))
FACADE = os.path.join(os.path.dirname(HERE), "tools", "check_gate_preflight.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "check_gate_preflight_lib")

#: Banned dynamic-loading tokens, built by concatenation (never literal).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]

#: Public surface per the contract (no __all__; the rest is private).
PUBLIC = ["parse_args", "is_v1_exempt", "check_engine_tree",
          "check_gate_preflight", "main"]


def _t(tok):
    """Backticked link token as it appears in engine markdown."""
    return chr(96) + tok + chr(96)


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _cli(*argv, cwd=None):
    return subprocess.run([sys.executable, FACADE, *argv],
                          capture_output=True, text=True, cwd=cwd)


def _make_engine(tmpdir, tag, files, root_files=None):
    """Create <tmpdir>/.engine/pin with a DIST-SOURCE tag and flat .md files.

    ``tag`` None → no DIST-SOURCE; ``root_files`` maps root-relative slash
    paths (spec refs) → content under tmpdir. Returns (engine_dir, root)."""
    engine_dir = os.path.join(tmpdir, ".engine", "pin")
    os.makedirs(engine_dir)
    for rel, content in (root_files or {}).items():
        p = os.path.join(tmpdir, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(content)
    if tag is not None:
        with open(os.path.join(engine_dir, "DIST-SOURCE"), "w",
                  encoding="utf-8") as fh:
            fh.write("tag=%s\ncommit=deadbeefdeadbeef\n" % tag)
    for fname, content in files.items():
        with open(os.path.join(engine_dir, fname), "w", encoding="utf-8") as fh:
            fh.write(content)
    return engine_dir, tmpdir


def _params(fn):
    return [p.name for p in inspect.signature(fn).parameters.values()]


# 1. Module layout (REQUIRED RED on the pre-change monolith)


class ModuleLayout(unittest.TestCase):
    def test_private_package_exists_beside_facade(self):
        self.assertTrue(os.path.isdir(LIB_DIR), "private package missing")
        self.assertTrue(os.path.isfile(os.path.join(LIB_DIR, "__init__.py")))

    def test_facade_has_no_top_level_definitions(self):
        for node in ast.parse(_read(FACADE)).body:
            self.assertNotIsInstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                "facade must be a thin re-export module: line %s"
                % getattr(node, "lineno", "?"))

    def test_facade_has_no_all_attribute(self):
        self.assertFalse(hasattr(check_gate_preflight, "__all__"))

    def test_module_file_is_facade(self):
        self.assertEqual(os.path.abspath(check_gate_preflight.__file__),
                         os.path.abspath(FACADE))

    def test_lib_modules_import_only_stdlib_and_own_package(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("pre-change: lib package not yet created")
        def _mods(name):
            tree = ast.parse(_read(os.path.join(LIB_DIR, name)))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        yield a.name
                elif isinstance(node, ast.ImportFrom) and node.module:
                    yield node.module  # relative imports stay in-package
        for name in sorted(n for n in os.listdir(LIB_DIR) if n.endswith(".py")):
            for mod in _mods(name):
                top = mod.split(".")[0]
                self.assertTrue(top == "check_gate_preflight_lib"
                                or top in sys.stdlib_module_names,
                                f"{name}: import {mod!r} off-limits")

    def test_no_banned_tokens_in_owned_py(self):
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED) + r")\b")
        self.assertIsNone(pattern.search(_read(os.path.abspath(__file__))),
                          "test: banned token")
        if not os.path.isdir(LIB_DIR):
            self.skipTest("owned-file scan (facade + lib) applies post-change")
        sources = {"facade": _read(FACADE)}
        sources.update({"lib:" + n: _read(os.path.join(LIB_DIR, n))
                        for n in sorted(os.listdir(LIB_DIR))
                        if n.endswith(".py")})
        for label, src in sources.items():
            self.assertIsNone(pattern.search(src), f"{label}: banned token")

    def test_functions_and_files_within_size_limits(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("pre-change: lib package not yet created")
        paths = [FACADE] + [os.path.join(LIB_DIR, n)
                            for n in sorted(os.listdir(LIB_DIR))
                            if n.endswith(".py")]

        def size(src, start, end):
            return sum(1 for ln in src.splitlines()[start - 1:end]
                       if ln.strip() and not ln.strip().startswith("#"))

        for path in paths:
            src = _read(path)
            tree = ast.parse(src)
            self.assertLessEqual(size(src, 1, len(src.splitlines())), 300, path)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # docstring lines excluded: skip the leading string expr
                    body = node.body
                    if isinstance(body[0], ast.Expr) and isinstance(
                            body[0].value, ast.Constant):
                        body = body[1:]
                    start = body[0].lineno if body else node.lineno
                    self.assertLessEqual(
                        size(src, start, node.end_lineno), 30,
                        f"{path}: function {node.name} exceeds 30 code lines")


# 2. Public surface, signatures, argparse surface


class PublicSurface(unittest.TestCase):
    def test_public_names_present_and_callable(self):
        for name in PUBLIC:
            self.assertTrue(callable(getattr(check_gate_preflight, name)), name)

    def test_signature_params(self):
        self.assertEqual(_params(check_gate_preflight.parse_args), [])
        self.assertEqual(_params(check_gate_preflight.is_v1_exempt), ["tag"])
        self.assertEqual(_params(check_gate_preflight.check_engine_tree),
                         ["engine_dir", "root"])
        self.assertEqual(_params(check_gate_preflight.check_gate_preflight),
                         ["engine_dir", "root"])
        self.assertEqual(_params(check_gate_preflight.main), [])

    def test_parse_args_defaults(self):
        argv = sys.argv
        sys.argv = ["check_gate_preflight"]
        try:
            args = check_gate_preflight.parse_args()
        finally:
            sys.argv = argv
        self.assertIsNone(args.engine_dir)
        self.assertIsNone(args.root)

    def test_help_zero_usage_errors_two(self):
        proc = _cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("usage:", proc.stdout)
        for argv in (("--no-such-flag",), ("extra",)):
            proc = _cli(*argv)
            self.assertEqual(proc.returncode, 2, argv)
            self.assertIn("usage:", proc.stderr)


# 3. is_v1_exempt (pure)


class IsV1Exempt(unittest.TestCase):
    def test_exempt_tags(self):
        for tag in ("origin/master", "origin/anything", "v1-latest",
                    "v1-stable", "v2-pre-dev"):
            self.assertTrue(check_gate_preflight.is_v1_exempt(tag), tag)

    def test_non_exempt_tags(self):
        for tag in ("draft-freeze-1", "v4.0.1", "", None):
            self.assertFalse(check_gate_preflight.is_v1_exempt(tag), repr(tag))


# 4. check_engine_tree (direct calls, temp trees)


class CheckEngineTree(unittest.TestCase):
    def test_clean_sibling_ref_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "# Engine\n\nSee %s.\n" % _t("other.md")})
            self.assertEqual(
                check_gate_preflight.check_engine_tree(engine, root), [])

    def test_forbidden_forms_sorted_files_dedup(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"b.md": "x %s and %s\n" % (_t("draft/y.md"), _t("draft/y.md")),
                 "a.md": "x %s\n" % _t("../docs/x/index.md")})
            rel = lambda n: os.path.relpath(os.path.join(engine, n), root)
            self.assertEqual(
                check_gate_preflight.check_engine_tree(engine, root),
                [f"{rel('a.md')}: ../docs/x/index.md",
                 f"{rel('b.md')}: draft/y.md"])

    def test_spec_refs_present_clean_missing_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "See %s.\n" % _t("docs/spec/g/index.md")},
                {"docs/spec/g/index.md": "# g\n"})
            self.assertEqual(
                check_gate_preflight.check_engine_tree(engine, root), [])
            os.remove(os.path.join(root, "docs", "spec", "g", "index.md"))
            rel = os.path.relpath(os.path.join(engine, "index.md"), root)
            self.assertEqual(
                check_gate_preflight.check_engine_tree(engine, root),
                [f"{rel}: docs/spec/g/index.md (missing under repo root)"])

    def test_scan_guards_nested_utf8_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(tmp, "draft-freeze-1", {})
            os.makedirs(os.path.join(engine, "sub"))
            with open(os.path.join(engine, "sub", "bad.md"), "w",
                      encoding="utf-8") as fh:
                fh.write(_t("../docs/x.md") + "\n")  # nested: not scanned
            with open(os.path.join(engine, "bad.md"), "wb") as fh:
                fh.write(b"\xff\xfe " + _t("../docs/x.md").encode() + b"\n")
            self.assertEqual(
                check_gate_preflight.check_engine_tree(engine, root), [])
            self.assertEqual(check_gate_preflight.check_engine_tree(
                os.path.join(tmp, "ghost"), tmp), [])


# 5. check_gate_preflight (direct calls, verdict tuples)


class CheckGatePreflightDirect(unittest.TestCase):
    def test_missing_verdict_falsy_and_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            want = ("MISSING", "no engine dir — run gen_engine.sh first", 1)
            for engine in (None, "", os.path.join(tmp, "ghost")):
                self.assertEqual(
                    check_gate_preflight.check_gate_preflight(engine, tmp),
                    want, repr(engine))

    def test_exempt_verdicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, tag in enumerate(("origin/master", "v1-latest")):
                engine, root = _make_engine(
                    os.path.join(tmp, "t%d" % i), tag,
                    {"index.md": _t("../docs/x.md") + "\n"})
                self.assertEqual(
                    check_gate_preflight.check_gate_preflight(engine, root),
                    ("SKIPPED", "v1 exempt (tag=%s)" % tag, 0))

    def test_broken_and_ok_verdict_tuples(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "x %s\n" % _t("../docs/x.md")})
            rel = os.path.relpath(os.path.join(engine, "index.md"), root)
            self.assertEqual(
                check_gate_preflight.check_gate_preflight(engine, root),
                ("BROKEN", "1 | %s: ../docs/x.md" % rel, 1))
            with open(os.path.join(engine, "index.md"), "w",
                      encoding="utf-8") as fh:
                fh.write("# Clean\n")
            self.assertEqual(
                check_gate_preflight.check_gate_preflight(engine, root),
                ("OK", "", 0))

    def test_broken_detail_caps_at_five_count_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = "".join(_t("draft/f%d.md" % i) + "\n" for i in range(7))
            engine, root = _make_engine(tmp, "draft-freeze-1",
                                        {"index.md": text})
            rel = os.path.relpath(os.path.join(engine, "index.md"), root)
            first5 = "; ".join("%s: draft/f%d.md" % (rel, i) for i in range(5))
            self.assertEqual(
                check_gate_preflight.check_gate_preflight(engine, root),
                ("BROKEN", "7 | " + first5, 1))

    def test_falsy_root_uses_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, _ = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "See %s.\n" % _t("docs/spec/g/index.md")},
                {"docs/spec/g/index.md": "# g\n"})
            cwd = os.getcwd()
            try:
                os.chdir(tmp)  # root None → cwd resolves the spec ref
                self.assertEqual(
                    check_gate_preflight.check_gate_preflight(engine, None),
                    ("OK", "", 0))
            finally:
                os.chdir(cwd)


# 6. CLI as a real subprocess (verdict lines, exit codes)

#: (name, tag, engine files, root files, want exit code, want stdout parts)
CLI_CASES = [
    ("clean-sibling", "draft-freeze-1",
     {"index.md": "See %s.\n" % _t("other.md")}, {},
     0, ["preflight-links: OK"]),
    ("forbidden-docs", "draft-freeze-1",
     {"index.md": "See %s.\n" % _t("../docs/protocol-core/index.md")}, {},
     1, ["preflight-links: BROKEN 1", "../docs/protocol-core/index.md"]),
    ("forbidden-draft", "draft-freeze-1",
     {"index.md": "See %s.\n" % _t("draft/session-brief.md")}, {},
     1, ["preflight-links: BROKEN 1", "draft/session-brief.md"]),
    ("origin-master-exempt", "origin/master",
     {"index.md": _t("../docs/x.md") + "\n"}, {},
     0, ["preflight-links: SKIPPED", "v1 exempt"]),
    ("v1-latest-alias", "v1-latest",
     {"index.md": _t("../docs/glossary/index.md") + "\n"}, {},
     0, ["preflight-links: SKIPPED"]),
    ("draft-pinned-scanned", "draft-freeze-1",
     {"a.md": _t("../docs/x/index.md") + "\n",
      "b.md": _t("draft/y.md") + "\n"}, {},
     1, ["preflight-links: BROKEN"]),
    ("multi-broken-count", "draft-freeze-1",
     {"index.md": " ".join(_t(tok) for tok in
                           ("../docs/a/index.md", "../docs/b/index.md",
                            "draft/c.md")) + "\n"}, {},
     1, ["preflight-links: BROKEN 3"]),
    ("clean-mixed-content", "draft-freeze-1",
     {"index.md": "See %s and %s.\n" % (_t("other-engine.md"),
                                        _t("docs/spec/pc/index.md"))},
     {"docs/spec/pc/index.md": "# spec\n"},
     0, ["preflight-links: OK"]),
    ("unresolvable-spec-ref", "draft-freeze-1",
     {"index.md": "See %s.\n" % _t("docs/spec/ghost/index.md")}, {},
     1, ["preflight-links: BROKEN 1"]),
    ("no-dist-source-not-exempt", None,
     {"index.md": _t("../docs/ghost/index.md") + "\n"}, {},
     1, ["preflight-links: BROKEN"]),
]


class CliSubprocess(unittest.TestCase):
    def test_verdict_table(self):
        for name, tag, files, root_files, want_rc, wants in CLI_CASES:
            with tempfile.TemporaryDirectory() as tmp:
                engine, root = _make_engine(tmp, tag, files, root_files)
                proc = _cli("--engine-dir", engine, "--root", root)
                self.assertEqual(proc.returncode, want_rc, name)
                for want in wants:
                    self.assertIn(want, proc.stdout, name)
                if want_rc == 0 and "OK" in proc.stdout:
                    self.assertEqual(proc.stdout.strip(),
                                     "preflight-links: OK", name)

    def test_absent_and_no_arg_engine_dir_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = _cli("--engine-dir", os.path.join(tmp, ".engine", "ghost"))
            self.assertEqual(proc.returncode, 1,
                             "absent engine must not read as clean")
            self.assertIn("preflight-links: MISSING", proc.stdout)
            proc = _cli(cwd=tmp)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("preflight-links: MISSING", proc.stdout)

    def test_broken_output_contains_fix_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": _t("../docs/x.md") + "\n"})
            proc = _cli("--engine-dir", engine, "--root", root)
            self.assertEqual(proc.returncode, 1)
            self.assertIn(
                "rewrite to sibling/spec form, regenerate via gen_engine.sh, "
                "re-run", proc.stdout)


# 7. Read-only invariant


class ReadOnly(unittest.TestCase):
    @staticmethod
    def _snapshot(d):
        out = {}
        for dp, _dirs, names in os.walk(d):
            for n in sorted(names):
                p = os.path.join(dp, n)
                with open(p, "rb") as fh:
                    out[os.path.relpath(p, d)] = fh.read()
        return out

    def test_cli_and_direct_calls_write_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _make_engine(
                tmp, "draft-freeze-1",
                {"index.md": "See %s and %s.\n"
                 % (_t("other.md"), _t("../docs/x.md"))})
            before = self._snapshot(root)
            proc = _cli("--engine-dir", engine, "--root", root)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            check_gate_preflight.check_gate_preflight(engine, root)
            self.assertEqual(self._snapshot(root), before)


if __name__ == "__main__":
    unittest.main()