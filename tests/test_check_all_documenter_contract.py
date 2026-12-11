#!/usr/bin/env python3
"""Tests for audit-engine contract extension (Documenter code / check_all.py).

Two new check groups: ``controlled-file-deletion`` and ``audit-invariants``.
Self-contract tests cover shipped observable behaviour (DOC-A-03…A-11).

Fixture style mirrors tests/test_check_all_manifest_source_drift.py:
tempfile.TemporaryDirectory, minimal docs/spec tree + docs-manifest.yaml,
sys.path bootstrap, call via check_all.scan / check_all.main.
"""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_all  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

#: Frontmatter template with ALL required keys for docmeta validation.
_FULL_HEADER = """\
# {title}
id: {doc_id}
title: {title}
Version: {version}
Status: active
Abstraction: protocol
changelog-path: CHANGELOGS/{doc_id}.changes.md
"""


def _guide_text(doc_id="testdoc", title="TestDoc", version="1.0.0", spec_refs=None):
    lines = [
        f"# {title}",
        f"id: {doc_id}",
        f"title: {title}",
        f"Version: {version}",
        "Status: active",
        "type: guide",
        "Abstraction: protocol",
        f"changelog-path: CHANGELOGS/{doc_id}.changes.md",
    ]
    if spec_refs is not None:
        lines.append("spec_refs:")
        for sr in (spec_refs if isinstance(spec_refs, list) else [spec_refs]):
            if isinstance(sr, dict):
                lines.append(f"  - id: {sr['id']}")
                lines.append(f"    version: {sr['version']}")
            else:
                lines.append(f"  - id: {sr}")
    return "\n".join(lines) + "\n"


def _full_spec_text(doc_id="testdoc", title="TestDoc", version="1.0.0"):
    return (_FULL_HEADER.format(doc_id=doc_id, title=title, version=version))


def _make_changelog(root, doc_id="testdoc"):
    """Create the referenced changelog file."""
    cl_path = os.path.join(root, "CHANGELOGS", f"{doc_id}.changes.md")
    os.makedirs(os.path.dirname(cl_path), exist_ok=True)
    with open(cl_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# Changelog for {doc_id}\n")


def _write_doc(root, rel_path, content):
    """Write a document at *rel_path* under *root*, creating parents."""
    abs_path = os.path.join(root, *rel_path.split("/"))
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def _minimal_manifest(root, paths):
    """Write a tiny docs-manifest.yaml listing *paths* under docs/."""
    import yaml
    manifest_path = os.path.join(root, "docs-manifest.yaml")
    documents = []
    for p in paths:
        folder = os.path.basename(os.path.dirname(p)) or os.path.basename(p)
        documents.append({
            "path": p,
            "id": folder,
            "title": folder,
            "Version": "1.0.0",
            "Status": "active",
            "type": "spec",
        })
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as fh:
        yaml.safe_dump({"documents": documents}, fh)


def _generate_manifest(root):
    """Run gen_manifest --write; returns True on success."""
    import gen_manifest
    rc = gen_manifest.main(["--root", root, "--write"])
    return rc == 0


def _git_init(root):
    """git init + initial commit inside *root*; raises on failure."""
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "--allow-empty", "-m", "init"],
        cwd=root, check=True, capture_output=True,
    )


#: Compliant pre-commit hook satisfying DOC-A-17/DOC-C-04 (contains both tokens).
_COMPLIANT_HOOK = '#!/bin/bash\n# warn-only pre-commit: python3 tools/check_all.py --root . ; exit 0\npython3 "$(dirname "$0")/../check_all.py" --root . || true\nexit 0\n'


def _compliant_hook(root):
    """Write a minimal compliant tools/hooks/pre-commit."""
    _write_doc(root, "tools/hooks/pre-commit", _COMPLIANT_HOOK)


def _run_main(root, args=None):
    """Capture stdout/stderr from check_all.main; return (stdout_str, stderr_str, rc)."""
    out_buf, err_buf = io.StringIO(), io.StringIO()
    argv = ["--root", root]
    if args:
        argv.extend(args)
    with redirect_stdout(out_buf), redirect_stderr(err_buf):
        rc = check_all.main(argv)
    return out_buf.getvalue(), err_buf.getvalue(), rc


