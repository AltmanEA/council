"""Contract tests for tools/prune_engines.py (AI-5 dev-prune, T1-T8). RED by
design until the tool lands. Run: python3 -m unittest tests.test_prune_engines."""
import os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "prune_engines.py")

class PruneEnginesTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="pe-root.")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def eng(self, name, generated):
        d = os.path.join(self.root, ".engine", name)
        os.makedirs(d)
        with open(os.path.join(d, "DIST-SOURCE"), "w") as f:
            f.write("tag=-\ncommit=abc1234\ngenerated=%s\n" % generated)

    def seed(self, n):  # dirs e-0..e-(n-1), distinct generated= timestamps
        for i in range(n):
            self.eng("e-%d" % i, "2026-12-0%dT00:00:00Z" % (i + 1))

    def run_tool(self, *flags):
        r = subprocess.run([sys.executable, TOOL, "--root", self.root]
                           + list(flags), capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def dirs(self):
        e = os.path.join(self.root, ".engine")
        if not os.path.isdir(e):
            return set()
        return {n for n in os.listdir(e)
                if os.path.isdir(os.path.join(e, n))}

    def journal(self):
        p = os.path.join(self.root, ".engine", ".prune.log")
        return open(p).read().splitlines() if os.path.exists(p) else []

    def test_help_and_usage_errors(self):  # T1
        self.assertEqual(self.run_tool("--help")[0], 0)
        for flags in (["--bogus-flag"], ["--keep", "abc"]):
            rc, out = self.run_tool(*flags)
            self.assertTrue(rc == 2 and out.strip(), "usage -> exit 2: %r"
                            % (flags,))

    def test_dry_run_removes_nothing(self):  # T2
        self.seed(2)
        self.assertEqual(self.run_tool()[0], 0)
        self.assertEqual(self.dirs(), {"e-0", "e-1"})
        self.assertFalse(self.journal())

    def test_apply_deletes_stale_keeps_newest(self):  # T3
        self.seed(3)
        self.assertEqual(self.run_tool("--apply", "--keep", "1")[0], 0)
        self.assertEqual(self.dirs(), {"e-2"}, "only newest survives keep 1")
        self.eng("e-3", "2026-12-04T00:00:00Z")
        self.run_tool("--apply", "--keep", "2")
        self.assertEqual(self.dirs(), {"e-2", "e-3"})

    def test_journal_append_only(self):  # T4
        self.seed(3)
        self.run_tool("--apply", "--keep", "1")
        first = self.journal()
        self.assertEqual(len(first), 2, "one line per deletion")
        for ln in first:
            for needle in ("prune ", "e-", "tag=", "commit="):
                self.assertIn(needle, ln)
        self.eng("e-9", "2026-12-09T00:00:00Z")
        self.run_tool("--apply", "--keep", "1")
        second = self.journal()
        self.assertGreater(len(second), len(first))
        self.assertEqual(second[:len(first)], first, "append-only journal")

    def test_foreign_dir_never_touched(self):  # T5
        self.seed(2)
        os.makedirs(os.path.join(self.root, ".engine", "foreign"))
        self.assertEqual(self.run_tool("--apply", "--keep", "1")[0], 0)
        self.assertIn("foreign", self.dirs())
        self.assertFalse(any("foreign" in ln for ln in self.journal()))

    @unittest.skipUnless(shutil.which("git"), "git unavailable")
    def test_tag_protected(self):  # T6a — git-tag guard
        self.eng("old-pin", "2026-12-01T00:00:00Z")
        self.eng("new-pin", "2026-12-02T00:00:00Z")
        g = ["git", "-C", self.root]
        subprocess.run(g + ["init", "-q"], check=True, capture_output=True)
        # tag needs a resolvable HEAD — empty commit first
        subprocess.run(g + ["commit", "-q", "--allow-empty",
                            "-m", "seed"], check=True, capture_output=True)
        subprocess.run(g + ["tag", "old-pin"], check=True, capture_output=True)
        self.run_tool("--apply", "--keep", "1")
        self.assertEqual(self.dirs(), {"new-pin", "old-pin"})

    def test_keep_name_override(self):  # T6b — keep-name protection
        self.seed(3)
        self.run_tool("--apply", "--keep", "1", "--keep-name", "e-0")
        self.assertEqual(self.dirs(), {"e-0", "e-2"})

    def test_missing_engine_dir_silent(self):  # T7
        self.assertEqual(self.run_tool("--apply")[0], 0)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".engine")))

    def test_keep_floor_newest_always_survives(self):  # T8
        self.seed(3)
        self.run_tool("--apply", "--keep", "0")
        self.assertEqual(self.dirs(), {"e-2"}, "newest always survives")
