#!/usr/bin/env python3
"""test_prune_engines.py — contract tests for the prune-engines module.

Written from the module contract (## prune-engines) and target task T12.
Unittest only; deterministic; temp dirs only; no network; no real-clock
dependence. Layout import: ``tools/`` on ``sys.path``, top-level
``import prune_engines`` — works on the PRE-CHANGE monolith (collection
never errors). Module-layout invariants are REQUIRED RED on the monolith
(lib package absent, facade monolithic, oversized functions) and pass
after the rewrite; behaviour tests pin the preserved contract on both.
Banned-token names are built by concatenation (never literal).
"""
import ast
import datetime
import inspect
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import prune_engines as pe  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FACADE = os.path.join(os.path.dirname(HERE), "tools", "prune_engines.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "prune_engines_lib")

#: Public surface per the contract (no __all__; the rest is private).
PUBLIC = ["parse_args", "find_dist_source", "parse_generated_ts",
          "has_git_tag", "utc_now_iso", "main"]

#: Banned dynamic-import tokens, built by concatenation (never literal).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]

_TS = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z"


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _params(fn):
    return [p.name for p in inspect.signature(fn).parameters.values()]


def _code_lines(src, node):
    """Physical lines in node range minus blank, comment-only, docstring."""
    lines = src.splitlines()
    start = 1 if isinstance(node, ast.Module) else node.lineno
    end = len(lines) if isinstance(node, ast.Module) else node.end_lineno
    body = lines[start - 1:end]
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.Expr) and isinstance(child.value, ast.Constant) \
                and isinstance(child.value.value, str):
            base = child.value.lineno - start
            for k in range(base, base + child.value.end_lineno
                           - child.value.lineno + 1):
                body[k] = ""
            break
    return sum(1 for ln in body if ln.strip()
               and not ln.strip().startswith("#"))


def _cli(*argv):
    return subprocess.run([sys.executable, FACADE, *argv],
                          capture_output=True, text=True)


# ---------------------------------------------------------------------------
# 1. Module layout (REQUIRED RED on the pre-change monolith)
# ---------------------------------------------------------------------------


class ModuleLayout(unittest.TestCase):
    def test_private_package_exists_beside_facade(self):
        self.assertTrue(os.path.isdir(LIB_DIR), "private package missing")
        self.assertTrue(os.path.isfile(os.path.join(LIB_DIR, "__init__.py")))

    def test_facade_is_thin_reexport_module(self):
        for node in ast.parse(_read(FACADE)).body:
            self.assertNotIsInstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                "facade must be a thin re-export module: line %s"
                % getattr(node, "lineno", "?"))

    def test_facade_has_no_all_attribute(self):
        self.assertFalse(hasattr(pe, "__all__"))

    def test_module_file_is_facade(self):
        self.assertEqual(os.path.abspath(pe.__file__), os.path.abspath(FACADE))

    def test_lib_modules_import_only_stdlib_and_own_package(self):
        self.assertTrue(os.path.isdir(LIB_DIR),
                        "pre-change: lib package not yet created")
        for name in sorted(n for n in os.listdir(LIB_DIR)
                           if n.endswith(".py")):
            tree = ast.parse(_read(os.path.join(LIB_DIR, name)))
            for node in ast.walk(tree):
                mods = ([a.name for a in node.names]
                        if isinstance(node, ast.Import) else
                        [node.module or ""]
                        if isinstance(node, ast.ImportFrom) else [])
                for mod in mods:
                    top = mod.split(".")[0]
                    self.assertTrue(
                        top == "prune_engines_lib"
                        or top in sys.stdlib_module_names,
                        "%s: import %r off-limits" % (name, mod))

    def test_no_banned_tokens_in_owned_py(self):
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED) + r")\b")
        self.assertIsNone(pattern.search(_read(os.path.abspath(__file__))),
                          "test: banned token")
        sources = {"facade": _read(FACADE)}
        if os.path.isdir(LIB_DIR):
            sources.update({"lib:" + n: _read(os.path.join(LIB_DIR, n))
                            for n in sorted(os.listdir(LIB_DIR))
                            if n.endswith(".py")})
        for label, src in sources.items():
            self.assertIsNone(pattern.search(src), "%s: banned token" % label)

    def test_functions_and_files_within_size_limits(self):
        paths = [FACADE]
        if os.path.isdir(LIB_DIR):
            paths += [os.path.join(LIB_DIR, n)
                      for n in sorted(os.listdir(LIB_DIR))
                      if n.endswith(".py")]
        for path in paths:
            src = _read(path)
            tree = ast.parse(src)
            self.assertLessEqual(_code_lines(src, tree), 300, path)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.assertLessEqual(
                        _code_lines(src, node), 30,
                        "%s: function %s exceeds 30 code lines"
                        % (path, node.name))