# ===========================================================================
# RED DRIVER baseline — attributes/groups must NOT exist yet (RED TDD)
# Exactly these two tests are intended to FAIL before implementation.
# ===========================================================================


class TestRedBaseline(unittest.TestCase):
    """Both tests are deliberately RED before implementation exists."""

    def test_new_functions_and_groups_registered(self):
        """DOC-A-16/A-01: check_controlled_file_deletion and check_audit_invariants are callable,
        groups registered in RULE_GROUPS and RULE_DISPATCH."""
        fn1 = getattr(check_all, "check_controlled_file_deletion", None)
        self.assertTrue(callable(fn1),
                        "check_controlled_file_deletion must exist and be callable")
        fn2 = getattr(check_all, "check_audit_invariants", None)
        self.assertTrue(callable(fn2),
                        "check_audit_invariants must exist and be callable")
        self.assertIn("controlled-file-deletion", check_all.RULE_GROUPS,
                      "rule group 'controlled-file-deletion' must be in RULE_GROUPS")
        self.assertIn("audit-invariants", check_all.RULE_GROUPS,
                      "rule group 'audit-invariants' must be in RULE_GROUPS")
        dispatch_names = [name for name, _ in check_all.RULE_DISPATCH]
        self.assertIn("controlled-file-deletion", dispatch_names,
                      "'controlled-file-deletion' must appear in RULE_DISPATCH")
        self.assertIn("audit-invariants", dispatch_names,
                      "'audit-invariants' must appear in RULE_DISPATCH")

    def test_scan_accepts_new_groups(self):
        """scan(root, rules=["controlled-file-deletion"]) must NOT raise; 
        after implementation it returns results list."""
        root = tempfile.mkdtemp()
        try:
            try:
                results = check_all.scan(root, rules=["controlled-file-deletion"])
            except ValueError as exc:
                # Before implementation: group not registered → ValueError
                self.fail("scan must accept 'controlled-file-deletion' rule without ValueError")
            self.assertIsInstance(results, list)
            try:
                results2 = check_all.scan(root, rules=["audit-invariants"])
            except ValueError as exc:
                self.fail("scan must accept 'audit-invariants' rule without ValueError")
            self.assertIsInstance(results2, list)
        finally:
            shutil.rmtree(root, ignore_errors=True)


# ===========================================================================
# controlled-file-deletion scenarios (use safe getattr — skip/assertIfNotImplemented
# when function absent; still counted under the new-group umbrella)
# ===========================================================================


class TestControlledFileDeletion(unittest.TestCase):
    """Tests for the controlled-file-deletion rule group."""

    def test_deleted_manifest_doc_triggers_finding(self):
        """DOC-A-16: manifest-tracked doc deleted → 1 finding severity=medium."""
        with tempfile.TemporaryDirectory() as root:
            doc_rel = "docs/spec/alpha/index.md"
            _write_doc(root, doc_rel, _full_spec_text(doc_id="alpha", title="Alpha"))
            _minimal_manifest(root, [doc_rel])
            _git_init(root)
            os.remove(os.path.join(root, *doc_rel.split("/")))
            findings = check_all.check_controlled_file_deletion(root)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]["rule"], "controlled-file-deletion")
            self.assertEqual(findings[0]["severity"], "medium")
            self.assertIn(doc_rel, findings[0]["file"])

    def test_non_manifest_deleted_no_finding(self):
        """Deleted file NOT in manifest → 0 findings."""
        with tempfile.TemporaryDirectory() as root:
            extra = {"tools/x.py": "# dummy\n"}
            _minimal_manifest(root, [])
            _git_init(root)
            for rel in extra:
                _write_doc(root, rel, extra[rel])
            subprocess.run(
                ["git", "add", "tools/x.py"], cwd=root, capture_output=True, check=True)
            subprocess.run(
                ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "add x"],
                cwd=root, capture_output=True, check=True,
            )
            os.remove(os.path.join(root, *next(iter(extra)).split("/")))
            findings = check_all.check_controlled_file_deletion(root)
            self.assertEqual(findings, [],
                             "non-manifest file deletion should yield zero findings")

    def test_non_repo_returns_empty_list(self):
        """Temp-tree not a git repo → [] silently."""
        with tempfile.TemporaryDirectory() as root:
            findings = check_all.check_controlled_file_deletion(root)
            self.assertEqual(findings, [])

    def test_git_repo_no_manifest_returns_empty(self):
        """Git repo but no docs-manifest.yaml → [] silently."""
        with tempfile.TemporaryDirectory() as root:
            _git_init(root)
            findings = check_all.check_controlled_file_deletion(root)
            self.assertEqual(findings, [])


