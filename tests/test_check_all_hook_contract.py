"""Unit tests for tools/hooks/pre-commit dual-engine contract (step 2).

The hook runs BOTH audit engines (document engine check_docs.py and protocol
engine check_protocol.py) and merges their outcomes:
  - 🚨 critical findings → warn 0 (soak, prints output) / block 1
  - internal error / non-contract output → fail-closed (warn 0 / block 1, loud)
  - missing engine → fail-closed with remediation hint
  - block mode blocks only when either engine reports high findings or fails
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

try:
    from tests.support import BASH, require_bash
except ImportError:
    from support import BASH, require_bash


def setUpModule():
    require_bash()


REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_HOOK = os.path.join(REPO, "tools", "hooks", "pre-commit")


class TestHookStaticContract(unittest.TestCase):
    """Static assertions on the hook source: both engines + differentiated
    exit-2 branching."""

    def _read(self):
        with open(SRC_HOOK, encoding="utf-8") as fh:
            return fh.read()

    def test_hook_references_both_engines(self):
        text = self._read()
        self.assertIn("check_docs.py", text)
        self.assertIn("check_protocol.py", text)

    def test_hook_differentiates_critical_and_internal_error(self):
        text = self._read()
        self.assertIn("🚨 critical", text)
        self.assertIn("INTERNAL ERROR", text)
        self.assertIn("severity=high", text)

    def test_hook_has_block_mode_branching(self):
        text = self._read()
        self.assertIn("BLOCKED", text)
        self.assertIn("WARN-ONLY", text)
        self.assertIn("exit 1", text)
        self.assertIn("exit 0", text)


class TestHookDualEngineBehavior(unittest.TestCase):
    """Behavioral end-to-end tests with fake engines in a temp git repo."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="hook-dual-")
        self.repo = os.path.join(self.tmpdir, "repo")
        os.makedirs(os.path.join(self.repo, "tools", "hooks"))
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True,
                       capture_output=True)
        shutil.copy2(SRC_HOOK,
                     os.path.join(self.repo, "tools", "hooks", "pre-commit"))

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_engine(self, name, rc, stdout_text=""):
        path = os.path.join(self.repo, "tools", name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("#!/usr/bin/env python3\nimport sys\n")
            for line in stdout_text.splitlines():
                if line.strip():
                    fh.write('print(%r)\n' % line)
            fh.write("sys.exit(%d)\n" % rc)
        os.chmod(path, 0o755)

    def _write_engines(self, doc=(0, ""), protocol=(0, "")):
        self._write_engine("check_docs.py", *doc)
        self._write_engine("check_protocol.py", *protocol)

    def _set_block(self, on):
        flag = os.path.join(self.repo, "tools", "hooks",
                            "block-mode.flag")
        if on:
            with open(flag, "w", encoding="utf-8") as fh:
                fh.write("block\n")
        elif os.path.exists(flag):
            os.remove(flag)

    def _run_hook(self):
        return subprocess.run([BASH, "tools/hooks/pre-commit"],
                              cwd=self.repo, capture_output=True, text=True)

    def test_both_engines_run_and_clean_passes(self):
        self._write_engines(doc=(0, ""), protocol=(0, ""))
        proc = self._run_hook()
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_block_high_from_document_engine_blocks(self):
        self._write_engines(
            doc=(1, "rule=line-count severity=high file=docs/spec/a/index.md x"),
            protocol=(0, ""))
        self._set_block(True)
        proc = self._run_hook()
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("BLOCKED", proc.stderr)
        self.assertIn("check_docs", proc.stderr + proc.stdout)

    def test_block_high_from_protocol_engine_blocks(self):
        self._write_engines(
            doc=(0, ""),
            protocol=(1, "rule=wal-vs-guard severity=high file=sessions/x x"))
        self._set_block(True)
        proc = self._run_hook()
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("BLOCKED", proc.stderr)
        self.assertIn("check_protocol", proc.stderr + proc.stdout)

    def test_block_critical_exit2_blocks(self):
        self._write_engines(
            doc=(2, "🚨 critical: 1\nrule=line-count severity=high file=a.md x"),
            protocol=(0, ""))
        self._set_block(True)
        proc = self._run_hook()
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("BLOCKED", proc.stderr)
        self.assertIn("critical", proc.stderr)

    def test_warn_critical_and_crash_stderr_differ(self):
        self._write_engines(
            doc=(2, "🚨 critical: 1\nrule=line-count severity=high file=a.md x"),
            protocol=(0, ""))
        self._set_block(False)
        critical = self._run_hook()

        self._write_engines(doc=(2, "check_docs: INTERNAL ERROR (crash)"),
                            protocol=(0, ""))
        crash = self._run_hook()
        self.assertEqual(critical.returncode, 0)
        self.assertEqual(crash.returncode, 0)
        self.assertNotEqual(critical.stderr.strip(), crash.stderr.strip())

    def test_missing_engine_fail_closed(self):
        self._write_engine("check_docs.py", 0, "")
        # check_protocol.py intentionally absent
        proc_warn = self._run_hook()
        self.assertEqual(proc_warn.returncode, 0)
        self.assertIn("CHECKER NOT RUN", proc_warn.stderr)
        self.assertIn("check_protocol.py", proc_warn.stderr)
        self._set_block(True)
        proc_block = self._run_hook()
        self.assertEqual(proc_block.returncode, 1)

    def test_crash_in_one_engine_fail_closed_in_block_mode(self):
        self._write_engines(doc=(0, ""),
                            protocol=(2, "check_protocol: INTERNAL ERROR x"))
        self._set_block(True)
        proc = self._run_hook()
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("CHECKER INTERNAL ERROR", proc.stderr)
        self.assertIn("check_protocol", proc.stderr)


if __name__ == "__main__":
    unittest.main()
