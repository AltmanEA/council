#!/usr/bin/env python3
"""test_check_forward_port.py — contract tests for the check-forward-port module.

Written from the module contract (## check-forward-port) and target task T9.
Unittest only; deterministic; temp dirs only; no network; no real-clock
dependence. Layout import: ``tools/`` on ``sys.path`` with top-level ``import
check_forward_port`` — works on the PRE-CHANGE monolith (collection never
errors). Module-layout invariants (private lib package beside the facade,
thin facade, size limits) are REQUIRED RED on the monolith and pass after
the rewrite; behaviour tests pin the preserved contract on both. Banned
dynamic-loading token names are built by concatenation so this file never
carries a literal occurrence.
"""
import argparse
import ast
import contextlib
import inspect
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import check_forward_port

HERE = os.path.dirname(os.path.abspath(__file__))
WORKTREE = os.path.dirname(HERE)
FACADE = os.path.join(os.path.dirname(HERE), "tools", "check_forward_port.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "check_forward_port_lib")

#: Banned dynamic-loading tokens, built by concatenation (never literal).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]

#: Public surface per the contract (no __all__; the rest is private).
PUBLIC = ["CheckErrorParser", "parse_args", "get_fix_commits",
          "find_backport_commits", "check_premise_shift", "get_branch_files",
          "get_file_lines", "check_content", "build_added_lines", "main"]

#: (name, parameter names) per the contract Signatures block.
SIGS = [("parse_args", []),
        ("get_fix_commits", ["base", "source", "path", "root"]),
        ("find_backport_commits", ["branch", "sha", "sha_prefix", "root"]),
        ("check_premise_shift", ["body_lines"]),
        ("get_branch_files", ["branch", "against", "root"]),
        ("get_file_lines", ["branch", "path", "root"]),
        ("check_content", ["add_lines", "branch", "against", "root",
                           "min_len"]),
        ("build_added_lines", ["sha", "path", "root", "min_len"]),
        ("main", [])]

FIX_LINE = "NEW LINE: this is the fix body content"


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _run(cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)


def _git(repo, *args):
    return _run(["git"] + list(args), cwd=repo)


def _must(repo, *args):
    """git fixture step: raise on failure instead of silently corrupting it."""
    proc = _git(repo, *args)
    if proc.returncode != 0:
        raise RuntimeError("git %s failed in %s: %s"
                           % (" ".join(args), repo, proc.stderr.strip()))
    return proc.stdout.strip()


def _cli(*argv):
    return _run([sys.executable, FACADE, *argv], cwd=WORKTREE)


def _audit(repo, *extra):
    return _cli("--base", "v1-stable", "--branch", "v2-dev",
                "--path", "fallback/", "--root", repo, *extra)


def _head(repo):
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def _params(fn):
    return [p.name for p in inspect.signature(fn).parameters.values()]


def _write(repo, rel, text):
    with open(os.path.join(repo, rel), "w") as fh:
        fh.write(text)


def _append(repo, rel, line):
    with open(os.path.join(repo, rel), "a") as fh:
        fh.write(line + "\n")


def _code_lines(src, node):
    """Physical lines in node range minus blank, comment-only, docstring.

    ``ast.Module`` has no lineno: normalize it to the whole-file range so
    module-level counting works; the module docstring is excluded by the
    docstring pass below, exactly like a function docstring.
    """
    lines = src.splitlines()
    start = 1 if isinstance(node, ast.Module) else node.lineno
    end = len(lines) if isinstance(node, ast.Module) else node.end_lineno
    body = lines[start - 1:end]
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.Expr) and isinstance(
                child.value, ast.Constant) and isinstance(child.value.value, str):
            base = child.value.lineno - start
            for k in range(base, base + child.value.end_lineno
                           - child.value.lineno + 1):
                body[k] = ""
            break
    return sum(1 for ln in body if ln.strip() and not ln.strip().startswith("#"))