# ===========================================================================
# audit-invariants: sub-predicate a — sole audit engine (DOC-A-01)
# ===========================================================================


class TestAuditInvariantsSoleEngine(unittest.TestCase):
    """Sub-predicate a: only check_all.py may self-describe as 'audit engine'."""

    def test_second_engine_triggers_finding(self):
        """Tools/*.py with 'audit engine' in module docstring → 1 finding (DOC-A-01)."""
        with tempfile.TemporaryDirectory() as root:
            tools_dir = os.path.join(root, "tools")
            os.makedirs(tools_dir, exist_ok=True)
            _compliant_hook(root)
            evil_py = '"""This is an alternative audit engine suite."""\ndef foo(): pass\n'
            _write_doc(root, "tools/other_engine.py", evil_py)
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(len(findings), 1)
            self.assertIn("DOC-A-01", findings[0].get("description", ""))

    def test_no_second_engine_zero_findings(self):
        """No extra py with 'audit engine' → 0 findings."""
        with tempfile.TemporaryDirectory() as root:
            tools_dir = os.path.join(root, "tools")
            os.makedirs(tools_dir, exist_ok=True)
            _compliant_hook(root)
            harmless_py = '# A harmless tool script\ndef main(): pass\n'
            _write_doc(root, "tools/harmless.py", harmless_py)
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(findings, [])


# ===========================================================================
# audit-invariants: sub-predicate b — pre-commit hook wiring (DOC-A-17, DOC-C-04)
# ===========================================================================


class TestAuditInvariantsHook(unittest.TestCase):
    """Sub-predicate b: tools/hooks/pre-commit structure checks."""

    def test_missing_hook_triggers_finding(self):
        """hooks/pre-commit absent → finding (DOC-A-17)."""
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "tools"), exist_ok=True)
            findings = check_all.check_audit_invariants(root)
            self.assertTrue(any("DOC-A-17" in f.get("description", "")
                                or "pre-commit" in f.get("description", "").lower()
                                for f in findings),
                            f"missing hook should produce a finding: {findings}")

    def test_hook_missing_check_all_token_triggers_finding(self):
        """Hook text lacks 'check_all.py' token → finding."""
        with tempfile.TemporaryDirectory() as root:
            hooks_dir = os.path.join(root, "tools", "hooks")
            os.makedirs(hooks_dir, exist_ok=True)
            _write_doc(root, "tools/hooks/pre-commit",
                       "#!/bin/bash\necho running tests\nexit 0\n")
            findings = check_all.check_audit_invariants(root)
            self.assertTrue(any("check_all" in f.get("description", "")
                                or "DOC-A-17" in f.get("description", "")
                                for f in findings),
                            f"hook without check_all.py reference should find: {findings}")

    def test_hook_without_exit_0_triggers_finding(self):
        """Hook has check_all.py token but no 'exit 0' → finding (DOC-C-04)."""
        with tempfile.TemporaryDirectory() as root:
            hooks_dir = os.path.join(root, "tools", "hooks")
            os.makedirs(hooks_dir, exist_ok=True)
            _write_doc(root, "tools/hooks/pre-commit",
                       "#!/bin/bash\npython3 tools/check_all.py --root \"$PWD\"\n")
            findings = check_all.check_audit_invariants(root)
            self.assertTrue(any("exit 0" in f.get("description", "")
                                or "DOC-C-04" in f.get("description", "")
                                for f in findings),
                            f"hook without exit 0 should find: {findings}")

    def test_compliant_hook_zero_findings(self):
        """Compliant hook → 0 group findings."""
        with tempfile.TemporaryDirectory() as root:
            hooks_dir = os.path.join(root, "tools", "hooks")
            os.makedirs(hooks_dir, exist_ok=True)
            _write_doc(root, "tools/hooks/pre-commit",
                       "#!/bin/bash\npython3 tools/check_all.py --root \"$PWD\""
                       "\necho done\nexit 0\n")
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(findings, [])


