#!/usr/bin/env python3
"""test_extract_project_findings.py — contract tests for extract-project-findings.

Written from the module contract (## extract-project-findings) and target task
T11. Unittest only; deterministic; temp dirs only; no network; no real-clock
dependence. Layout import: ``tools/`` on ``sys.path``, top-level
``import extract_project_findings`` — works on the PRE-CHANGE monolith
(collection never errors). Module-layout invariants are REQUIRED RED on the
monolith (lib package absent, facade monolithic, oversized functions/file)
and pass after the rewrite; behaviour tests pin the preserved contract on
both. Banned-token names are built by concatenation (never literal).

Gap (reported, not guessed): the acceptance criterion "`--help` exits 0"
conflicts with the target task's parked observation "_NoExitParser exit(0)
path" — the pre-change monolith's help path exits 2 (the intercepted exit(0)
does not raise; parsing then fails on the required args), and exit codes are
preserved by the task. No `--help` exit-code assertion is pinned here.
"""
import ast
import hashlib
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

import extract_project_findings as epf  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FACADE = os.path.join(os.path.dirname(HERE), "tools",
                      "extract_project_findings.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE),
                       "extract_project_findings_lib")

#: Public surface per the contract; ``tokens_of`` is explicitly NOT required.
ALL_EXPECTED = ["main", "parse_action_items", "normalize",
                "overlap_coefficient", "validate_item"]

#: Banned dynamic-loading tokens, built by concatenation (never literal).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]

SID = "sess-abcd1234"
SESS8 = SID[:8]
SUMMARY = "Update the retry policy for CA-5 connections"
IMPACT = "Prevents cascade failures during maintenance windows"
NEAR_S = SUMMARY + " now"
NEAR_I = "Prevent cascade failures during maintenance windows"
OLD = ("## BLG-%s-1\n- summary: Old entry\n- impact: Old impact\n"
       "- status: open\n\n" % SESS8)
BT = chr(96)  # backtick


def _hash(text):
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


HASH = _hash(SUMMARY + " " + IMPACT)
VALID = {"origin": SID + "/operations", "review": "review-operations",
         "subjects": "SUBJ-001,SUBJ-002", "severity": "high",
         "profile": "universal", "summary": SUMMARY, "impact": IMPACT,
         "hash": HASH}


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


def _item(n=1, sep="\xb7", **over):
    """One backticked-metadata Action Item line; None values drop the field."""
    fields = {"scope": "project", "origin": SID + "/operations",
              "review": "review-operations", "subjects": "SUBJ-001,SUBJ-002",
              "severity": "high", "profile": "universal", "summary": SUMMARY,
              "impact": IMPACT, "hash": HASH}
    fields.update(over)
    meta = (" " + sep + " ").join(
        "%s: %s" % kv for kv in fields.items() if kv[1] is not None)
    return "%d. item %d %s%s%s\n" % (n, n, BT, meta, BT)


def _err_item(**over):
    """Item line whose summary/impact/hash stay consistent with ``over``."""
    summary = over.pop("summary", SUMMARY)
    impact = over.pop("impact", IMPACT)
    return _item(summary=summary, impact=impact,
                 hash=over.pop("hash", _hash(summary + " " + impact)),
                 **over)


def _consensus(*lines):
    return "# C\n\n## Action Items\n\n" + "".join(lines)


def _backlog_entry(bid, summary, impact, with_profile=True):
    prof = "- profile: universal\n" if with_profile else ""
    return ("## %s\n- summary: %s\n- origin: %s/old\n"
            "- related_subjects: SUBJ-099\n- severity: low\n%s"
            "- impact: %s\n- status: open\n- justification_hash: %s\n\n"
            % (bid, summary, SID, prof, impact, HASH))