def _init(repo):
    """Repo with base commit (fallback/ + draft/) tagged v1-stable, on master."""
    os.makedirs(os.path.join(repo, "fallback"))
    os.makedirs(os.path.join(repo, "draft"))
    for d in ("fallback", "draft"):
        _write(repo, d + "/index.md", "# Base\n\noriginal content\n")
    for a in (["init", "-b", "master"], ["config", "user.email", "t@t.com"],
              ["config", "user.name", "t"], ["add", "."],
              ["commit", "-m", "base"], ["tag", "-a", "v1-stable", "-m", "t"]):
        _must(repo, *a)
    return repo


def _setup(tmpdir, line=FIX_LINE, backport=True, premise="none",
           place="both", prefix=False):
    """master: base -> fix; v2-dev from v1-stable: base -> backport commit.

    Returns (repo, fix_sha, backport_sha|None); HEAD left on master so the
    default --source HEAD sees the fix. place: "both" writes the fix line to
    draft/ and fallback/ on the branch; "draft" writes draft/ only.
    """
    repo = _init(os.path.join(tmpdir, "repo"))
    _append(repo, "fallback/index.md", line)
    _must(repo, "add", ".")
    _must(repo, "commit", "-m", "fix index")
    fix = _head(repo)
    if not backport:
        return repo, fix, None
    _must(repo, "checkout", "-q", "-B", "v2-dev", "v1-stable")
    dirs = ("draft", "fallback") if place == "both" else ("draft",)
    for d in dirs:
        _append(repo, d + "/index.md", line)
    _must(repo, "add", ".")
    msg = ["commit", "-m", "fix index", "-m",
           "backport-of: %s" % (fix if not prefix else fix[:7])]
    if premise is not None:
        msg += ["-m", "premise-shift: %s" % premise]
    _must(repo, *msg)
    bp = _head(repo)
    _must(repo, "checkout", "-q", "master")
    return repo, fix, bp


# ---------------------------------------------------------------------------
# 1. Module layout (REQUIRED RED on the pre-change monolith)
# ---------------------------------------------------------------------------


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
        self.assertFalse(hasattr(check_forward_port, "__all__"))

    def test_facade_module_file_is_facade_path(self):
        self.assertEqual(os.path.abspath(check_forward_port.__file__),
                         os.path.abspath(FACADE))

    def test_lib_modules_import_only_stdlib_and_own_package(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("pre-change monolith: lib package not yet created")
        for name in sorted(os.listdir(LIB_DIR)):
            if not name.endswith(".py"):
                continue
            tree = ast.parse(_read(os.path.join(LIB_DIR, name)))
            for node in ast.walk(tree):
                mods = ([a.name for a in node.names]
                        if isinstance(node, ast.Import)
                        else [node.module or ""]
                        if isinstance(node, ast.ImportFrom) else [])
                for mod in mods:
                    root_name = mod.split(".")[0] if mod else ""
                    if root_name == "":
                        continue  # relative import stays inside the package
                    self.assertTrue(
                        root_name == "check_forward_port_lib"
                        or root_name in sys.stdlib_module_names,
                        "%s: import %r is neither package-local nor stdlib"
                        % (name, mod))

    def test_no_banned_tokens_in_owned_py(self):
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED) + r")\b")
        self.assertIsNone(pattern.search(_read(os.path.abspath(__file__))),
                          "test file carries a banned token")
        sources = {"facade": _read(FACADE)}
        if os.path.isdir(LIB_DIR):
            sources.update({"lib:" + n: _read(os.path.join(LIB_DIR, n))
                            for n in sorted(os.listdir(LIB_DIR))
                            if n.endswith(".py")})
        for label, src in sources.items():
            self.assertIsNone(pattern.search(src), "%s: banned token" % label)

    def test_function_and_file_size_limits(self):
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
                        "%s: %s exceeds 30 code lines" % (path, node.name))


