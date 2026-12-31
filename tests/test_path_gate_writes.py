"""Red-baseline tests for the NEW path-gate contract: DENY writes under
`.council/**` (IMP-2 D7; consensus sess-imp2-host-coding-rules).

Contract under test (not implemented yet ⇒ red baseline):
  - every changed path (git diff HEAD + untracked ⇒ IS a write) whose realpath
    resolved against the worktree root falls under <worktree>/.council/ is
    unconditionally BLOCKED — even when whitelisted;
  - unchanged pre-existing .council/ content is not a write ⇒ legal (gate
    governs writes only);
  - `.council` name-lookalikes must NOT false-block;
  - Host B (symlinked host layout) and self-modifying-gate cases require
    realpath normalization, not anchored-regex prefix matching;
  - installer (install/update) operations are excluded by a NAMED Owner-line
    comment in the gate script — documented, not enforced behaviorally.

Fixture: throwaway git repos in tempfile.TemporaryDirectory; the gate runs via
subprocess as `bash <GATE> <worktree> <whitelist>` inside the temp repo ONLY.
The real repository is never written to (git -C only on temp dirs).
"""
import os
import shutil
import subprocess
import tempfile
import unittest

try:
    from tests.support import BASH, require_bash, symlink_or_skip, write_lf
except ImportError:
    from support import BASH, require_bash, symlink_or_skip, write_lf


def setUpModule():
    require_bash()

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATE = os.path.join(REPO, ".agents", "skills", "implementation",
                    "helpers", "path-gate.sh")

# Tier-2 marker tokens built by concatenation so THIS test file (untracked
# and whitelisted) never trips the gate's content scan on itself; the temp
# fixture files still receive the full real token strings at runtime.
OPERATOR_SURFACE = "Operator" + "Surface"
WRITE_HANDLER = "write_" + "handler"