class _Tree:
    """Temp repo tree: <root>/sessions/<sid>/consensus-doc.md; backlog at
    <root>/backlog/project-backlog.md (the relative CLI arg default)."""

    def __init__(self):
        self.root = tempfile.mkdtemp()
        self.cli_argv = ["--session-dir",
                         os.path.join(self.root, "sessions", SID),
                         "--backlog-file", self.backlog]

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def session(self, sid):
        d = os.path.join(self.root, "sessions", sid)
        os.makedirs(d, exist_ok=True)
        return d

    def write_consensus(self, sid, text):
        with open(os.path.join(self.session(sid), "consensus-doc.md"),
                  "w", encoding="utf-8") as fh:
            fh.write(text)

    @property
    def backlog(self):
        p = os.path.join(self.root, "backlog", "project-backlog.md")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    def write_backlog(self, text):
        with open(self.backlog, "w", encoding="utf-8") as fh:
            fh.write(text)

    def read_backlog(self):
        return _read(self.backlog)

    def candidates_path(self, sid):
        return os.path.join(self.session(sid), "dedup-candidates.md")


def _main(argv):
    """Call main(argv) capturing prints; assert the 3-tuple contract."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        result = epf.main(argv)
    assert len(result) == 3 and isinstance(result[0], int), result
    assert isinstance(result[1], str) and isinstance(result[2], str), result
    return result


def _run(tree, sid, backlog_rel="backlog/project-backlog.md"):
    sdir = os.path.join(tree.root, "sessions", sid)
    bpath = backlog_rel if os.path.isabs(backlog_rel) \
        else os.path.join(tree.root, backlog_rel)
    os.makedirs(os.path.dirname(bpath), exist_ok=True)
    return _main(["--session-dir", sdir, "--backlog-file", backlog_rel])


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

    def test_facade_all_is_exact_list(self):
        self.assertEqual(epf.__all__, ALL_EXPECTED)

    def test_facade_importable_and_module_file_is_facade(self):
        self.assertEqual(os.path.abspath(epf.__file__),
                         os.path.abspath(FACADE))

    def test_lib_modules_import_only_stdlib_and_own_package(self):
        self.assertTrue(os.path.isdir(LIB_DIR),
                        "pre-change: lib package not yet created")
        for name in sorted(os.listdir(LIB_DIR)):
            if not name.endswith(".py"):
                continue
            tree = ast.parse(_read(os.path.join(LIB_DIR, name)))
            for node in ast.walk(tree):
                mods = ([a.name for a in node.names]
                        if isinstance(node, ast.Import) else
                        [node.module or ""]
                        if isinstance(node, ast.ImportFrom) else [])
                for mod in mods:
                    top = mod.split(".")[0]
                    self.assertTrue(
                        top == "extract_project_findings_lib"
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
        for name in ALL_EXPECTED:
            self.assertTrue(callable(getattr(epf, name)), name)

    def test_tokens_of_not_in_all(self):
        self.assertNotIn("tokens_of", epf.__all__)

    def test_signature_params(self):
        self.assertEqual(_params(epf.normalize), ["text"])
        self.assertEqual(_params(epf.overlap_coefficient),
                         ["a_tokens", "b_tokens"])
        self.assertEqual(_params(epf.parse_action_items),
                         ["consensus_text", "session_id"])
        self.assertEqual(_params(epf.validate_item), ["item", "session_id"])
        sig = inspect.signature(epf.main)
        self.assertEqual(list(sig.parameters), ["argv"])
        self.assertIsNone(sig.parameters["argv"].default)


# ---------------------------------------------------------------------------
# 3. Pure functions: normalize, overlap_coefficient
# ---------------------------------------------------------------------------


class PureFunctions(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(epf.normalize("  Hello, World!!  "), "hello world")
        self.assertEqual(epf.normalize("A-B_c  123!"), "a-b_c 123")
        # tabs/newlines are stripped (not in the kept class), not collapsed
        self.assertEqual(epf.normalize("Tabs\tand\nnewlines"),
                         "tabsandnewlines")

    def test_overlap_coefficient(self):
        self.assertAlmostEqual(
            epf.overlap_coefficient({"a", "b", "c"}, {"b", "c", "d"}), 2 / 3)
        self.assertEqual(epf.overlap_coefficient({"a"}, set()), 0.0)
        self.assertEqual(epf.overlap_coefficient(set(), set()), 0.0)
        self.assertEqual(epf.overlap_coefficient({"a"}, {"a"}), 1.0)


# ---------------------------------------------------------------------------
# 4. parse_action_items
# ---------------------------------------------------------------------------


class ParseActionItems(unittest.TestCase):
    def test_section_stops_at_next_heading(self):
        text = "0. before heading `scope: project`\n" + _consensus(
            _item(1)) + "\n## Other\n\n" + _item(2, summary="After section")
        items = epf.parse_action_items(text, SID)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["summary"], SUMMARY)

    def test_whole_text_fallback_when_heading_absent(self):
        items = epf.parse_action_items(
            "# C\n\ntext\n" + _item(1) + _item(2, summary="Another"), SID)
        self.assertEqual(len(items), 2)

    def test_pipe_delimiter_equals_middle_dot(self):
        self.assertEqual(epf.parse_action_items(_consensus(_item(1)), SID),
                         epf.parse_action_items(_consensus(_item(1, sep="|")),
                                                SID))

    def test_only_project_scope_selected(self):
        items = epf.parse_action_items(
            _consensus(_item(1, scope="session"), _item(2)), SID)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["summary"], SUMMARY)

    def test_keys_missing_fields_empty_defer_bool(self):
        item = epf.parse_action_items(
            _consensus(_item(1, hash=None, profile=None)), SID)[0]
        self.assertEqual(
            set(item), {"origin", "review", "subjects", "severity",
                        "profile", "summary", "impact", "hash", "defer"})
        self.assertEqual(item["hash"], "")
        self.assertEqual(item["profile"], "")
        self.assertIs(item["defer"], False)
        for val, want in (("true", True), ("TRUE", True), ("false", False)):
            got = epf.parse_action_items(
                _consensus(_item(1, defer=val)), SID)[0]["defer"]
            self.assertIs(got, want, val)

    def test_session_id_accepted_but_unused(self):
        text = _consensus(_item(1))
        self.assertEqual(epf.parse_action_items(text, SID),
                         epf.parse_action_items(text, "other-sess-xyz"))


# ---------------------------------------------------------------------------
# 5. validate_item
# ---------------------------------------------------------------------------


class ValidateItem(unittest.TestCase):
    def test_valid_returns_none(self):
        self.assertIsNone(epf.validate_item(VALID, SID))

    def test_each_required_field_enforced(self):
        for fld in ("origin", "review", "subjects", "severity", "summary",
                    "impact", "hash", "profile"):
            with self.subTest(field=fld):
                err = epf.validate_item(dict(VALID, **{fld: ""}), SID)
                self.assertTrue(err and err.startswith("ERROR:"), err)

    def test_format_rules(self):
        cases = [("origin", "sess-x/ops", ("ab/ops", "S/ops", "AB/ops",
                                           "sess-abcd1234/")),
                 ("review", "review-x", ("r", "review-", "REVIEW-x")),
                 ("profile", "docassist", ("My Host", "a/b", "x",
                                           "UNIVERSAL")),
                 ("severity", "critical", ("extreme",)),
                 ("summary", "a" * 80, ("a" * 81,)),
                 ("impact", "a" * 60, ("a" * 61,)),
                 ("subjects", "SUBJ-001,SUBJ-002,SUBJ-003",
                  ("SUBJ-001,SUBJ-002,SUBJ-003,SUBJ-004", "SUBJ-01",
                   "X001")),
                 ("hash", "sha256:" + "0" * 64, ("sha256:zzz", HASH[:-1] + "z",
                                                 "deadbeef"))]
        for fld, ok, bads in cases:
            self.assertIsNone(epf.validate_item(dict(VALID, **{fld: ok}),
                                                SID), fld)
            for bad in bads:
                with self.subTest(field=fld, bad=bad):
                    err = epf.validate_item(dict(VALID, **{fld: bad}), SID)
                    self.assertTrue(err.startswith("ERROR:"), err)

    def test_profile_universal_accepted(self):
        self.assertIsNone(
            epf.validate_item(dict(VALID, profile="universal"), SID))


# ---------------------------------------------------------------------------
# 6. main(argv) direct calls
# ---------------------------------------------------------------------------


class MainAppend(unittest.TestCase):
    def setUp(self):
        self.tree = _Tree()
        self.addCleanup(self.tree.close)

    def test_happy_path_append(self):
        self.tree.write_consensus(SID, _consensus(_item()))
        rc, out, err = _run(self.tree, SID)
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("appended BLG-%s-1: %s" % (SESS8, SUMMARY), out)
        body = self.tree.read_backlog()
        for frag in ("## BLG-%s-1" % SESS8, "- summary: %s" % SUMMARY,
                     "- origin: %s/operations" % SID,
                     "- related_subjects: SUBJ-001, SUBJ-002",
                     "- profile: universal", "- severity: high",
                     "- impact: %s" % IMPACT, "- status: open",
                     "- justification_hash: %s" % HASH):
            self.assertIn(frag, body)
        self.assertTrue(body.endswith("\n\n"), "trailing blank-line separation")

    def test_id_sequences(self):
        self.tree.write_consensus(SID, _consensus(
            _item(1), _err_item(summary=SUMMARY + " second",
                                impact="Meta update", review="review-meta",
                                severity="medium", subjects="SUBJ-003")))
        rc, out, _ = _run(self.tree, SID)
        self.assertEqual(rc, 0)
        self.assertIn("appended BLG-%s-1:" % SESS8, out)
        self.assertIn("appended BLG-%s-2:" % SESS8, out)
        # existing backlog continues the per-prefix sequence
        self.tree.write_backlog(
            _backlog_entry("BLG-%s-1" % SESS8, "Old one", "Old impact")
            + _backlog_entry("BLG-%s-3" % SESS8, "Old three", "Old impact 3"))
        rc, out, _ = _run(self.tree, SID)
        self.assertEqual(rc, 0)
        self.assertIn("appended BLG-%s-4:" % SESS8, out)
        # a different session starts a new prefix (distinct summary: the
        # exact-dedup key is summary+impact only, metadata-independent)
        other = "sess-ffff9999"
        self.tree.write_consensus(other, _consensus(_item(
            origin=other + "/ops", summary="Distinct summary for prefix",
            impact="Distinct impact", review="review-pfx",
            hash=_hash("Distinct summary for prefix Distinct impact"))))
        rc, out, _ = _run(self.tree, other)
        self.assertEqual(rc, 0)
        self.assertIn("appended BLG-%s-1:" % other[:8], out)

    def test_atomic_write_invariant(self):
        self.tree.write_backlog(OLD)
        self.tree.write_consensus(SID, _consensus(_item()))
        rc, out, _ = _run(self.tree, SID)
        self.assertEqual(rc, 0)
        self.assertIn("appended BLG-%s-2:" % SESS8, out)
        body = self.tree.read_backlog()
        self.assertTrue(body.startswith("## BLG-%s-1" % SESS8),
                        "old content preserved")
        self.assertIn("\n\n## BLG-%s-2" % SESS8, body,
                      "blank-line separation between old and new")
        tmps = [n for n in os.listdir(os.path.dirname(self.tree.backlog))
                if n.endswith(".tmp")]
        self.assertEqual(tmps, [], "no temp file left behind")


class MainDedup(unittest.TestCase):
    def setUp(self):
        self.tree = _Tree()
        self.addCleanup(self.tree.close)

    def _append_then(self, item, expect):
        """Seed one item, re-run with ``item`` (line or None), assert."""
        self.tree.write_consensus(SID, _consensus(_item()))
        rc1, _, _ = _run(self.tree, SID)
        self.assertEqual(rc1, 0)
        if item is not None:
            self.tree.write_consensus(SID, _consensus(item))
        rc, out, _ = _run(self.tree, SID)
        self.assertEqual(rc, expect[0])
        self.assertIn(expect[1], out)
        self.assertEqual(self.tree.read_backlog().count("## BLG-"),
                         expect[2])
        return out

    def test_exact_duplicate_skip_on_rerun(self):
        self._append_then(None, (0, "skip (exact duplicate of BLG-%s-1): %s"
                                 % (SESS8, SUMMARY), 1))

    def test_exact_dedup_independent_of_metadata(self):
        self._append_then(_item(review="review-other", subjects="SUBJ-005",
                                severity="low", origin=SID + "/review"),
                          (0, "skip (exact duplicate of BLG-%s-1):" % SESS8,
                           1))

    def test_pipe_separator_exact_duplicate_across_runs(self):
        self._append_then(_item(sep="|"),
                          (0, "skip (exact duplicate of BLG-%s-1):" % SESS8,
                           1))

    def test_near_dup_candidate_not_appended(self):
        out = self._append_then(_err_item(summary=NEAR_S, impact=NEAR_I,
                                          review="review-near",
                                          subjects="SUBJ-005",
                                          severity="medium"),
                                (1, "DEDUP-CANDIDATE vs BLG-%s-1: %s"
                                 % (SESS8, NEAR_S), 1))
        self.assertIn(NEAR_S, out)
        body = _read(self.tree.candidates_path(SID))
        self.assertIn("## DEDUP-CANDIDATE", body)
        self.assertIn("- summary: %s" % NEAR_S, body)
        self.assertIn("- matched_vs: BLG-%s-1" % SESS8, body)

    def test_mixed_clean_and_near_dup(self):
        self.tree.write_backlog(_backlog_entry(
            "BLG-%s-1" % SESS8, "Update the CA-5 retry policy",
            "Prevention"))
        near_s = "Update the CA-5 retry policies for connections now"
        near_i = "Preventing cascade failures during maintenance windows"
        clean_s = "Run smoke tests nightly"
        clean_i = "Catch regressions early"
        self.tree.write_consensus(SID, _consensus(
            _err_item(summary=near_s, impact=near_i, review="review-n",
                      subjects="SUBJ-002"),
            _err_item(n=2, summary=clean_s, impact=clean_i,
                      review="review-t", subjects="SUBJ-003",
                      severity="low")))
        rc, out, _ = _run(self.tree, SID)
        self.assertEqual(rc, 1)
        self.assertIn("DEDUP-CANDIDATE vs BLG-%s-1:" % SESS8, out)
        self.assertIn("appended BLG-%s-2: %s" % (SESS8, clean_s), out)
        self.assertEqual(self.tree.read_backlog().count("## BLG-"), 2)
        self.assertTrue(os.path.isfile(self.tree.candidates_path(SID)))


class MainErrors(unittest.TestCase):
    def setUp(self):
        self.tree = _Tree()
        self.addCleanup(self.tree.close)

    def test_validation_failures_exit_two_write_nothing(self):
        bads = [_err_item(hash=None), _err_item(severity="extreme"),
                _err_item(summary="a" * 81), _err_item(subjects=""),
                _err_item(subjects="SUBJ-001,SUBJ-002,SUBJ-003,SUBJ-004"),
                _err_item(hash="sha256:zzzz"), _err_item(origin="ab/ops"),
                _err_item(review="r"), _err_item(profile=None),
                _err_item(profile="My Host"), _err_item(profile="a/b"),
                _err_item(profile="x"), _err_item(profile="UNIVERSAL")]
        for bad in bads:
            with self.subTest(bad=bad[:30]):
                tree = _Tree()
                try:
                    tree.write_consensus(SID, _consensus(bad))
                    rc, out, err = _run(tree, SID)
                    self.assertEqual((rc, out), (2, ""))
                    self.assertIn("ERROR:", err)
                    self.assertFalse(os.path.exists(tree.backlog))
                    self.assertFalse(
                        os.path.isfile(tree.candidates_path(SID)))
                finally:
                    tree.close()

    def test_defer_true_marks_deferred(self):
        self.tree.write_consensus(SID, _consensus(_item(defer="true")))
        rc, _, _ = _run(self.tree, SID)
        self.assertEqual(rc, 0)
        self.assertIn("- status: deferred", self.tree.read_backlog())

    def test_missing_consensus_doc(self):
        sdir = self.tree.session("sess-xxxx0000")
        rc, out, err = _run(self.tree, "sess-xxxx0000")
        self.assertEqual((rc, out), (2, ""))
        self.assertEqual(
            err, "ERROR: consensus document not found: %s\n"
            % os.path.join(sdir, "consensus-doc.md"))

    def test_no_project_scope_items(self):
        self.tree.write_consensus(SID, "just text, no items\n")
        self.assertEqual(_run(self.tree, SID),
                         (0, "no project-scope items\n", ""))

    def test_usage_errors_return_two_empty_empty(self):
        for argv in (["--backlog-file", "b"], ["--session-dir", "/nope"]):
            with self.subTest(argv=argv):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    self.assertEqual(epf.main(argv), (2, "", ""))

    def test_backlog_path_resolution(self):
        self.tree.write_consensus(SID, _consensus(_item()))
        rc, _, _ = _run(self.tree, SID, "backlog/project-backlog.md")
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.isfile(self.tree.backlog))
        elsewhere = os.path.join(self.tree.root, "other", "b.md")
        os.makedirs(os.path.dirname(elsewhere))
        rc, _, _ = _run(self.tree, SID, elsewhere)
        self.assertEqual(rc, 0)
        self.assertIn("## BLG-%s-1" % SESS8, _read(elsewhere))

    def test_historical_backlog_without_profile_ok(self):
        hs, hi = "Historical entry old style", "Pre-mandation record"
        self.tree.write_backlog(_backlog_entry(
            "BLG-%s-1" % SESS8, hs, hi, with_profile=False))
        self.tree.write_consensus(SID, _consensus(_err_item(
            summary=hs, impact=hi)))
        rc, out, _ = _run(self.tree, SID)
        self.assertEqual(rc, 0)
        self.assertIn("skip (exact duplicate of BLG-%s-1):" % SESS8, out)
        self.tree.write_consensus(SID, _consensus(_err_item(
            n=2, summary="Fresh profiled entry",
            impact="Post-history promotion")))
        rc, out, _ = _run(self.tree, SID)
        self.assertEqual(rc, 0)
        self.assertIn("appended BLG-%s-2:" % SESS8, out)

    def test_profile_universal_and_host_accepted(self):
        self.tree.write_consensus(
            SID, _consensus(_item(profile="universal"),
                            _err_item(n=2, profile="docassist",
                                      summary="Host profile item",
                                      impact="Docassist origin")))
        rc, _, _ = _run(self.tree, SID)
        self.assertEqual(rc, 0)
        body = self.tree.read_backlog()
        self.assertIn("- profile: universal", body)
        self.assertIn("- profile: docassist", body)


# ---------------------------------------------------------------------------
# 7. CLI as a real subprocess (sys.executable, temp tree)
# ---------------------------------------------------------------------------


class CliSubprocess(unittest.TestCase):
    def setUp(self):
        self.tree = _Tree()
        self.addCleanup(self.tree.close)

    def test_happy_path(self):
        self.tree.write_consensus(SID, _consensus(_item()))
        proc = _cli(*self.tree.cli_argv)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("appended BLG-%s-1:" % SESS8, proc.stdout)
        self.assertIn("## BLG-%s-1" % SESS8, self.tree.read_backlog())

    def test_near_dup_exit_one(self):
        self.tree.write_consensus(SID, _consensus(_item()))
        _cli(*self.tree.cli_argv)
        self.tree.write_consensus(SID, _consensus(_err_item(
            summary=NEAR_S, impact=NEAR_I, review="review-near",
            subjects="SUBJ-005", severity="medium")))
        proc = _cli(*self.tree.cli_argv)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("DEDUP-CANDIDATE", proc.stdout)

    def test_missing_consensus_exit_two(self):
        self.tree.session("sess-xxxx0000")
        proc = _cli("--session-dir",
                    os.path.join(self.tree.root, "sessions", "sess-xxxx0000"),
                    "--backlog-file", self.tree.backlog)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("ERROR:", proc.stderr)

    def test_missing_required_args_exit_two(self):
        for argv in (("--backlog-file", "b"), ("--session-dir", "/nope")):
            with self.subTest(argv=argv):
                proc = _cli(*argv)
                self.assertEqual(proc.returncode, 2,
                                 proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()