# ---------------------------------------------------------------------------
# 2. Public surface and signatures
# ---------------------------------------------------------------------------


class PublicSurface(unittest.TestCase):
    def test_public_names_present_and_callable(self):
        for name in PUBLIC:
            self.assertTrue(callable(getattr(check_forward_port, name)), name)

    def test_signatures(self):
        for name, params in SIGS:
            self.assertEqual(_params(getattr(check_forward_port, name)),
                             params, name)

    def test_check_error_parser_is_argparse_subclass(self):
        self.assertTrue(issubclass(check_forward_port.CheckErrorParser,
                                   argparse.ArgumentParser))

    def test_check_error_parser_prefix_and_exit_two(self):
        parser = check_forward_port.CheckErrorParser(prog="check_forward_port")
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            with self.assertRaises(SystemExit) as cm:
                parser.error("boom")
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("check_forward_port: error: boom", buf.getvalue())

    def test_parse_args_defaults(self):
        argv = sys.argv
        sys.argv = ["check_forward_port", "--base", "b", "--branch", "br",
                    "--path", "fallback/"]
        try:
            args = check_forward_port.parse_args()
        finally:
            sys.argv = argv
        self.assertEqual(args.source, "HEAD")
        self.assertIsNone(args.against)
        self.assertIsNone(args.root)
        self.assertEqual(args.min_len, 10)


# ---------------------------------------------------------------------------
# 3. check_premise_shift (pure)
# ---------------------------------------------------------------------------


class PremiseShift(unittest.TestCase):
    def test_valid_values(self):
        self.assertTrue(check_forward_port.check_premise_shift(
            ["premise-shift: none"]))
        self.assertTrue(check_forward_port.check_premise_shift(
            ["premise-shift: affects=sess-x"]))
        self.assertTrue(check_forward_port.check_premise_shift(
            ["noise", "premise-shift: none"]))

    def test_invalid_values(self):
        for body in ([], ["no trailer"], ["premise-shift:nope"],
                     ["premise-shift: "], ["premise-shift: maybe"]):
            self.assertFalse(check_forward_port.check_premise_shift(body), body)


# ---------------------------------------------------------------------------
# 4. Direct public git helpers (temp repos; git failures degrade to empties)
# ---------------------------------------------------------------------------