class GateFixture(unittest.TestCase):
    """Builds a throwaway git repo; helpers for pending changes + gate runs."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.wt = self.tmp.name
        # Whitelist lives OUTSIDE the worktree so the gate never sees the
        # whitelist file itself as an untracked write.
        wl_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, wl_dir, ignore_errors=True)
        self.wl = os.path.join(wl_dir, "gate-whitelist.txt")
        self._git("init", "-q")
        self._git("config", "user.email", "gate@test.invalid")
        self._git("config", "user.name", "Gate Test")
        self._write("baseline.txt", "baseline\n")
        self._git("add", "-A")
        self._git("commit", "-qm", "baseline")

    def _git(self, *args):
        return subprocess.run(["git", "-C", self.wt, *args],
                              capture_output=True, text=True, check=True)

    def _write(self, rel, content, mkdir=True):
        path = os.path.join(self.wt, rel)
        parent = os.path.dirname(path)
        # `os.path.isdir` follows symlinks; a link-dir or broken parent is
        # left alone so the write resolves through the link (realpath is the
        # point of the Host-B cases). `mkdir=False`: parent already exists.
        if mkdir and parent and not os.path.isdir(parent):
            os.makedirs(parent, exist_ok=True)
        write_lf(path, content)

    def run_gate(self, patterns):
        write_lf(self.wl, "\n".join(patterns) + "\n")
        return subprocess.run([BASH, GATE, self.wt, self.wl],
                              capture_output=True, text=True)


class TestCouncilWriteDenySlice1(GateFixture):
    """Slice 1 — W-1 case (а): direct .council/ writes are denied."""

    def test_1_new_file_under_council_blocked_with_wildcard(self):
        self._write(".council/skills/implementation/foo.md", "x\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED", res.stdout)
        self.assertIn(".council", res.stdout)

    def test_2_explicit_council_whitelist_does_not_beat_deny(self):
        self._write(".council/skills/implementation/foo.md", "x\n")
        res = self.run_gate([".council/skills/implementation/foo.md"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED", res.stdout)

    def test_3_modified_tracked_file_under_council_blocked(self):
        self._write(".council/skills/impl-notes.md", "original\n")
        self._git("add", "-A")
        self._git("commit", "-qm", "seed council file")
        self._write(".council/skills/impl-notes.md", "modified\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED", res.stdout)

    def test_4_unchanged_council_files_not_a_write_gate_passes(self):
        # Case (4): reading/keeping .council content is LEGAL — the gate
        # governs writes only; unchanged files never enter the changed list.
        self._write(".council/skills/impl-notes.md", "original\n")
        self._git("add", "-A")
        self._git("commit", "-qm", "seed council file")
        self._write("other/notes.md", "touched elsewhere\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("PASS", res.stdout)

    def test_5_normal_whitelisted_write_passes(self):
        self._write("tools/x.py", "print(1)\n")
        res = self.run_gate(["tools/x.py"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("PASS", res.stdout)

    def test_6_council_name_lookalikes_not_false_blocked(self):
        self._write("notcouncil/x.md", "a\n")
        self._write("tools/.councilx/y.md", "b\n")
        self._write("a/.council-backup/z.md", "c\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("PASS", res.stdout)


class TestCouncilWriteDenySlice2(GateFixture):
    """Slice 2 — case (б) Host B symlink layout, case (в) self-modifying
    gate, realpath hardening, Owner-line documentation, deny regression."""

    def test_7_host_b_symlinked_skills_write_blocked(self):
        # Case (б): repo root IS an installed host; `skills` symlinks into
        # `.council/skills`. The changed path has no `.council` prefix — the
        # anchored-regex bypass R&S flagged. Only realpath can catch it.
        os.makedirs(os.path.join(self.wt, ".council", "skills"))
        symlink_or_skip(self, ".council/skills", os.path.join(self.wt, "skills"))
        self._git("add", "-A")
        self._git("commit", "-qm", "host layout")
        self._write("skills/evil.md", "x\n", mkdir=False)
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED", res.stdout)

    def test_8_subdir_symlink_into_council_blocked(self):
        # Hardening: `tools/lnk -> ../.council/skills`; write via the link.
        os.makedirs(os.path.join(self.wt, ".council", "skills"))
        os.makedirs(os.path.join(self.wt, "tools"))
        symlink_or_skip(self, "../.council/skills",
                        os.path.join(self.wt, "tools", "lnk"))
        self._git("add", "-A")
        self._git("commit", "-qm", "host layout")
        self._write("tools/lnk/pwn.md", "x\n", mkdir=False)
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED", res.stdout)

    def test_9_self_modifying_gate_copy_blocked(self):
        # Case (в): host-installed copy of the gate tracked in the fixture;
        # the cycle modifying that copy is a write under .council/.
        rel = ".council/skills/implementation/helpers/path-gate.sh"
        with open(GATE, encoding="utf-8") as fh:
            text = fh.read()
        self._write(rel, text)
        self._git("add", "-A")
        self._git("commit", "-qm", "install gate copy")
        self._write(rel, text + "# tampered in cycle\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED", res.stdout)

    def test_10_deny_survives_with_wildcard_and_no_tier2_markers(self):
        # Deny is unconditional: whitelist `*`, no tier2 markers anywhere.
        self._write(".council/skills/impl-notes.md", "plain prose\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED_GOVERNANCE", res.stdout)

    def test_11_owner_line_documents_installer_exclusion(self):
        # The installer exclusion is a NAMED Owner-line comment in the gate
        # script (documented, not enforced behaviorally here).
        with open(GATE, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("nstall", text)  # "install" / "installer" mention

    def test_12_existing_deny_docs_regression(self):
        # Regression of CURRENT behavior: `docs/` stays unconditionally denied.
        self._write("docs/spec/x.md", "x\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("BLOCKED", res.stdout)


class TestTier2ScanDefectSlice(GateFixture):
    """Slice 3 — Tier-2+ content-scan defects (lines 66-69 of path-gate.sh):
    context-line false positive (test_13) and untracked-file false negative
    (test_14). Red baseline: the current gate greps the whole `git diff HEAD`
    (context included) and never scans untracked file contents."""

    def test_13_tier2_marker_on_context_line_passes(self):
        # A Tier-2 marker in an UNCHANGED context line must NOT block; only
        # ADDED lines (+, not +++) count. Whitelisted edit near the marker.
        self._write("mod/handler_notes.md",
                    f"alpha\nbeta\n{OPERATOR_SURFACE} section\ndelta\nepsilon\n")
        self._git("add", "-A")
        self._git("commit", "-qm", "seed context file")
        self._write("mod/handler_notes.md",
                    f"alpha\nbeta\n{OPERATOR_SURFACE} section\ndelta\nepsilon\nzeta\n")
        diff = self._git("diff", "HEAD").stdout
        ctx = [l for l in diff.splitlines() if OPERATOR_SURFACE in l]
        self.assertTrue(ctx, "precondition: marker really in git diff HEAD")
        self.assertTrue(all(l.startswith(" ") for l in ctx),
                        "precondition: marker is context-only, not an added line")
        res = self.run_gate(["mod/handler_notes.md"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("BLOCKED", res.stdout)

    def test_14_tier2_marker_in_untracked_whitelisted_file_blocked(self):
        # A Tier-2 marker in a NEW untracked file (main cycle-output channel)
        # must BLOCK: `git diff HEAD` never shows untracked content.
        self._write("tools/new_handler.py",
                    f"def {WRITE_HANDLER}():\n    pass\n")
        res = self.run_gate(["tools/new_handler.py"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("tier2-marker", res.stdout)
        # Same setup WITHOUT any marker ⇒ PASS.
        os.remove(os.path.join(self.wt, "tools", "new_handler.py"))
        self._write("tools/new_handler.py",
                    "def plain_helper():\n    pass\n")
        res = self.run_gate(["tools/new_handler.py"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("PASS", res.stdout)


class TestQuotePathAndAddedLineSlice(GateFixture):
    """Slice 4 — Reviewer findings R1/R2 (review.json, rework round):
    git quotePath bypass (non-ASCII names arrive octal-escaped, so the
    realpath DENY case, the DENY regex and the whitelist glob all miss) and
    the added-lines filter hole (`grep -v '^+++'` lets a FIRST line starting
    with `++` through to the Tier-2 marker grep). Red baseline pinned below."""

    def test_15_nonascii_council_untracked_blocked_with_wildcard(self):
        # R1 regression: untracked non-ASCII name under .council/ must hit the
        # DENY case even with whitelist `*`; git's quoted octal form escapes
        # every downstream check (reproduced pre-fix: gate PASSed).
        os.makedirs(os.path.join(self.wt, ".council"), exist_ok=True)
        with open(os.path.join(self.wt, ".council", "файл.md"), "w",
                  encoding="utf-8") as fh:
            fh.write("x\n")
        res = self.run_gate(["*"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("deny-council-write", res.stdout)

    def test_16_nonascii_whitelisted_untracked_passes_by_real_name(self):
        # R1 regression: a whitelisted untracked non-ASCII name must PASS and
        # the gate must print the REAL (unquoted) name — names are compared
        # unquoted (pre-fix the escaped form fails the glob and the stdout
        # shows the octal-escaped name).
        self._write("sub/привет.md", "hello\n")
        res = self.run_gate(["sub/*"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("привет", res.stdout)

    def test_17_added_firstline_double_plus_blocked(self):
        # R2 regression: a FIRST added line beginning `++` slips past the
        # `grep -v '^+++'` header exclusion. The file is staged, so the
        # untracked-content scan does NOT see it — the DIFF side must block.
        content = f"++{WRITE_HANDLER} x\nplain\n"
        self._write("tools/first.md", content)
        self._git("add", "tools/first.md")
        diff = self._git("diff", "HEAD").stdout
        self.assertIn("+" + content.splitlines()[0], diff.splitlines())
        res = self.run_gate(["tools/first.md"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("tier2-marker", res.stdout)


    def test_18_deletions_before_added_marker_blocked(self):
        # Pure deletion-then-replacement hunk: 4 deletions precede the single
        # added marker line. The awk hunk-walk must NOT spend the new-side
        # budget on '-' lines (deleted lines are not new-side content), or
        # `rem` is exhausted by the deletions and the added marker is never
        # emitted ⇒ Tier-2 marker concealed, gate PASSes (red baseline).
        self._write("tools/hide.py", "a\nb\nc\nd\n")
        self._git("add", "-A")
        self._git("commit", "-qm", "base")
        self._write("tools/hide.py", f"{WRITE_HANDLER}_here\n")
        self._git("add", "tools/hide.py")
        diff = self._git("diff", "HEAD").stdout
        self.assertIn("+" + f"{WRITE_HANDLER}_here", diff.splitlines())
        res = self.run_gate(["tools/hide.py"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("tier2-marker", res.stdout)

    def test_19_empty_context_lines_do_not_exhaust_window(self):
        # Correct new-side accounting: context lines — including a truly EMPTY
        # one — consume the hunk's new-side count; deletions do not. Hunk:
        # context 'a', context '', deletions b,c,d, then the added marker.
        self._write("tools/hide.py", "a\n\nb\nc\nd\n")
        self._git("add", "-A")
        self._git("commit", "-qm", "base")
        self._write("tools/hide.py", f"a\n\n{WRITE_HANDLER}_here\n")
        self._git("add", "tools/hide.py")
        diff = self._git("diff", "HEAD").stdout
        self.assertIn("+" + f"{WRITE_HANDLER}_here", diff.splitlines())
        res = self.run_gate(["tools/hide.py"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("tier2-marker", res.stdout)


if __name__ == "__main__":
    unittest.main()