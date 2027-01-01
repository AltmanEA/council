"""Contract tests for the ``classify-bump`` module (facade ``tools/classify_bump.py``
+ private package ``tools/classify_bump_lib/``).

Written from the module contract (``## classify-bump`` in decomposition
contracts, delivered as quoted data in the cycle prompt) and target task T6.
Unittest only; deterministic; temp dirs only; no network; no real-clock
dependence. Layout import: ``tools/`` on ``sys.path``, top-level
``import classify_bump`` — works on the PRE-CHANGE monolith (collection never
errors); the module-layout invariants are REQUIRED RED on the monolith and pass
after the rewrite, while the behaviour tests pin the preserved contract on both.
Fixture corpus copies are normalized to LF before manifest generation (host
checkout is CRLF via core.autocrlf; behaviour must not depend on it).
Banned-token names are built by concatenation so this file never carries a
literal occurrence.
"""
import ast
import hashlib
import inspect
import io
import json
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

import classify_bump
import gen_manifest

HERE = os.path.dirname(os.path.abspath(__file__))
FACADE = os.path.join(os.path.dirname(HERE), "tools", "classify_bump.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "classify_bump_lib")
CORPUS = os.path.join(HERE, "fixtures", "classify_bump", "corpus")

#: Banned dynamic-loading tokens, built by concatenation (never literal).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]

RESULT_KEYS = {"id", "verdict", "ambiguous", "escalated",
               "rules_triggered", "warnings", "escalation"}
LOG_KEYS = {"ts", "id", "verdict", "ambiguous", "escalated", "rules_triggered"}

MIXED = [("Stage C fixture target document for the version-bump classifier.",
          "Wholly unrelated sentences about watering gardens and migrating "
          "birds."),
         ("This appendix holds filler prose used for typo-fix patch "
          "classification and nothing else of substance.",
          "Brand-new appended sentence about other topics.")]
APPENDIX_LINE = "\n## Another Section\n\nMore inserted content here.\n"


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _copy_corpus():
    """Fresh temp copy of the fixture corpus, LF-normalized + manifest written."""
    d = tempfile.mkdtemp()
    root = os.path.join(d, "repo")
    for dirpath, _dirs, names in os.walk(CORPUS):
        for name in names:
            src = os.path.join(dirpath, name)
            dst = os.path.join(root, os.path.relpath(src, CORPUS))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(src, "rb") as fin, open(dst, "wb") as fout:
                fout.write(fin.read().replace(b"\r\n", b"\n"))
    assert gen_manifest.main(["--root", root, "--write"]) == 0
    return root


def _disk(root, doc_id="alpha"):
    return _read(os.path.join(root, "docs", "en", doc_id, "index.md"))


def _mutate(text):
    for old, new in MIXED:
        text = text.replace(old, new)
    return text + APPENDIX_LINE


def _cand(root, text):
    fd, path = tempfile.mkstemp(suffix=".md")
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return path


def _main(root, *argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = classify_bump.main(["--root", root, *argv])
    return rc, out.getvalue(), err.getvalue()


def _logfile(total, escalated):
    path = os.path.join(tempfile.mkdtemp(), "log.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for i in range(total):
            fh.write(json.dumps({"ts": "2026-11-13T00:00:00+00:00",
                                 "id": f"doc{i}", "verdict": "minor",
                                 "ambiguous": False, "escalated": i < escalated,
                                 "rules_triggered": ["x"]}) + "\n")
    return path


def _cli(*argv, cwd=None, stdin=None):
    return subprocess.run([sys.executable, FACADE, *argv], cwd=cwd,
                          input=stdin, capture_output=True, text=True,
                          encoding="utf-8")


def _hash_docs(root):
    base, out = os.path.join(root, "docs"), {}
    for dirpath, _dirs, names in os.walk(base):
        for name in sorted(names):
            p = os.path.join(dirpath, name)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = hashlib.sha256(fh.read()).hexdigest()
    return out


# ---------------------------------------------------------------------------
# 1. Module layout (REQUIRED RED on the pre-change monolith)
# ---------------------------------------------------------------------------


class ModuleLayout(unittest.TestCase):
    def test_private_package_exists_beside_facade(self):
        self.assertTrue(os.path.isdir(LIB_DIR), "private package missing")
        self.assertTrue(os.path.isfile(os.path.join(LIB_DIR, "__init__.py")))

    def test_facade_has_no_inline_definitions(self):
        for node in ast.parse(_read(FACADE)).body:
            self.assertNotIsInstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                "facade must be a thin re-export module: line %s"
                % getattr(node, "lineno", "?"))

    def test_no_banned_dynamic_loading_tokens_in_owned_py(self):
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED) + r")\b")
        sources = {"test": _read(os.path.abspath(__file__))}
        if os.path.isdir(LIB_DIR):
            sources["facade"] = _read(FACADE)
            sources.update({"lib:" + n: _read(os.path.join(LIB_DIR, n))
                            for n in sorted(os.listdir(LIB_DIR))
                            if n.endswith(".py")})
        else:
            self.skipTest("banned-token scan applies to owned files "
                          "(facade + lib) that do not exist pre-change")
        for label, src in sources.items():
            self.assertIsNone(pattern.search(src), f"{label}: banned token found")

    def test_lib_modules_import_only_facades_and_own_package(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("pre-change monolith")
        banned = {"docmeta_lib", "gen_manifest_lib", "check_docs_lib",
                  "check_protocol_lib", "tests_helpers_lib", "bump_version_lib"}
        for name in sorted(os.listdir(LIB_DIR)):
            if not name.endswith(".py"):
                continue
            for node in ast.walk(ast.parse(_read(os.path.join(LIB_DIR, name)))):
                mods = ([node.module or ""] if isinstance(node, ast.ImportFrom) else [])
                mods += [a.name for a in node.names] if isinstance(node, ast.Import) else []
                for mod in mods:
                    if mod == "":
                        continue  # relative import stays inside the package
                    root_name = mod.split(".")[0]
                    self.assertTrue(
                        root_name == "classify_bump_lib" or root_name not in banned,
                        f"{name}: internal import of {mod!r} is forbidden")


# ---------------------------------------------------------------------------
# 2. Public surface
# ---------------------------------------------------------------------------


class PublicSurface(unittest.TestCase):
    def test_all_exact(self):
        self.assertEqual(classify_bump.__all__,
                         ["ClassifyError", "classify", "report", "main"])

    def test_classify_error_subclasses_exception(self):
        self.assertTrue(issubclass(classify_bump.ClassifyError, Exception))

    def test_callables_present(self):
        for name in classify_bump.__all__:
            self.assertTrue(callable(getattr(classify_bump, name)), name)

    def test_public_constants_exact_values(self):
        self.assertEqual(classify_bump.TOKEN_OVERLAP_MIN, 0.85)
        self.assertEqual(classify_bump.ESCALATION_RATE_MAX, 0.20)
        self.assertEqual(classify_bump.LOG_REL,
                         os.path.join("tools", "state", "classify_log.jsonl"))
        self.assertEqual(classify_bump.LOG_REL.replace(os.sep, "/"),
                         "tools/state/classify_log.jsonl")

    def test_facade_module_attributes_exist(self):
        for name in ("check_docs", "docmeta", "gen_manifest", "tests_helpers"):
            self.assertTrue(hasattr(classify_bump, name), name)


# ---------------------------------------------------------------------------
# 3. Signatures and CLI help
# ---------------------------------------------------------------------------


def _params(fn):
    return [p.name for p in inspect.signature(fn).parameters.values()]


class Signatures(unittest.TestCase):
    def test_signature_params(self):
        self.assertEqual(_params(classify_bump.classify), ["root", "doc_id", "candidate_text"])
        self.assertEqual(_params(classify_bump.report), ["log_path", "json_mode"])
        self.assertEqual(_params(classify_bump.main), ["argv"])

    def test_help_exits_zero_subprocess(self):
        proc = _cli("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)


# ---------------------------------------------------------------------------
# 4. Classifier rules on the temp fixture corpus
# ---------------------------------------------------------------------------


class ClassifierRules(unittest.TestCase):
    def test_identical_is_none(self):
        root = _copy_corpus()
        result = classify_bump.classify(root, "alpha", _disk(root))
        self.assertEqual(result["verdict"], "none")
        self.assertEqual(set(result), RESULT_KEYS)
        self.assertFalse(result["escalated"])
        self.assertIsNone(result["escalation"])

    def test_typo_replacement_is_patch(self):
        root = _copy_corpus()
        cand = _disk(root).replace("typo-fix patch classification",
                                   "typo-fix patch classificationX")
        result = classify_bump.classify(root, "alpha", cand)
        self.assertEqual(result["verdict"], "patch")
        self.assertEqual(result["rules_triggered"], ["token-overlap-patch"])
        self.assertFalse(result["ambiguous"])
        self.assertFalse(result["escalated"])
        self.assertIsNone(result["escalation"])

    def test_appended_section_is_minor(self):
        root = _copy_corpus()
        cand = _disk(root) + ("\n## New Section\n\nSome new prose content added "
                              "for the structural minor classification path.\n")
        result = classify_bump.classify(root, "alpha", cand)
        self.assertEqual(result["verdict"], "minor")
        self.assertEqual(result["rules_triggered"], ["structural-minor"])
        self.assertFalse(result["ambiguous"])
        self.assertFalse(result["escalated"])

    def test_external_referenced_heading_removed_is_major(self):
        root = _copy_corpus()
        self.assertIn("§Governance Rules", _disk(root, "beta"))
        result = classify_bump.classify(
            root, "alpha", _disk(root).replace("## Governance Rules\n", ""))
        self.assertEqual(result["verdict"], "major")
        self.assertIn("external-heading-removed", result["rules_triggered"])
        self.assertTrue(result["escalated"])
        self.assertEqual(set(result["escalation"]), {"options", "recommendation"})

    def test_required_key_removed_is_major(self):
        root = _copy_corpus()
        result = classify_bump.classify(
            root, "alpha", _disk(root).replace("Status: draft\n", ""))
        self.assertEqual(result["verdict"], "major")
        self.assertIn("required-key-removed", result["rules_triggered"])
        self.assertTrue(result["escalated"])

    def test_abstraction_changed_is_major(self):
        root = _copy_corpus()
        result = classify_bump.classify(
            root, "alpha",
            _disk(root).replace("Abstraction: protocol", "Abstraction: reference"))
        self.assertEqual(result["verdict"], "major")
        self.assertIn("abstraction-changed", result["rules_triggered"])
        self.assertTrue(result["escalated"])

    def test_frontmatter_touch_never_patch(self):
        root = _copy_corpus()
        result = classify_bump.classify(
            root, "alpha",
            _disk(root).replace("Version: 0.2.0-draft", "Version: 0.3.0"))
        self.assertNotEqual(result["verdict"], "patch")

    def test_heading_touch_never_patch(self):
        root = _copy_corpus()
        result = classify_bump.classify(
            root, "alpha", _disk(root).replace("## Purpose", "## Purpose and Scope"))
        self.assertNotEqual(result["verdict"], "patch")

    def test_marker_line_touch_never_patch(self):
        root = _copy_corpus()
        old = "- alpha\n\nSee `docs/en/alpha/index.md` §Governance Rules for " \
              "the approval gate, and\n"
        self.assertIn(old, _disk(root, "beta"))
        result = classify_bump.classify(
            root, "beta",
            _disk(root, "beta").replace("- alpha\n", "* alpha\n"))
        self.assertNotEqual(result["verdict"], "patch")

    def test_mixed_dirty_diff_is_ambiguous_minor(self):
        root = _copy_corpus()
        result = classify_bump.classify(root, "alpha", _mutate(_disk(root)))
        self.assertEqual(result["verdict"], "minor")
        self.assertTrue(result["ambiguous"])
        self.assertEqual(result["rules_triggered"], ["ambiguous-default-minor"])
        self.assertTrue(result["escalated"])
        joined = " ".join(result["warnings"])
        self.assertIn("§7.5", joined)
        self.assertIn("never silent patch", joined)
        self.assertEqual(set(result["escalation"]), {"options", "recommendation"})
        self.assertTrue(result["escalation"]["options"])
        self.assertTrue(result["escalation"]["recommendation"])


class GuideSkip(unittest.TestCase):
    """Manifest entry type guide -> skipped-guide, kind None, no log, exit 0."""

    @staticmethod
    def _root():
        root = os.path.join(tempfile.mkdtemp(), "repo")
        doc = ("# My Guide\nid: my-guide\ntitle: My Guide\nVersion: 1.0.0\n"
               "Status: draft\nAbstraction: reference\n"
               "changelog-path: CHANGELOGS/my-guide.changes.md\n\n"
               "## Purpose\n\nGuide content.\n")
        for rel in ("docs/guide/my-guide/index.md", "CHANGELOGS/my-guide.changes.md"):
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(doc)
        assert gen_manifest.main(["--root", root, "--write"]) == 0
        entries, errors = gen_manifest.build_entries(root)
        assert not errors and any(e["id"] == "my-guide" and e["type"] == "guide"
                                  for e in entries)
        return root, doc

    def test_classify_returns_skipped_guide(self):
        root, doc = self._root()
        result = classify_bump.classify(
            root, "my-guide", doc.replace("## Purpose", "## Purpose and Scope"))
        self.assertEqual(result["verdict"], "skipped-guide")
        self.assertIsNone(result["kind"])
        self.assertFalse(result["escalated"])

    def test_cli_guide_skip_exit_0_no_log(self):
        root, doc = self._root()
        log = os.path.join(tempfile.mkdtemp(), "classify_log.jsonl")
        rc, out, err = _main(root, "--id", "my-guide", "--candidate", "-",
                             "--json", "--log", log)
        self.assertEqual(rc, 0, err)
        self.assertEqual(json.loads(out)["verdict"], "skipped-guide")
        self.assertFalse(os.path.exists(log))


# ---------------------------------------------------------------------------
# 5. Error model
# ---------------------------------------------------------------------------


class ErrorModel(unittest.TestCase):
    def test_classify_unknown_id_raises(self):
        root = _copy_corpus()
        with self.assertRaises(classify_bump.ClassifyError):
            classify_bump.classify(root, "nonexistent", _disk(root))

    def test_classify_missing_h1_raises(self):
        root = _copy_corpus()
        text = _disk(root).replace("# Alpha Document\n", "")
        text += "\n## Extra Section\n\nProse added so it is not identical.\n"
        with self.assertRaises(classify_bump.ClassifyError) as ctx:
            classify_bump.classify(root, "alpha", text)
        self.assertIn("H1", str(ctx.exception))

    def test_classify_unreadable_manifest_path_raises(self):
        root = _copy_corpus()
        os.remove(os.path.join(root, "docs", "en", "alpha", "index.md"))
        with self.assertRaises((classify_bump.ClassifyError, OSError)):
            classify_bump.classify(root, "alpha", _disk(root) + "\nx\n")

    def test_broken_candidate_rc2_stderr_error_prefix(self):
        root = _copy_corpus()
        text = _disk(root).replace("# Alpha Document\n", "")
        text += "\n## Extra Section\n\nProse added so it is not identical.\n"
        rc, _, err = _main(root, "--id", "alpha",
                           "--candidate", _cand(root, text), "--no-log")
        self.assertEqual(rc, 2)
        self.assertIn("H1", err)
        self.assertTrue(err.startswith("ERROR: "))

    def test_missing_id_or_candidate_exact_stderr(self):
        root = _copy_corpus()
        for argv in ([], ["--id", "alpha"], ["--candidate", "/dev/null"]):
            rc, _, err = _main(root, *argv)
            self.assertEqual(rc, 2, argv)
            self.assertEqual(err, "ERROR: --id and --candidate are required "
                                  "(except --report mode)\n")

    def test_unreadable_candidate_rc2_stderr_contains(self):
        root = _copy_corpus()
        missing = os.path.join(tempfile.mkdtemp(), "missing.md")
        rc, _, err = _main(root, "--id", "alpha", "--candidate", missing)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR: cannot read candidate", err)


# ---------------------------------------------------------------------------
# 6. Decision log and report gate
# ---------------------------------------------------------------------------


class DecisionLog(unittest.TestCase):
    def test_classification_appends_exactly_one_record(self):
        root = _copy_corpus()
        log = os.path.join(tempfile.mkdtemp(), "nested", "log.jsonl")
        rc, _, err = _main(root, "--id", "alpha", "--candidate",
                           _cand(root, _mutate(_disk(root))), "--log", log)
        self.assertEqual(rc, 0, err)
        rec = json.loads(_read(log))
        self.assertEqual(set(rec), LOG_KEYS)
        self.assertEqual(rec["id"], "alpha")
        self.assertEqual(rec["verdict"], "minor")
        self.assertTrue(rec["ambiguous"])
        self.assertTrue(rec["escalated"])
        self.assertIn("T", rec["ts"])

    def test_no_log_writes_nothing(self):
        root = _copy_corpus()
        log = os.path.join(tempfile.mkdtemp(), "log.jsonl")
        rc, _, err = _main(root, "--id", "alpha", "--candidate",
                           _cand(root, _disk(root) + "\n## X\n\nProse.\n"),
                           "--no-log", "--log", log)
        self.assertEqual(rc, 0, err)
        self.assertFalse(os.path.exists(log))

    def test_identical_and_report_write_nothing(self):
        root = _copy_corpus()
        log = os.path.join(tempfile.mkdtemp(), "log.jsonl")
        rc, _, err = _main(root, "--id", "alpha", "--candidate",
                           _cand(root, _disk(root)), "--log", log)
        self.assertEqual(rc, 0, err)
        self.assertFalse(os.path.exists(log))
        log2 = _logfile(10, 3)
        rc, _, err = _main(root, "--report", "--log", log2, "--json")
        self.assertEqual(rc, 3)
        self.assertEqual(_read(log2).count("\n"), 10)


class ReportGate(unittest.TestCase):
    def test_strict_gate_boundary(self):
        within = _logfile(10, 1)
        rc, out, _ = _main(_copy_corpus(), "--report", "--log", within)
        self.assertEqual(rc, 0)
        self.assertNotIn("classifier requires redesign", out)
        exceeded = _logfile(10, 3)
        rc, out, _ = _main(_copy_corpus(), "--report", "--log", exceeded)
        self.assertEqual(rc, 3)
        self.assertIn("classifier requires redesign", out)
        self.assertIn("total: 10", out)
        self.assertIn("escalated: 3", out)

    def test_report_json_shape_sorted_keys(self):
        log = _logfile(10, 3)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = classify_bump.report(log, json_mode=True)
        self.assertEqual(rc, 3)
        data = json.loads(out.getvalue())
        self.assertEqual(set(data), {"total", "escalated", "escalation_rate",
                                     "requires_redesign"})
        self.assertEqual(list(data), sorted(data))
        self.assertEqual(data["total"], 10)
        self.assertEqual(data["escalated"], 3)
        self.assertAlmostEqual(data["escalation_rate"], 0.3)
        self.assertTrue(data["requires_redesign"])

    def test_missing_log_is_empty_report(self):
        missing = os.path.join(tempfile.mkdtemp(), "none.jsonl")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = classify_bump.report(missing)
        self.assertEqual(rc, 0)
        self.assertIn("total: 0", out.getvalue())

    def test_malformed_line_ignored_with_warning(self):
        log = _logfile(2, 0)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("this is not json\n")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = classify_bump.report(log)
        self.assertEqual(rc, 0)
        self.assertIn(f"WARNING: {log}:3: malformed log line ignored", err.getvalue())
        self.assertIn("total: 2", out.getvalue())


# ---------------------------------------------------------------------------
# 7. CLI as a real subprocess
# ---------------------------------------------------------------------------


class CliSubprocess(unittest.TestCase):
    def test_stdin_classification_json_zero_and_readonly_docs(self):
        root = _copy_corpus()
        before = _hash_docs(root)
        log = os.path.join(tempfile.mkdtemp(), "log.jsonl")
        proc = _cli("--root", root, "--id", "alpha", "--candidate", "-",
                    "--json", "--log", log,
                    stdin=_disk(root).replace("typo-fix patch classification",
                                              "typo-fix patch classificationX"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["verdict"], "patch")
        self.assertEqual(_hash_docs(root), before)
        self.assertEqual(len(_read(log).splitlines()), 1)

    def test_refusal_rc2_and_gate_rc3(self):
        root = _copy_corpus()
        before = _hash_docs(root)
        proc = _cli("--root", root, "--id", "nonexistent", "--candidate", "-")
        self.assertEqual(proc.returncode, 2)
        self.assertTrue(proc.stderr.startswith("ERROR: "))
        log = _logfile(10, 3)
        proc = _cli("--root", root, "--report", "--log", log, "--json")
        self.assertEqual(proc.returncode, 3)
        self.assertTrue(json.loads(proc.stdout)["requires_redesign"])
        self.assertEqual(_hash_docs(root), before)


# ---------------------------------------------------------------------------
# 8. Invariants
# ---------------------------------------------------------------------------


class Invariants(unittest.TestCase):
    def test_json_output_deterministic_across_runs(self):
        root = _copy_corpus()
        cand = _cand(root, _disk(root).replace(
            "typo-fix patch classification", "typo-fix patch classificationX"))
        rc1, out1, err1 = _main(root, "--id", "alpha", "--candidate", cand,
                                "--json", "--no-log")
        rc2, out2, err2 = _main(root, "--id", "alpha", "--candidate", cand,
                                "--json", "--no-log")
        self.assertEqual((rc1, err1), (rc2, err2))
        self.assertEqual(rc1, 0, err1)
        self.assertEqual(out1, out2)
        data = json.loads(out1)
        self.assertEqual(set(data), RESULT_KEYS)
        self.assertEqual(data["verdict"], "patch")
        self.assertIsNone(data["escalation"])

    def test_version_line_cast_is_not_required_key_major(self):
        root = _copy_corpus()
        result = classify_bump.classify(
            root, "alpha",
            _disk(root).replace("Version: 0.2.0-draft", "Version: 0.3.0"))
        self.assertNotIn("required-key-removed", result["rules_triggered"])
        self.assertNotEqual(result["verdict"], "major")

    def test_guide_skip_out_of_report_accounting(self):
        root = _copy_corpus()
        log = _logfile(4, 0)
        before = _read(log)
        guide, doc = GuideSkip._root()
        rc, _, err = _main(guide, "--id", "my-guide", "--candidate", "-",
                           "--log", log)
        self.assertEqual(rc, 0, err)
        self.assertEqual(_read(log), before)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = classify_bump.report(log, json_mode=True)
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out.getvalue())["total"], 4)


if __name__ == "__main__":
    unittest.main()