# ---------------------------------------------------------------------------
# 2. Public surface and signatures
# ---------------------------------------------------------------------------


class PublicSurface(unittest.TestCase):
    def test_public_names_present_and_callable(self):
        for name in PUBLIC:
            self.assertTrue(callable(getattr(pe, name)), name)

    def test_signature_params(self):
        self.assertEqual(_params(pe.parse_args), [])
        self.assertEqual(_params(pe.find_dist_source), ["engine_dir"])
        self.assertEqual(_params(pe.parse_generated_ts), ["ds"])
        self.assertEqual(_params(pe.has_git_tag), ["root", "name"])
        self.assertEqual(_params(pe.utc_now_iso), [])
        self.assertEqual(_params(pe.main), [])


# ---------------------------------------------------------------------------
# 3. Pure helpers: find_dist_source, parse_generated_ts, utc_now_iso
# ---------------------------------------------------------------------------


class FindDistSource(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pe-ds.")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _write(self, engine, content):
        os.makedirs(engine, exist_ok=True)
        with open(os.path.join(engine, "DIST-SOURCE"), "w",
                  encoding="utf-8") as fh:
            fh.write(content)
        return engine

    def test_parse_none_paths(self):
        d = self._write(os.path.join(self.tmp, "e"),
                        "  tag = v4.0.1 \ncommit=abc1234=extra\n"
                        "broken line without equals\n")
        self.assertEqual(pe.find_dist_source(d),
                         {"tag": "v4.0.1", "commit": "abc1234=extra"})
        # absent / empty / OSError (dir or non-file path) → None
        self.assertIsNone(pe.find_dist_source(os.path.join(self.tmp, "ghost")))
        empty = self._write(os.path.join(self.tmp, "empty"), "")
        self.assertIsNone(pe.find_dist_source(empty))
        self.assertIsNone(pe.find_dist_source(self.tmp))
        fpath = os.path.join(self.tmp, "plain.txt")
        with open(fpath, "w", encoding="utf-8") as fh:
            fh.write("x\n")
        self.assertIsNone(pe.find_dist_source(fpath))


class ParseGeneratedTs(unittest.TestCase):
    def test_valid_and_none_paths(self):
        got = pe.parse_generated_ts({"generated": "2026-12-01T12:34:56Z"})
        self.assertEqual(got, datetime.datetime(
            2026, 12, 1, 12, 34, 56, tzinfo=datetime.timezone.utc))
        self.assertIsNotNone(got.tzinfo)
        for ds in ({}, {"generated": ""}, {"generated": "garbage"},
                   {"generated": "2026-12-01"}):
            self.assertIsNone(pe.parse_generated_ts(ds), repr(ds))


class UtcNowIso(unittest.TestCase):
    def test_shape_matches_iso_z(self):
        self.assertRegex(pe.utc_now_iso(), r"^%s$" % _TS)


class HasGitTag(unittest.TestCase):
    def test_non_git_root_false_never_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIs(pe.has_git_tag(tmp, "some-tag"), False)

    @unittest.skipUnless(shutil.which("git"), "git unavailable")
    def test_existing_tag_true_absent_tag_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            g = ["git", "-C", tmp]
            subprocess.run(g + ["init", "-q"], check=True, capture_output=True)
            subprocess.run(g + ["-c", "user.email=pe@t", "-c",
                                "user.name=pe", "commit", "-q",
                                "--allow-empty", "-m", "seed"],
                           check=True, capture_output=True)
            subprocess.run(g + ["tag", "real-tag"], check=True,
                           capture_output=True)
            self.assertIs(pe.has_git_tag(tmp, "real-tag"), True)
            self.assertIs(pe.has_git_tag(tmp, "ghost-tag"), False)


class ParseArgs(unittest.TestCase):
    def _parse(self, *flags):
        old = sys.argv
        sys.argv = ["prune_engines", "--root", "/r", *flags]
        try:
            return pe.parse_args()
        finally:
            sys.argv = old

    def test_defaults(self):
        args = self._parse()
        self.assertEqual(args.root, "/r")
        self.assertIs(args.apply, False)
        self.assertEqual(args.keep, 1)
        self.assertEqual(args.keep_name, [])

    def test_flags_and_repeatable_keep_name(self):
        args = self._parse("--apply", "--keep", "0",
                           "--keep-name", "a", "--keep-name", "b")
        self.assertIs(args.apply, True)
        self.assertEqual(args.keep, 0)
        self.assertEqual(args.keep_name, ["a", "b"])

    def test_usage_errors_exit_two(self):
        err = io.StringIO()
        cases = [["prune_engines", "--no-such-flag", "--root", "/r"],
                 ["prune_engines", "--keep", "abc", "--root", "/r"],
                 ["prune_engines"]]
        old = sys.argv
        try:
            for argv in cases:
                with self.subTest(argv=argv):
                    sys.argv = argv
                    with redirect_stderr(err):
                        with self.assertRaises(SystemExit) as cm:
                            pe.parse_args()
                    self.assertEqual(cm.exception.code, 2)
        finally:
            sys.argv = old


# ---------------------------------------------------------------------------
# 4. main() direct tests (temp root, patched sys.argv)
# ---------------------------------------------------------------------------


class MainTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="pe-main.")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def eng(self, name, ds_lines):
        d = os.path.join(self.root, ".engine", name)
        os.makedirs(d)
        with open(os.path.join(d, "DIST-SOURCE"), "w",
                  encoding="utf-8") as fh:
            fh.write("\n".join(ds_lines) + "\n")
        return d

    def seed(self, n):
        for i in range(n):
            self.eng("e-%d" % i, ["tag=-", "commit=abc1234",
                                  "generated=2026-12-0%dT00:00:00Z" % (i + 1)])

    def dirs(self):
        e = os.path.join(self.root, ".engine")
        if not os.path.isdir(e):
            return set()
        return {n for n in os.listdir(e)
                if os.path.isdir(os.path.join(e, n))}

    def journal(self):
        p = os.path.join(self.root, ".engine", ".prune.log")
        return _read(p).splitlines() if os.path.exists(p) else []

    def run_main(self, *flags):
        old = sys.argv
        sys.argv = ["prune_engines", "--root", self.root, *flags]
        out = io.StringIO()
        try:
            with redirect_stdout(out):
                try:
                    pe.main()
                    code = None
                except SystemExit as exc:
                    code = exc.code
        finally:
            sys.argv = old
        return code, out.getvalue()

    def test_missing_engine_dir_silent_exit_zero(self):
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertFalse(os.path.exists(os.path.join(self.root, ".engine")))

    def test_dry_run_default_prints_would_prune_writes_nothing(self):
        self.seed(3)
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertEqual(out, "would prune: e-1\nwould prune: e-0\n",
                         "newest-first prune order")
        self.assertEqual(self.dirs(), {"e-0", "e-1", "e-2"})
        self.assertEqual(self.journal(), [])

    def test_apply_keep_one_deletes_stale_keeps_newest(self):
        self.seed(3)
        self.assertEqual(self.run_main("--apply")[0], 0)
        self.assertEqual(self.dirs(), {"e-2"})

    def test_apply_keep_two_keeps_two_newest(self):
        self.seed(3)
        self.assertEqual(self.run_main("--apply", "--keep", "2")[0], 0)
        self.assertEqual(self.dirs(), {"e-1", "e-2"})

    def test_keep_floor_zero_newest_always_survives(self):
        self.seed(3)
        self.run_main("--apply", "--keep", "0")
        self.assertEqual(self.dirs(), {"e-2"})

    def test_keep_name_protects_and_counts_toward_keep(self):
        self.seed(3)
        self.run_main("--apply", "--keep", "1", "--keep-name", "e-0")
        self.assertEqual(self.dirs(), {"e-0", "e-2"},
                         "keep-name keeper counts toward the threshold")

    def test_repeatable_keep_name(self):
        self.seed(4)
        self.run_main("--apply", "--keep", "1",
                      "--keep-name", "e-0", "--keep-name", "e-1")
        self.assertEqual(self.dirs(), {"e-0", "e-1", "e-3"})

    def test_foreign_dir_never_deleted_or_journaled(self):
        self.seed(2)
        os.makedirs(os.path.join(self.root, ".engine", "foreign"))
        self.assertEqual(self.run_main("--apply")[0], 0)
        self.assertIn("foreign", self.dirs())
        self.assertFalse(any("foreign" in ln for ln in self.journal()))

    def test_apply_with_nothing_to_prune_writes_no_journal(self):
        self.seed(2)
        self.assertEqual(self.run_main("--apply", "--keep", "2")[0], 0)
        self.assertEqual(self.journal(), [])
        self.assertEqual(self.dirs(), {"e-0", "e-1"})

    def test_ordering_newest_first_by_generated(self):
        self.eng("a-old", ["generated=2026-12-01T00:00:00Z"])
        self.eng("b-new", ["generated=2026-12-09T00:00:00Z"])
        _code, out = self.run_main()
        self.assertEqual(out, "would prune: a-old\n")

    def test_mtime_fallback_newer_beats_older_generated(self):
        self.eng("gen-old", ["generated=2026-12-01T00:00:00Z"])
        fresh = self.eng("mtime-fresh", ["tag=-", "generated=garbage"])
        os.utime(fresh, (2000000000, 2000000000))  # 2033, newer
        _code, out = self.run_main("--apply", "--keep", "1")
        self.assertEqual(self.dirs(), {"mtime-fresh"},
                         "newer-mtime dir wins the newest floor")

    def test_mtime_fallback_older_loses_to_generated(self):
        self.eng("gen-new", ["generated=2026-12-01T00:00:00Z"])
        stale = self.eng("mtime-stale", ["tag=-", "generated=garbage"])
        os.utime(stale, (1000000000, 1000000000))  # 2001, older
        _code, out = self.run_main("--apply", "--keep", "1")
        self.assertEqual(self.dirs(), {"gen-new"})

    @unittest.skipUnless(shutil.which("git"), "git unavailable")
    def test_local_git_tag_protects_dir(self):
        self.eng("old-pin", ["generated=2026-12-01T00:00:00Z"])
        self.eng("new-pin", ["generated=2026-12-02T00:00:00Z"])
        g = ["git", "-C", self.root]
        subprocess.run(g + ["init", "-q"], check=True, capture_output=True)
        subprocess.run(g + ["-c", "user.email=pe@t", "-c", "user.name=pe",
                            "commit", "-q", "--allow-empty", "-m", "seed"],
                       check=True, capture_output=True)
        subprocess.run(g + ["tag", "old-pin"], check=True,
                       capture_output=True)
        self.run_main("--apply")
        self.assertEqual(self.dirs(), {"new-pin", "old-pin"})