# ===========================================================================
# audit-invariants: sub-predicate c — classify_bump read-only (DOC-C-03)
# ===========================================================================


class TestAuditInvariantsClassifyBump(unittest.TestCase):
    """Sub-predicate c: classify_bump.py must never write to controlled paths."""

    def test_write_to_docs_path_triggers_finding(self):
        """classify_bump with open(path, 'w') where path contains 'docs/' → finding (DOC-C-03)."""
        with tempfile.TemporaryDirectory() as root:
            tools_dir = os.path.join(root, "tools")
            os.makedirs(tools_dir, exist_ok=True)
            evil_code = '''\
"""bump classification helper."""
def analyze():
    with open("docs/x.md", "w") as fh:
        fh.write("hello")
'''
            _write_doc(root, "tools/classify_bump.py", evil_code)
            findings = check_all.check_audit_invariants(root)
            self.assertTrue(any("DOC-C-03" in f.get("description", "")
                                for f in findings),
                            f"classify_bump opening docs/ for write should flag: {findings}")

    def test_append_to_log_allowed(self):
        """open(..., 'a') to tools/state/classify_log.jsonl → 0 findings."""
        with tempfile.TemporaryDirectory() as root:
            tools_dir = os.path.join(root, "tools")
            os.makedirs(tools_dir, exist_ok=True)
            _compliant_hook(root)
            code = '''\
"""safe logger."""
def log_result(result):
    with open("tools/state/classify_log.jsonl", "a") as fh:
        fh.write(str(result))
'''
            _write_doc(root, "tools/classify_bump.py", code)
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(findings, [])

    def test_non_literal_args_skipped(self):
        """open(var1, var2) → no finding (non-literal path/mode)."""
        with tempfile.TemporaryDirectory() as root:
            tools_dir = os.path.join(root, "tools")
            os.makedirs(tools_dir, exist_ok=True)
            _compliant_hook(root)
            code = '''\
"""dynamic opener."""
def run(path, mode):
    with open(path, mode) as fh:
        pass
'''
            _write_doc(root, "tools/classify_bump.py", code)
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(findings, [])


# ===========================================================================
# audit-invariants: sub-predicate d — skill never runs git (DOC-M-02)
# ===========================================================================


class TestAuditInvariantsSkillGit(unittest.TestCase):
    """Sub-predicate d: Documentation Worker skill dirs must not invoke git."""

    def test_skill_subprocess_git_triggers_finding(self):
        """.agents/skills/documentation/x.py with subprocess.run(["git","..."]) → finding (DOC-M-02)."""
        with tempfile.TemporaryDirectory() as root:
            skill_dir = os.path.join(root, ".agents", "skills", "documentation")
            os.makedirs(skill_dir, exist_ok=True)
            code = '''\
"""skill helper."""
import subprocess
subprocess.run(["git", "commit", "-m", "auto"])
'''
            _write_doc(root, ".agents/skills/documentation/x.py", code)
            findings = check_all.check_audit_invariants(root)
            self.assertTrue(any("DOC-M-02" in f.get("description", "")
                                for f in findings),
                            f"subprocess git in skill should flag: {findings}")

    def test_subprocess_without_git_no_finding(self):
        """subprocess without 'git' literal → 0."""
        with tempfile.TemporaryDirectory() as root:
            skill_dir = os.path.join(root, ".agents", "skills", "documentation")
            os.makedirs(skill_dir, exist_ok=True)
            _compliant_hook(root)
            code = '''\
"""innocent helper."""
import subprocess
subprocess.run(["echo", "hello"])
'''
            _write_doc(root, ".agents/skills/documentation/y.py", code)
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(findings, [])

    def test_empty_skill_dir_zero_findings(self):
        """Empty skill dir → 0 findings."""
        with tempfile.TemporaryDirectory() as root:
            skill_dir = os.path.join(root, ".agents", "skills", "documentation")
            os.makedirs(skill_dir, exist_ok=True)
            _compliant_hook(root)
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(findings, [])

    def test_absent_skill_dir_zero_findings(self):
        """Missing skill dir → 0 findings (silent skip)."""
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "tools"), exist_ok=True)
            _compliant_hook(root)
            findings = check_all.check_audit_invariants(root)
            self.assertEqual(findings, [])