class GitHelpers(unittest.TestCase):
    def test_get_fix_commits_newest_first_and_empty_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init(os.path.join(tmp, "repo"))
            _append(repo, "fallback/index.md", FIX_LINE)
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "fix one")
            sha1 = _head(repo)
            _append(repo, "fallback/index.md", "SECOND FIX: another line")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "fix two")
            sha2 = _head(repo)
            self.assertEqual(check_forward_port.get_fix_commits(
                "v1-stable", "master", "fallback/", repo), [sha2, sha1])
            self.assertEqual(check_forward_port.get_fix_commits(
                "master", "master", "fallback/", repo), [])

    def test_get_fix_commits_git_failure_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            plain = tempfile.mkdtemp(dir=tmp)
            self.assertIsNone(check_forward_port.get_fix_commits(
                "a", "b", "fallback/", plain))

    def test_find_backport_commits_full_and_prefix_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp)
            self.assertEqual(check_forward_port.find_backport_commits(
                "v2-dev", fix, fix[:7], repo), [(bp, "fix index")])
            self.assertEqual(check_forward_port.find_backport_commits(
                "v2-dev", "0" * 40, "0000000", repo), [])
        with tempfile.TemporaryDirectory() as tmp:
            plain = tempfile.mkdtemp(dir=tmp)
            self.assertEqual(check_forward_port.find_backport_commits(
                "m", "0" * 40, "0000000", plain), [])

    def test_branch_files_and_file_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp, place="draft")
            self.assertEqual(check_forward_port.get_branch_files(
                "v2-dev", "draft/", repo), {"draft/index.md"})
            self.assertNotIn(FIX_LINE, check_forward_port.get_file_lines(
                "v2-dev", "fallback/index.md", repo))
            _must(repo, "checkout", "-q", "v2-dev")
            _append(repo, "draft/index.md", "PADDED: trailing spaces here   ")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "pad")
            lines = check_forward_port.get_file_lines(
                "v2-dev", "draft/index.md", repo)
            self.assertIn("PADDED: trailing spaces here", lines)
            self.assertNotIn("PADDED: trailing spaces here   ", lines)
            self.assertEqual(check_forward_port.get_file_lines(
                "v2-dev", "nope.md", repo), set())
        with tempfile.TemporaryDirectory() as tmp:
            plain = tempfile.mkdtemp(dir=tmp)
            self.assertEqual(check_forward_port.get_branch_files(
                "m", "d/", plain), set())
            self.assertEqual(check_forward_port.get_file_lines(
                "m", "p", plain), set())

    def test_build_added_lines_filtering(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init(os.path.join(tmp, "repo"))
            _append(repo, "fallback/index.md",
                    "valid content line for the audit")
            _append(repo, "fallback/index.md", "short")
            _append(repo, "fallback/index.md", "************")
            _append(repo, "fallback/index.md", "x")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "mixed")
            sha = _head(repo)
            self.assertEqual(check_forward_port.build_added_lines(
                sha, "fallback/", repo, 10), ["valid content line for the audit"])
            self.assertEqual(check_forward_port.build_added_lines(
                "0" * 40, "fallback/", repo, 10), [])

    def test_check_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp, place="draft")
            self.assertEqual(check_forward_port.check_content(
                [], "v2-dev", "draft/", repo, 10), (True, 0))
            self.assertEqual(check_forward_port.check_content(
                [FIX_LINE], "v2-dev", "draft/", repo, 10), (True, 0))
            self.assertEqual(check_forward_port.check_content(
                [FIX_LINE, "ABSENT: not in any tree file"],
                "v2-dev", "draft/", repo, 10), (False, 1))
            # min_len is accepted and unused (contract): same verdicts
            self.assertEqual(check_forward_port.check_content(
                [FIX_LINE], "v2-dev", "draft/", repo, 999), (True, 0))
            self.assertEqual(check_forward_port.check_content(
                ["short"], "v2-dev", "draft/", repo, 999), (False, 1))


# ---------------------------------------------------------------------------
# 5. CLI as a real subprocess (AC-1..AC-7; read-only; sys.executable)
# ---------------------------------------------------------------------------