# ---------------------------------------------------------------------------
# 5. CLI as a real subprocess (sys.executable, temp tree)
# ---------------------------------------------------------------------------


class CliSubprocess(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="pe-cli.")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def eng(self, name, body):
        d = os.path.join(self.root, ".engine", name)
        os.makedirs(d)
        with open(os.path.join(d, "DIST-SOURCE"), "w",
                  encoding="utf-8") as fh:
            fh.write(body)

    def journal_lines(self):
        p = os.path.join(self.root, ".engine", ".prune.log")
        return _read(p).splitlines() if os.path.exists(p) else []

    def test_help_exit_zero(self):
        proc = _cli("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("usage:", proc.stdout)

    def test_usage_errors_exit_two_nonempty_stderr(self):
        for argv in (("--no-such-flag", "--root", self.root),
                     ("--keep", "abc", "--root", self.root),
                     ("--apply",)):
            with self.subTest(argv=argv):
                proc = _cli(*argv)
                self.assertEqual(proc.returncode, 2, proc.stdout)
                self.assertTrue(proc.stderr.strip())

    def test_dry_run_exit_zero_prints_would_prune(self):
        self.eng("e-0", "generated=2026-12-01T00:00:00Z\n")
        self.eng("e-1", "generated=2026-12-02T00:00:00Z\n")
        proc = _cli("--root", self.root)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("would prune: e-0", proc.stdout)
        self.assertTrue(os.path.isdir(os.path.join(self.root, ".engine",
                                                   "e-0")))
        self.assertEqual(self.journal_lines(), [])

    def test_apply_journal_exact_format_and_append_only(self):
        self.eng("with-meta",
                 "tag=v4.0.1\ncommit=abcdef1234567\n"
                 "generated=2026-12-01T00:00:00Z\n")
        self.eng("bare", "generated=2026-12-02T00:00:00Z\n")
        proc = _cli("--root", self.root, "--apply", "--keep", "1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            {n for n in os.listdir(os.path.join(self.root, ".engine"))
             if os.path.isdir(os.path.join(self.root, ".engine", n))},
            {"bare"})
        first = self.journal_lines()
        self.assertEqual(len(first), 1)
        m = re.fullmatch(r"(\S+) prune with-meta tag=v4\.0\.1 "
                         r"commit=abcdef1 kept=1", first[0])
        self.assertIsNotNone(m, "exact journal line: %r" % first[0])
        self.assertRegex(m.group(1), r"^%s$" % _TS)
        # second run appends; prior lines unchanged; bare → tag=- commit=-
        self.eng("newer", "generated=2026-12-03T00:00:00Z\n")
        proc = _cli("--root", self.root, "--apply", "--keep", "1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        second = self.journal_lines()
        self.assertEqual(second[:1], first, "append-only journal")
        self.assertEqual(len(second), 2)
        m = re.fullmatch(r"(\S+) prune bare tag=- commit=- kept=1", second[1])
        self.assertIsNotNone(m, "defaults journal line: %r" % second[1])
        self.assertRegex(m.group(1), r"^%s$" % _TS)


if __name__ == "__main__":
    unittest.main()