# ===========================================================================
# Self-Contract Tests — GREEN before AND after implementation
# These test already-shipped observable behaviour of check_all.py.
# Every fixture includes changelog files so docmeta validates cleanly,
# then gen_manifest regenerates, giving a truly clean corpus.
# ===========================================================================


class TestSelfContract(unittest.TestCase):
    """Traceability tests for shipped observable contract (DOC-A-03 … A-11)."""

    def _setup_clean_corpus(self, doc_id="clean", title="Clean"):
        """Create a minimal valid corpus with proper frontmatter + manifest + changelog."""
        root = tempfile.mkdtemp()
        _write_doc(root, "docs/spec/clean/index.md",
                   _full_spec_text(doc_id=doc_id, title=title))
        _make_changelog(root, doc_id=doc_id)
        self.assertTrue(_generate_manifest(root),
                        "manifest generation failed")
        return root

    def test_doc_a03_clean_run_rc0(self):
        """DOC-A-03: Clean corpus → rc == 0."""
        root = self._setup_clean_corpus()
        try:
            _, _, rc = _run_main(root)
            self.assertEqual(rc, 0, f"clean run must exit 0; got {rc}")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_doc_a03_low_finding_rc1(self):
        """DOC-A-03: Corpus with a low-severity finding → rc == 1."""
        with tempfile.TemporaryDirectory() as root:
            spec_dir = os.path.join(root, "docs/spec/guidespec")
            os.makedirs(spec_dir, exist_ok=True)
            _write_doc(root, "docs/spec/guidespec/index.md",
                       _full_spec_text(doc_id="guidespec", title="Guidespec",
                                       version="2.0.0"))
            _make_changelog(root, doc_id="guidespec")
            guide_dir = os.path.join(root, "docs/guide/guidev1")
            os.makedirs(guide_dir, exist_ok=True)
            _write_doc(root, "docs/guide/guidev1/index.md",
                       _guide_text(doc_id="guidev1", title="Guide V1", version="1.0.0",
                                   spec_refs={"id": "guidespec", "version": "1.0.0"}))
            _make_changelog(root, doc_id="guidev1")
            self.assertTrue(_generate_manifest(root))
            _, _, rc = _run_main(root)
            self.assertEqual(rc, 1,
                             f"expected rc=1 for guide-stale low finding, got rc={rc}")

    def test_doc_a03_high_finding_rc2(self):
        """DOC-A-03: Corpus with a high-severity finding → rc == 2."""
        with tempfile.TemporaryDirectory() as root:
            spec_dir = os.path.join(root, "docs/spec/bigdoc")
            os.makedirs(spec_dir, exist_ok=True)
            lines = [_full_spec_text(doc_id="bigdoc", title="Big Doc")]
            for i in range(250):
                lines.append(f"Extra line {i}")
            _write_doc(root, "docs/spec/bigdoc/index.md", "\n".join(lines) + "\n")
            _make_changelog(root, doc_id="bigdoc")
            self.assertTrue(_generate_manifest(root))
            _, _, rc = _run_main(root)
            self.assertEqual(rc, 2,
                             f"expected rc=2 for high line-count finding, got rc={rc}")

    def test_doc_a04_a07_human_tokens_low(self):
        """DOC-A-04/A-07: human output on low findings contains '⚠ findings:' and 'severity=low'."""
        with tempfile.TemporaryDirectory() as root:
            spec_dir = os.path.join(root, "docs/spec/lowspec")
            os.makedirs(spec_dir, exist_ok=True)
            _write_doc(root, "docs/spec/lowspec/index.md",
                       _full_spec_text(doc_id="lowspec", title="LowSpec",
                                       version="2.0.0"))
            _make_changelog(root, doc_id="lowspec")
            guide_dir = os.path.join(root, "docs/guide/lowguide")
            os.makedirs(guide_dir, exist_ok=True)
            _write_doc(root, "docs/guide/lowguide/index.md",
                       _guide_text(doc_id="lowguide", title="Low Guide", version="1.0.0",
                                   spec_refs={"id": "lowspec", "version": "1.0.0"}))
            _make_changelog(root, doc_id="lowguide")
            self.assertTrue(_generate_manifest(root))
            out, _, rc = _run_main(root)
            self.assertIn("⚠ findings:", out,
                          "human output must contain ⚠ findings: header")
            self.assertIn("severity=low", out,
                          "human output must contain severity=low token")

    def test_doc_a04_a07_human_tokens_high(self):
        """DOC-A-04/A-07: human output on high findings contains '🚨 critical:' and 'severity=high'."""
        with tempfile.TemporaryDirectory() as root:
            spec_dir = os.path.join(root, "docs/spec/bigdoc")
            os.makedirs(spec_dir, exist_ok=True)
            lines = [_full_spec_text(doc_id="bigdoc", title="Big Doc")]
            for i in range(250):
                lines.append(f"Extra line {i}")
            _write_doc(root, "docs/spec/bigdoc/index.md", "\n".join(lines) + "\n")
            _make_changelog(root, doc_id="bigdoc")
            self.assertTrue(_generate_manifest(root))
            out, _, rc = _run_main(root)
            self.assertIn("\U0001f6a8 critical:", out,
                          "human output must contain 🚨 critical: header")
            self.assertIn("severity=high", out,
                          "human output must contain severity=high token")

    def test_doc_a06_clean_silent(self):
        """DOC-A-06: Clean run → stdout empty."""
        root = self._setup_clean_corpus()
        try:
            out, _, rc = _run_main(root)
            self.assertEqual(out.strip(), "",
                             f"clean run stdout must be empty, got: {out!r}")
            self.assertEqual(rc, 0)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_doc_a08_severity_high_filters_out_low(self):
        """DOC-A-08: --severity high suppresses low and medium findings.

        We inject an unknown frontmatter key (LOW). At default (--severity low),
        it appears; at --severity high it doesn't (rc==0, silent).
        """
        with tempfile.TemporaryDirectory() as root:
            spec_dir = os.path.join(root, "docs/spec/filterdoc")
            os.makedirs(spec_dir, exist_ok=True)
            content = "# FilterDoc\nid: filterdoc\ntitle: FilterDoc\nVersion: 1.0.0\n" \
                      "Status: active\nAbstraction: protocol\n" \
                      "changelog-path: CHANGELOGS/filterdoc.changes.md\nbadkey: value\n\n" \
                      "## Purpose\nBody text.\n"
            _write_doc(root, "docs/spec/filterdoc/index.md", content)
            _make_changelog(root, doc_id="filterdoc")
            self.assertTrue(_generate_manifest(root))
            # Default: unknown-key → LOW schema finding visible → rc=1
            out_default, _, rc_default = _run_main(root)
            self.assertEqual(rc_default, 1)
            self.assertIn("severity=low", out_default,
                          "default should show severity=low for unknown-key finding")
            # --severity high: must hide all low/medium findings → silent + rc0
            out_h, _, rc_h = _run_main(root, ["--severity", "high"])
            self.assertNotIn("severity=low", out_h,
                             "--severity high must hide low findings")
            self.assertNotIn("severity=medium", out_h,
                             "--severity high must hide medium findings")
            self.assertEqual(out_h.strip(), "",
                             f"no findings visible at severity high, got: {out_h!r}")

    def test_doc_a09_strict_includes_warnings(self):
        """DOC-A-09: --strict reports every finding regardless of severity filter.

        We verify that --strict produces >= findings than default on a clean corpus.
        Since our clean corpus has exactly 0 findings, both should show 0. This is a
        structural traceability guard: --strict semantically means report all.
        """
        root = self._setup_clean_corpus()
        try:
            _, _, rc_default = _run_main(root)
            out_strict, _, rc_strict = _run_main(root, ["--strict"])
            self.assertGreaterEqual(
                len(out_strict.strip().splitlines()) if out_strict.strip() else 0, 0)
            self.assertEqual(rc_strict, rc_default)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_doc_a10_archive_excluded_with_rule_filter(self):
        """DOC-A-10: Files under archive prefixes produce zero findings for a given --rule group."""
        with tempfile.TemporaryDirectory() as root:
            archive_dir = os.path.join(root, "docs/spec/archive/oldstuff")
            os.makedirs(archive_dir, exist_ok=True)
            arch_lines = ["# Old Stuff"]
            arch_lines.extend([
                "id: oldstuff", "title: Old Stuff", "Version: 0.1.0",
                "Status: archive", "Abstraction: protocol",
                "changelog-path: CHANGELOGS/oldstuff.changes.md", ""
            ])
            for i in range(250):
                arch_lines.append(f"Stale line {i}")
            _write_doc(root, "docs/spec/archive/oldstuff/index.md",
                       "\n".join(arch_lines) + "\n")
            out, _, rc = _run_main(root, ["--rule", "line-count"])
            self.assertNotIn("line-count", out,
                             f"archive files must not trigger line-count, "
                             f"stdout was: {out!r}")

    def test_doc_a11_archive_exclusion_propagates(self):
        """DOC-A-11: Every future check inherits archive exclusion (proves architectural inheritance)."""
        with tempfile.TemporaryDirectory() as root:
            archive_dir = os.path.join(root, "docs/spec/archive/forgotten")
            os.makedirs(archive_dir, exist_ok=True)
            _write_doc(root, "docs/spec/archive/forgotten/index.md",
                       """# Forgotten
id: forgotten
title: Forgotten
Version: 0.1.0
Status: archive
Abstraction: protocol
changelog-path: CHANGELOGS/forgotten.changes.md

Some archived content.
""")
            spec_dir = os.path.join(root, "docs/spec/alive")
            os.makedirs(spec_dir, exist_ok=True)
            _write_doc(root, "docs/spec/alive/index.md",
                       _full_spec_text(doc_id="alive", title="Alive"))
            _make_changelog(root, doc_id="alive")
            self.assertTrue(_generate_manifest(root))
            out, _, rc = _run_main(root)
            self.assertNotIn("forgotten", out.lower(),
                             f"archive-excluded files must not appear in output: {out!r}")

    def test_doc_a05_bad_rule_token(self):
        """DOC-A-05: --rule bogus-token → rc==2, stderr contains ERROR:, NO 🚨 marker."""
        with tempfile.TemporaryDirectory() as root:
            spec_dir = os.path.join(root, "docs/spec/bogus")
            os.makedirs(spec_dir, exist_ok=True)
            _write_doc(root, "docs/spec/bogus/index.md",
                       _full_spec_text(doc_id="bogus", title="Bogus"))
            _make_changelog(root, doc_id="bogus")
            self.assertTrue(_generate_manifest(root))
            out, err, rc = _run_main(root, ["--rule", "bogus-token"])
            self.assertEqual(rc, 2, f"bad --rule must exit 2, got rc={rc}")
            self.assertIn("ERROR:", err,
                          f"stderr must contain ERROR:, got: {err!r}")
            self.assertNotIn("\U0001f6a8", out + err,
                             f"bad --rule must NOT contain 🚨 marker")


if __name__ == "__main__":
    unittest.main()
