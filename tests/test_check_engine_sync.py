#!/usr/bin/env python3
"""test_check_engine_sync.py — contract tests for the check-engine-sync module.

Written from the module contract (## check-engine-sync) and target task T8.
Unittest only; deterministic; temp dirs only; no network; no real-clock
dependence (STALE uses a fixed 2020 timestamp; fresh MISMATCH cases omit
generated=). Layout import: ``tools/`` on ``sys.path``, top-level
``import check_engine_sync`` — works on the PRE-CHANGE monolith (collection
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

import check_engine_sync

HERE = os.path.dirname(os.path.abspath(__file__))
FACADE = os.path.join(os.path.dirname(HERE), "tools", "check_engine_sync.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "check_engine_sync_lib")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()

#: Banned dynamic-loading tokens, built by concatenation (never literal).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]

#: Public surface per the contract (no __all__; the rest is private).
PUBLIC = ["parse_args", "find_dist_source", "resolve_ref_commit",
          "check_engine_sync", "engine_dir_v1_exempt", "check_engine_links",
          "main"]

STALE_TS = "2020-01-01T00:00:00Z"

BT = chr(96)  # backtick — keeps literal BT outside prose for readability


def _run(cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)


def _repo(tmpdir):
    """Minimal git repo with one commit tagged v1-latest; returns the path."""
    repo = os.path.join(tmpdir, "repo")
    os.makedirs(os.path.join(repo, "fallback"))
    with open(os.path.join(repo, "fallback", "index.md"), "w") as fh:
        fh.write("# Hello\n")
    for args in (["init"], ["config", "user.email", "t@t.com"],
                 ["config", "user.name", "t"], ["add", "."],
                 ["commit", "-m", "init"], ["tag", "v1-latest"]):
        _run(["git"] + args, cwd=repo)
    return repo


def _head_sha(repo):
    return _run(["git", "rev-parse", "HEAD"], cwd=repo).stdout.strip()


def _engine(root, name, tag="t", commit="", generated=None, files=None):
    d = os.path.join(root, ".engine", name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "DIST-SOURCE"), "w") as fh:
        fh.write("tag=%s\n" % tag)
        if commit:
            fh.write("commit=%s\n" % commit)
        if generated:
            fh.write("generated=%s\n" % generated)
    for fname, text in (files or {}).items():
        with open(os.path.join(d, fname), "w") as fh:
            fh.write(text)
    return d


def _params(fn):
    return [p.name for p in inspect.signature(fn).parameters.values()]


def _cli(*argv, cwd=None):
    return _run([sys.executable, FACADE, *argv], cwd=cwd)


# ---------------------------------------------------------------------------
# 1. Module layout (REQUIRED RED on the pre-change monolith)
# ---------------------------------------------------------------------------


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
        if isinstance(child, ast.Expr) and isinstance(child.value, ast.Constant) \
                and isinstance(child.value.value, str):
            base = child.value.lineno - start
            for k in range(base, base + child.value.end_lineno
                           - child.value.lineno + 1):
                body[k] = ""
            break
    return sum(1 for ln in body if ln.strip() and not ln.strip().startswith("#"))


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
        self.assertFalse(hasattr(check_engine_sync, "__all__"))

    def test_lib_modules_import_only_stdlib_and_own_package(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("pre-change monolith: lib package not yet created")
        for name in sorted(os.listdir(LIB_DIR)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(LIB_DIR, name), encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                mods = ([a.name for a in node.names] if isinstance(node, ast.Import)
                        else [node.module or ""] if isinstance(node, ast.ImportFrom)
                        else [])
                for mod in mods:
                    root_name = mod.split(".")[0] if mod else ""
                    if root_name == "":
                        continue  # relative import stays inside the package
                    self.assertTrue(
                        root_name == "check_engine_sync_lib"
                        or root_name in sys.stdlib_module_names,
                        f"{name}: import {mod!r} is neither package-local "
                        "nor stdlib")

    def test_no_banned_dynamic_loading_tokens_in_owned_py(self):
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED) + r")\b")
        self.assertIsNone(pattern.search(_read(os.path.abspath(__file__))),
                          "test: banned token")
        if not os.path.isdir(LIB_DIR):
            self.skipTest("banned-token scan of owned files (facade + lib) "
                          "applies post-change; lib package absent pre-change")
        sources = {"facade": _read(FACADE)}
        sources.update({"lib:" + n: _read(os.path.join(LIB_DIR, n))
                        for n in sorted(os.listdir(LIB_DIR))
                        if n.endswith(".py")})
        for label, src in sources.items():
            self.assertIsNone(pattern.search(src), f"{label}: banned token")

    def test_new_and_changed_functions_within_size_limits(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("pre-change monolith: lib package not yet created")
        paths = [FACADE] + [os.path.join(LIB_DIR, n)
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
                        f"{path}: function {node.name} exceeds 30 code lines")


# ---------------------------------------------------------------------------
# 2. Public surface and signatures
# ---------------------------------------------------------------------------


class PublicSurface(unittest.TestCase):
    def test_public_names_present_and_callable(self):
        for name in PUBLIC:
            self.assertTrue(callable(getattr(check_engine_sync, name)), name)

    def test_signature_params(self):
        self.assertEqual(_params(check_engine_sync.find_dist_source),
                         ["engine_dir"])
        self.assertEqual(_params(check_engine_sync.resolve_ref_commit),
                         ["ref", "root", "pin_tag"])
        self.assertIsNone(inspect.signature(
            check_engine_sync.resolve_ref_commit).parameters["pin_tag"].default)
        self.assertEqual(_params(check_engine_sync.check_engine_sync),
                         ["engine_dir", "ref", "root"])
        self.assertEqual(_params(check_engine_sync.engine_dir_v1_exempt),
                         ["engine_dir"])
        self.assertEqual(_params(check_engine_sync.check_engine_links),
                         ["engine_dir", "root"])
        self.assertEqual(_params(check_engine_sync.parse_args), [])
        self.assertEqual(_params(check_engine_sync.main), [])

    def test_help_exits_zero_subprocess(self):
        proc = _cli("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("usage:", proc.stdout)

    def test_unknown_flag_exits_two(self):
        proc = _cli("--no-such-flag")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("usage:", proc.stderr)

    def test_parse_args_defaults(self):
        argv = sys.argv
        sys.argv = ["check_engine_sync"]
        try:
            args = check_engine_sync.parse_args()
        finally:
            sys.argv = argv
        self.assertIsNone(args.engine_dir)
        self.assertEqual(args.ref, "v1-latest")
        self.assertIsNone(args.root)


# ---------------------------------------------------------------------------
# 3. find_dist_source
# ---------------------------------------------------------------------------


class FindDistSource(unittest.TestCase):
    def test_none_and_missing_dir_return_none(self):
        self.assertIsNone(check_engine_sync.find_dist_source(None))
        self.assertIsNone(check_engine_sync.find_dist_source(
            os.path.join(tempfile.mkdtemp(), "ghost")))

    def test_missing_file_returns_none(self):
        self.assertIsNone(check_engine_sync.find_dist_source(tempfile.mkdtemp()))

    def test_parses_key_value_lines(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "DIST-SOURCE"), "w") as fh:
            fh.write(" tag = v1-latest \n")
            fh.write("commit=abc123=extra\n")
            fh.write("no-equals-line\n")
            fh.write("\n")
        self.assertEqual(check_engine_sync.find_dist_source(d),
                         {"tag": "v1-latest", "commit": "abc123=extra"})

    def test_empty_result_returns_none(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "DIST-SOURCE"), "w") as fh:
            fh.write("no-equals\nnothing-here\n")
        self.assertIsNone(check_engine_sync.find_dist_source(d))

    def test_open_on_directory_returns_none_isfile_guard(self):
        # Contract error model: find_dist_source open errors propagate (not
        # caught). Observable pre-change behavior: the isfile guard means a
        # directory named DIST-SOURCE never reaches open() -> returns None.
        # check_engine_sync must never raise for missing data, so the guard
        # behavior is what the rewrite must preserve.
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "DIST-SOURCE"))
        self.assertIsNone(check_engine_sync.find_dist_source(d))


# ---------------------------------------------------------------------------
# 4. resolve_ref_commit
# ---------------------------------------------------------------------------


class ResolveRefCommit(unittest.TestCase):
    def test_valid_ref_returns_eight_char_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = check_engine_sync.resolve_ref_commit("v1-latest", repo)
            self.assertEqual(sha, _head_sha(repo)[:8])
            self.assertEqual(len(sha), 8)

    def test_annotated_tag_peels_to_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            _run(["git", "tag", "-a", "v9", "-m", "rel"], cwd=repo)
            obj = _run(["git", "rev-parse", "v9"], cwd=repo).stdout.strip()
            sha = check_engine_sync.resolve_ref_commit("v9", repo)
            self.assertNotEqual(sha, obj[:8])
            self.assertEqual(sha, _head_sha(repo)[:8])

    def test_unknown_ref_without_pin_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            self.assertIsNone(
                check_engine_sync.resolve_ref_commit("no-such-ref", repo))

    def test_pin_tag_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = check_engine_sync.resolve_ref_commit(
                "no-such-ref", repo, pin_tag="v1-latest")
            self.assertEqual(sha, _head_sha(repo)[:8])

    def test_unknown_both_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            self.assertIsNone(check_engine_sync.resolve_ref_commit(
                "no-ref", repo, pin_tag="no-tag"))

    def test_git_failure_tolerated(self):
        d = tempfile.mkdtemp()  # not a git repo at all
        self.assertIsNone(
            check_engine_sync.resolve_ref_commit("v1-latest", d))

    def test_empty_root_falls_back_to_cwd_no_raise(self):
        r = check_engine_sync.resolve_ref_commit("v1-latest", "")
        self.assertTrue(r is None or (isinstance(r, str) and len(r) == 8))


# ---------------------------------------------------------------------------
# 5. check_engine_sync direct calls (verdicts and details formats)
# ---------------------------------------------------------------------------


class CheckEngineSyncVerdicts(unittest.TestCase):
    def test_ok_exact_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = _head_sha(repo)
            e = _engine(repo, "ok", tag="v1-latest", commit=sha)
            verdict, details, rc = check_engine_sync.check_engine_sync(
                e, "v1-latest", repo)
            self.assertEqual((verdict, rc), ("OK", 0))
            self.assertEqual(details, f"dir={e} pin=v1-latest@{sha[:8]} "
                                      f"current={sha[:8]}")

    def test_ok_precedence_over_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = _head_sha(repo)
            e = _engine(repo, "ok-old", tag="v1-latest", commit=sha,
                        generated=STALE_TS)
            self.assertEqual(
                check_engine_sync.check_engine_sync(e, "v1-latest", repo)[0],
                "OK")

    def test_mismatch_without_generated(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = _engine(repo, "mm", tag="old-tag", commit="0" * 40)
            verdict, details, rc = check_engine_sync.check_engine_sync(
                e, "v1-latest", repo)
            self.assertEqual((verdict, rc), ("MISMATCH", 0))
            self.assertEqual(details, f"dir={e} pin=old-tag@00000000 "
                                      f"current={_head_sha(repo)[:8]}")

    def test_mismatch_unparsable_generated(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = _engine(repo, "mm2", tag="old-tag", commit="0" * 40,
                        generated="not-a-date")
            self.assertEqual(
                check_engine_sync.check_engine_sync(e, "v1-latest", repo)[0],
                "MISMATCH")

    def test_stale_old_generated(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = _engine(repo, "st", tag="old-tag", commit="0" * 40,
                        generated=STALE_TS)
            verdict, details, rc = check_engine_sync.check_engine_sync(
                e, "v1-latest", repo)
            self.assertEqual((verdict, rc), ("STALE", 0))
            self.assertEqual(details, f"dir={e} pin=old-tag@00000000 "
                                      f"current={_head_sha(repo)[:8]}")

    def test_missing_no_dist_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = os.path.join(repo, ".engine", "empty")
            os.makedirs(e)
            verdict, details, rc = check_engine_sync.check_engine_sync(
                e, "v1-latest", repo)
            self.assertEqual((verdict, rc), ("MISSING", 0))
            self.assertEqual(details, f"dir={e} pin=none current=none")

    def test_missing_unresolvable_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = _head_sha(repo)
            e = _engine(repo, "ur", tag="gone", commit=sha)
            verdict, details, rc = check_engine_sync.check_engine_sync(
                e, "no-such-ref", repo)
            self.assertEqual((verdict, rc), ("MISSING", 0))
            self.assertEqual(details,
                             f"dir={e} pin=gone@{sha[:8]} current=none")

    def test_auto_pick_none_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            verdict, details, rc = check_engine_sync.check_engine_sync(
                None, "v1-latest", repo)
            self.assertEqual((verdict, rc), ("MISSING", 0))
            self.assertEqual(details, "dir=none pin=none current=none")

    def test_auto_pick_lexicographic_first_with_dist_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = _head_sha(repo)
            _engine(repo, "b", tag="v1-latest", commit=sha)
            e_a = _engine(repo, "a", tag="v1-latest", commit=sha)
            verdict, details, _ = check_engine_sync.check_engine_sync(
                None, "v1-latest", repo)
            self.assertEqual(verdict, "OK")
            self.assertTrue(details.startswith(f"dir={e_a} "), details)

    def test_auto_pick_skips_dir_without_dist_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            os.makedirs(os.path.join(repo, ".engine", "a"))  # no DIST-SOURCE
            e_b = _engine(repo, "b", tag="t", commit="deadbeef")
            # unresolvable ref -> MISSING with dir=<picked dir> prefix proves
            # that `a` was skipped and `b` picked despite no DIST-SOURCE in a.
            verdict, details, _ = check_engine_sync.check_engine_sync(
                None, "no-such-ref", repo)
            self.assertEqual(verdict, "MISSING")
            self.assertTrue(details.startswith(f"dir={e_b} "), details)

    def test_missing_tag_pin_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = _head_sha(repo)
            e = os.path.join(repo, ".engine", "nt")
            os.makedirs(e)
            with open(os.path.join(e, "DIST-SOURCE"), "w") as fh:
                fh.write("commit=%s\n" % sha)
            verdict, details, rc = check_engine_sync.check_engine_sync(
                e, "v1-latest", repo)
            self.assertEqual((verdict, rc), ("OK", 0))
            self.assertEqual(details, f"dir={e} pin=unknown@{sha[:8]} "
                                      f"current={sha[:8]}")

    def test_repeated_calls_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = _engine(repo, "dd", tag="old-tag", commit="0" * 40,
                        generated=STALE_TS)
            self.assertEqual(
                check_engine_sync.check_engine_sync(e, "v1-latest", repo),
                check_engine_sync.check_engine_sync(e, "v1-latest", repo))


# ---------------------------------------------------------------------------
# 6. engine_dir_v1_exempt
# ---------------------------------------------------------------------------


class V1Exempt(unittest.TestCase):
    def test_exempt_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, tag in enumerate(("origin/master", "origin/anything",
                                     "v1-latest", "v1-stable", "v2-pre-dev")):
                e = _engine(os.path.join(tmp, "r%d" % i), "e", tag=tag,
                            commit="c")
                self.assertEqual(check_engine_sync.engine_dir_v1_exempt(e),
                                 (True, tag), tag)

    def test_non_exempt_tag(self):
        with tempfile.TemporaryDirectory() as tmp:
            e = _engine(tmp, "e", tag="v9.9", commit="c")
            self.assertEqual(check_engine_sync.engine_dir_v1_exempt(e),
                             (False, "v9.9"))

    def test_no_dist_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "empty")
            os.makedirs(d)
            self.assertEqual(check_engine_sync.engine_dir_v1_exempt(d),
                             (False, None))
            self.assertEqual(
                check_engine_sync.engine_dir_v1_exempt(
                    os.path.join(tmp, "ghost")), (False, None))


# ---------------------------------------------------------------------------
# 7. check_engine_links direct calls
# ---------------------------------------------------------------------------


class EngineLinks(unittest.TestCase):
    def test_clean_spaces_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            os.makedirs(os.path.join(root, "draft"))
            e = _engine(root, "eng", tag="t")
            with open(os.path.join(e, "index.md"), "w") as fh:
                fh.write("See %sdocs/spec/glossary/index.md%s.\n" % (BT, BT))
            with open(os.path.join(root, "draft", "d.md"), "w") as fh:
                fh.write("# Draft\n")
            spec = os.path.join(root, "docs", "spec", "glossary", "index.md")
            os.makedirs(os.path.dirname(spec))
            with open(spec, "w") as fh:
                fh.write("# Glossary\n")
            self.assertEqual(check_engine_sync.check_engine_links(e, root), [])

    def test_forbidden_forms_and_missing_refs_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            e = _engine(root, "eng", tag="t")
            rel_e = os.path.relpath(os.path.join(e, "a.md"), root)
            with open(os.path.join(e, "a.md"), "w") as fh:
                fh.write("x %s../docs/protocol-core/index.md%s and "
                         "%sdraft/spec.md%s\n" % (BT, BT, BT, BT))
            os.makedirs(os.path.join(root, "docs", "spec"))
            os.makedirs(os.path.join(root, "draft"))
            with open(os.path.join(root, "draft", "b.md"), "w") as fh:
                fh.write("ref %sdocs/spec/glossary/index.md%s\n" % (BT, BT))
            got = check_engine_sync.check_engine_links(e, root)
            rel_b = os.path.relpath(os.path.join(root, "draft", "b.md"), root)
            self.assertEqual(got, [
                f"{rel_e}: ../docs/protocol-core/index.md",
                f"{rel_e}: draft/spec.md",
                f"{rel_b}: docs/spec/glossary/index.md "
                "(missing under repo root)",
            ])

    def test_bare_engine_sibling_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            e = _engine(root, "eng", tag="t")
            rel_a = os.path.relpath(os.path.join(e, "a.md"), root)
            with open(os.path.join(e, "a.md"), "w") as fh:
                fh.write("%sb.md%s and %stask-brief.md%s\n"
                         % (BT, BT, BT, BT))
            with open(os.path.join(e, "b.md"), "w") as fh:
                fh.write("clean\n")
            # b.md present in same space -> clean; non-engine name ignored.
            self.assertEqual(check_engine_sync.check_engine_links(e, root), [])
            # b.md known from draft space but missing in engine siblings:
            os.remove(os.path.join(e, "b.md"))
            os.makedirs(os.path.join(root, "draft"))
            with open(os.path.join(root, "draft", "b.md"), "w") as fh:
                fh.write("draft copy\n")
            self.assertEqual(check_engine_sync.check_engine_links(e, root),
                             [f"{rel_a}: b.md (engine sibling missing here)"])

    def test_engine_dir_missing_or_file_not_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            os.makedirs(os.path.join(root, "draft"))
            with open(os.path.join(root, "draft", "d.md"), "w") as fh:
                fh.write("%s../docs/x.md%s\n" % (BT, BT))
            rel_d = os.path.relpath(os.path.join(root, "draft", "d.md"), root)
            expected = [f"{rel_d}: ../docs/x.md"]
            # engine_dir absent -> draft still scanned
            self.assertEqual(
                check_engine_sync.check_engine_links(
                    os.path.join(root, "ghost"), root), expected)
            # engine_dir is a file -> not a dir, skipped
            fpath = os.path.join(root, "notdir")
            with open(fpath, "w") as fh:
                fh.write("x\n")
            self.assertEqual(
                check_engine_sync.check_engine_links(fpath, root), expected)

    def test_dedup_preserves_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            e = _engine(root, "eng", tag="t")
            rel_e = os.path.relpath(os.path.join(e, "a.md"), root)
            with open(os.path.join(e, "a.md"), "w") as fh:
                fh.write("%s../docs/a.md%s %s../docs/a.md%s %sdraft/z.md%s\n"
                         % (BT, BT, BT, BT, BT, BT))
            self.assertEqual(check_engine_sync.check_engine_links(e, root),
                             [f"{rel_e}: ../docs/a.md",
                              f"{rel_e}: draft/z.md"])

    def test_invalid_utf8_file_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            e = _engine(root, "eng", tag="t")
            with open(os.path.join(e, "bad.md"), "wb") as fh:
                fh.write(b"\xff\xfe `../docs/x.md`\n")
            self.assertEqual(check_engine_sync.check_engine_links(e, root), [])


# ---------------------------------------------------------------------------
# 8. CLI as a real subprocess (two lines, exit codes, read-only)
# ---------------------------------------------------------------------------


class CliSubprocess(unittest.TestCase):
    @staticmethod
    def _snapshot(root):
        out = {}
        for dp, _dirs, names in os.walk(root):
            for n in sorted(names):
                p = os.path.join(dp, n)
                out[os.path.relpath(p, root)] = open(p, "rb").read()
        return out

    def test_explicit_absent_engine_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            missing = os.path.join(root, ".engine", "ghost")
            before = self._snapshot(root)
            proc = _cli("--engine-dir", missing, "--root", root, cwd=root)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertTrue(lines[0].startswith("engine-sync: MISSING | "))
            self.assertEqual(lines[1], "engine-links: SKIPPED | engine dir "
                                       f"absent: {missing}")
            self.assertEqual(self._snapshot(root), before)

    def test_v1_exempt_skipped_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = _engine(repo, "v1p", tag="origin/master", commit="dead")
            with open(os.path.join(e, "index.md"), "w") as fh:
                fh.write("See %s../docs/protocol-core/index.md%s.\n"
                         % (BT, BT))
            proc = _cli("--engine-dir", e, "--root", repo, cwd=repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(lines[1], "engine-links: SKIPPED | v1 exempt "
                                       "(tag=origin/master)")
            self.assertNotIn("BROKEN", proc.stdout)

    def test_broken_link_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = _engine(repo, "brk", tag="t")
            with open(os.path.join(e, "index.md"), "w") as fh:
                fh.write("See %s../docs/protocol-core/index.md%s.\n"
                         % (BT, BT))
            proc = _cli("--engine-dir", e, "--root", repo, cwd=repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            rel = os.path.relpath(os.path.join(e, "index.md"), repo)
            self.assertEqual(lines[1], "engine-links: BROKEN 1 | "
                                       f"{rel}: ../docs/protocol-core/index.md")

    def test_clean_engine_ok_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            e = _engine(repo, "cln", tag="t")
            with open(os.path.join(e, "index.md"), "w") as fh:
                fh.write("# Clean\n")
            proc = _cli("--engine-dir", e, "--root", repo, cwd=repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(lines[1], "engine-links: OK")

    def test_ok_verdict_two_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = _head_sha(repo)
            # tag outside the v1-exempt set so line 2 is the links verdict.
            e = _engine(repo, "ok", tag="sync-tag", commit=sha)
            proc = _cli("--engine-dir", e, "--ref", "v1-latest",
                        "--root", repo, cwd=repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(
                lines[0], f"engine-sync: OK | dir={e} pin=sync-tag@{sha[:8]} "
                          f"current={sha[:8]}")
            self.assertEqual(lines[1], "engine-links: OK")

    def test_missing_verdict_two_lines_exit_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            proc = _cli("--engine-dir", os.path.join(repo, ".engine", "g"),
                        "--root", repo, cwd=repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertTrue(lines[0].startswith("engine-sync: MISSING | "))

    def test_auto_pick_mode_prints_two_lines(self):
        # Contract main output is ALWAYS two lines. With --engine-dir unset
        # (auto-pick mode) the monolith's else branch still runs
        # check_engine_links(None, root) — the engine space is skipped, only
        # <root>/draft is scanned — and prints the second line.
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            _engine(repo, "ap", tag="t")  # auto-pickable, clean (no .md)
            os.makedirs(os.path.join(repo, "draft"))
            with open(os.path.join(repo, "draft", "d.md"), "w") as fh:
                fh.write("# Draft\n")
            proc = _cli("--root", repo, cwd=repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertTrue(lines[0].startswith("engine-sync: "), lines[0])
            self.assertEqual(lines[1], "engine-links: OK")

    def test_auto_pick_mode_broken_draft_link_two_lines(self):
        # Auto-pick mode with a broken forbidden link in <root>/draft: the
        # else branch must scan draft/ with engine_dir None -> BROKEN line.
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            _engine(repo, "ap", tag="t")
            os.makedirs(os.path.join(repo, "draft"))
            with open(os.path.join(repo, "draft", "index.md"), "w") as fh:
                fh.write("See %s../docs/protocol-core/index.md%s.\n"
                         % (BT, BT))
            proc = _cli("--root", repo, cwd=repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.strip().splitlines()
            self.assertEqual(len(lines), 2)
            rel = os.path.relpath(
                os.path.join(repo, "draft", "index.md"), repo)
            self.assertTrue(
                lines[1].startswith("engine-links: BROKEN 1 | "), lines[1])
            self.assertIn(f"{rel}: ../docs/protocol-core/index.md", lines[1])


# ---------------------------------------------------------------------------
# 9. Error model and invariants
# ---------------------------------------------------------------------------


class ErrorModel(unittest.TestCase):
    def test_no_custom_exception_exported(self):
        for name in dir(check_engine_sync):
            obj = getattr(check_engine_sync, name)
            if isinstance(obj, type) and issubclass(obj, BaseException):
                self.fail(f"custom exception exported: {name}")

    def test_check_engine_sync_never_raises_for_missing_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            for args in ((None, "x", repo),
                         (os.path.join(repo, "ghost"), "x", repo)):
                verdict, _details, rc = \
                    check_engine_sync.check_engine_sync(*args)
                self.assertEqual((verdict, rc), ("MISSING", 0))

    def test_verdicts_always_exit_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _repo(tmp)
            sha = _head_sha(repo)
            cases = [
                (_engine(repo, "ok", tag="t", commit=sha), "OK"),
                (_engine(repo, "mm", tag="t", commit="0" * 40), "MISMATCH"),
                (_engine(repo, "st", tag="t", commit="0" * 40,
                         generated=STALE_TS), "STALE"),
            ]
            for e, expected in cases:
                verdict, _d, rc = check_engine_sync.check_engine_sync(
                    e, "v1-latest", repo)
                self.assertEqual(verdict, expected)
                self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()