class CliAudit(unittest.TestCase):
    def test_ac1_clean_and_repo_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp)
            proc = _audit(repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), "", repr(proc.stdout))
            self.assertEqual(
                _git(repo, "status", "--porcelain").stdout.strip(), "",
                "audit must not write into the repo")

    def test_ac2_missing_trailer_and_source_default_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, _ = _setup(tmp)
            # audit shape with no backport commit anywhere on the branch
            _must(repo, "checkout", "-q", "-B", "v2-dev", "v1-stable")
            _must(repo, "checkout", "-q", "master")
            proc = _audit(repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(),
                             "MISSING-TRAILER %s fix index" % fix[:8])

    def test_ac3_bad_premise_shift_value_and_missing_trailer(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp, premise="changed")
            proc = _audit(repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(),
                             "BAD-PREMISE-SHIFT %s" % bp[:8])
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp, premise=None)
            proc = _audit(repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(),
                             "BAD-PREMISE-SHIFT %s" % bp[:8])

    def test_ac4_missing_content_with_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp, place="draft")
            proc = _audit(repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertRegex(proc.stdout,
                             r"^MISSING-CONTENT %s 1 missing lines"
                             % re.escape(fix[:8]))

    def test_ac5_against_duality_explicit_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp, place="draft")
            proc = _audit(repo, "--against", "draft/")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), "", repr(proc.stdout))

    def test_ac6_min_len_exempts_short_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(
                tmp, line="short fix line here", place="draft")
            proc = _audit(repo, "--against", "draft/", "--min-len", "100")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), "", repr(proc.stdout))

    def test_ac6_markdown_only_lines_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init(os.path.join(tmp, "repo"))
            _append(repo, "fallback/index.md", "************")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "fix md")
            fix = _head(repo)
            _must(repo, "checkout", "-q", "-B", "v2-dev", "v1-stable")
            _append(repo, "draft/index.md", "***")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "fix md",
                  "-m", "backport-of: %s" % fix, "-m", "premise-shift: none")
            _must(repo, "checkout", "-q", "master")
            proc = _audit(repo, "--against", "draft/")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), "",
                             "markdown-syntax-only line must be skipped: "
                             + repr(proc.stdout))

    def test_ac6_two_fix_commits_newest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init(os.path.join(tmp, "repo"))
            _append(repo, "fallback/index.md",
                    "FIX1: first fix adds valid content here")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "fix first")
            sha1 = _head(repo)
            _append(repo, "fallback/index.md",
                    "FIX2: second fix adds content absent from draft")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "fix second")
            sha2 = _head(repo)
            _must(repo, "checkout", "-q", "-B", "v2-dev", "v1-stable")
            _append(repo, "draft/index.md",
                    "FIX1: first fix adds valid content here")
            _must(repo, "add", ".")
            _must(repo, "commit", "-m", "backport second",
                  "-m", "backport-of: %s" % sha2, "-m", "premise-shift: none")
            _must(repo, "checkout", "-q", "master")
            proc = _audit(repo, "--against", "draft/")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = [ln for ln in proc.stdout.strip().splitlines() if ln]
            self.assertEqual(len(lines), 2, repr(proc.stdout))
            self.assertTrue(lines[0].startswith("MISSING-CONTENT %s" % sha2[:8]),
                            lines[0])
            self.assertEqual(lines[1], "MISSING-TRAILER %s fix first" % sha1[:8])

    def test_ac6_sha_prefix_trailer_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp, prefix=True, place="draft")
            proc = _audit(repo, "--against", "draft/")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), "", repr(proc.stdout))

    def test_ac7_unresolvable_base_and_empty_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, fix, bp = _setup(tmp)
            proc = _cli("--base", "no-such-ref", "--branch", "v2-dev",
                        "--path", "fallback/", "--root", repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(proc.stdout.startswith("ERROR:"), proc.stdout)
        repo_dir = os.path.join(tmp, "empty")
        os.makedirs(repo_dir)
        _git(repo_dir, "init", "-b", "master")
        proc = _cli("--base", "v1-stable", "--branch", "v2-dev",
                    "--path", "fallback/", "--root", repo_dir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.startswith("ERROR:"), proc.stdout)


# ---------------------------------------------------------------------------
# 6. Usage errors (AC-8): exit 2, check_forward_port: on stderr
# ---------------------------------------------------------------------------


class CliUsage(unittest.TestCase):
    def test_help_exits_zero(self):
        proc = _cli("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("usage:", proc.stdout)

    def test_unknown_flag_exits_two(self):
        proc = _cli("--base", "v1-stable", "--branch", "v2-dev",
                    "--path", "fallback/", "--no-such-flag")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("check_forward_port: error:", proc.stderr)

    def test_missing_required_flag_exits_two(self):
        proc = _cli("--branch", "v2-dev", "--path", "fallback/")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("check_forward_port: error:", proc.stderr)

    def test_bad_min_len_exits_two(self):
        proc = _cli("--base", "v1-stable", "--branch", "v2-dev",
                    "--path", "fallback/", "--min-len", "abc")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("check_forward_port: error:", proc.stderr)


if __name__ == "__main__":
    unittest.main()