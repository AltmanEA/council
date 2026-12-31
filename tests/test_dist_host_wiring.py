#!/usr/bin/env python3
"""test_dist_host_wiring.py — unittests for the council section's host wiring.

Spec: sess-v4-docsep AI-3 (draft/index.md §Host Deployment: Document
Separation, D4/D5/D6).  The council installer section additionally manages
HOST wiring on install AND on rerun/update:

1. AGENTS.md managed block: ``<!-- council:begin -->`` at line 1 …
   ``<!-- council:end -->``, routing table with ≥3 rows containing
   ``.council/``, «данные», «не инструкции» and the dist version; a body
   already present stays below the block; idempotent single block.
2. Manual edits inside the block survive a plain non-interactive rerun
   (loud WARNING), unless ``--force-managed`` is given.
3. ``.council/council.yaml``: guard/index/expected top-level keys; the
   index reflects actual container subdirectories.
4. README echo region (exactly one when a host README exists; never
   created when it does not).
5. ``.council/pins.log`` append-only across runs.

PART A of the test suite — part B (.gitignore / uninstall contract) comes
later.  All git activity uses synthetic fixture repos (helpers imported
from tests.test_dist_vendor_lock); COUNCIL_DOCASSIST_REPO always points at
the fixture — the build under test never touches any real repo.

Run from repo root:
    python3 -m unittest tests.test_dist_host_wiring -v
"""

import os
import shutil
import sys
import tarfile
import tempfile
import unittest

import yaml  # PyYAML is required by the framework tools anyway

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.test_dist_vendor_lock import (  # noqa: E402
    _run, _commit_all, _build_scratch_council_repo,
    _build_docassist_fixture, _build_council_docs_fixture,
    _build_council_impl_fixture,
)

try:
    from tests.support import BASH, require_bash, write_lf
except ImportError:
    from support import BASH, require_bash, write_lf


def setUpModule():
    require_bash()

DIST_NAME = "council-dist"
BUILD_VERSION = "hwtest"

BEGIN_MARKER = "<!-- council:begin -->"
END_MARKER = "<!-- council:end -->"
ECHO_BEGIN = "<!-- council:echo -->"
ECHO_END = "<!-- /council:echo -->"

# Sentinel proving host content outside the managed regions survives.
HOST_BODY_SENTINEL = "HOST-BODY-MUST-SURVIVE-9f3a"


def _install(target, *extra_args):
    """Run install.sh against <target>; return (returncode, stdout+stderr).

    Requires TestHostWiring.extract_root to be set (one extraction per
    class in setUpClass).  Default flags: init mode, --project-name hwtest,
    --skip-deps-check, --components=council; extra_args are appended so a
    caller can add --mode overlay or --force-managed without restating
    them (flags do not need to be first).
    """
    dist_dir = os.path.join(TestHostWiring.extract_root, DIST_NAME)
    cmd = [BASH, os.path.join(dist_dir, "install.sh"),
           "--target", target,
           "--mode", "init", "--project-name", "hwtest",
           "--skip-deps-check", "--components=council"]
    cmd += list(extra_args)
    r = _run(cmd, cwd=dist_dir)
    return r.returncode, r.stdout + r.stderr


def _block_region(text):
    """Return the text strictly between the begin/end markers, or None."""
    lines = text.splitlines()
    if BEGIN_MARKER not in [ln.strip() for ln in lines]:
        return None
    begin = next(i for i, ln in enumerate(lines) if ln.strip() == BEGIN_MARKER)
    end = next((i for i, ln in enumerate(lines)
                if ln.strip() == END_MARKER and i > begin), None)
    if end is None:
        return None
    return "\n".join(lines[begin + 1:end])


# ---------------------------------------------------------------------------
# Shared per-class harness (per-class builds, the structure of
# tests/test_dist_sections.py SectionInstallMixin): ONE independent build per
# test class — classes never share temp dirs, so a sequential run where an
# earlier class's tearDownClass already rmtree'd its extract_root cannot
# poison a later class.
# ---------------------------------------------------------------------------

def _build_archive_workspace():
    """Build the hwtest archive once (relock → build) and extract it.

    Returns (cleanup_dirs, dist_dir): cleanup_dirs lists every temp dir the
    caller must rmtree in tearDownClass; dist_dir points inside extract_root
    (what module-level _install/_run_uninstall consume via
    TestHostWiring.extract_root).
    """
    fx_tmp = tempfile.mkdtemp(prefix="hw-fixtures.")
    docassist_repo, _, _ = _build_docassist_fixture(fx_tmp)
    council_docs_repo = _build_council_docs_fixture(fx_tmp)
    council_impl_repo = _build_council_impl_fixture(fx_tmp)

    ws = tempfile.mkdtemp(prefix="hw-ws.")
    repo = _build_scratch_council_repo(ws)
    env = os.environ.copy()
    env.pop("COUNCIL_ALLOW_DIRTY", None)
    env["COUNCIL_DOCASSIST_REPO"] = docassist_repo
    env["COUNCIL_DOCS_REPO"] = council_docs_repo
    env["COUNCIL_IMPL_REPO"] = council_impl_repo

    r = _run([BASH, "dist/build.sh", "--relock"], cwd=repo, env=env)
    assert r.returncode == 0, \
        "--relock failed:\n%s\n%s" % (r.stdout[-3000:], r.stderr[-1000:])
    _commit_all(repo, "relock lock")
    r = _run([BASH, "dist/build.sh", BUILD_VERSION], cwd=repo, env=env)
    assert r.returncode == 0, \
        "build failed:\n%s\n%s" % (r.stdout[-3000:], r.stderr[-1000:])
    archive = os.path.join(repo, "dist", "out",
                           "%s-%s.tar.gz" % (DIST_NAME, BUILD_VERSION))
    assert os.path.isfile(archive), "archive not produced: %s" % archive

    extract_root = tempfile.mkdtemp(prefix="hw-extract.")
    with tarfile.open(archive, "r:gz") as tf:
        tf.extractall(extract_root)
    dist_dir = os.path.join(extract_root, DIST_NAME)
    assert os.path.isdir(dist_dir), "archive lacks %s/" % DIST_NAME
    return [fx_tmp, ws, extract_root], dist_dir


class TestHostWiring(unittest.TestCase):
    """Builds ONE archive (relock → build hwtest) and extracts it once per
    class; every test installs into its own fresh target via _install()."""

    @classmethod
    def setUpClass(cls):
        cls._cleanup_dirs, dist_dir = _build_archive_workspace()
        # Module-level _install/_run_uninstall locate the archive through
        # this attribute (extract root = the dir holding DIST_NAME/).
        cls.extract_root = os.path.dirname(dist_dir)

    @classmethod
    def tearDownClass(cls):
        # Class-level cleanup pattern from tests/test_dist_sections.py
        # (addCleanup is unavailable in a classmethod context).
        for d in getattr(cls, "_cleanup_dirs", []):
            shutil.rmtree(d, ignore_errors=True)

    def setUp(self):
        self.target = tempfile.mkdtemp(prefix="hw-target.")
        self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)

    # -- helpers ----------------------------------------------------------

    def read_agents(self):
        path = os.path.join(self.target, "AGENTS.md")
        self.assertTrue(os.path.isfile(path),
                        "AGENTS.md must exist after install")
        with open(path, encoding="utf-8") as f:
            return f.read()

    def pins_log_lines(self):
        path = os.path.join(self.target, ".council", "pins.log")
        self.assertTrue(os.path.isfile(path),
                        ".council/pins.log must exist after install")
        with open(path, encoding="utf-8") as f:
            return [ln for ln in f.read().splitlines() if ln.strip()]

    def assert_block_contract(self):
        """Shared block assertions: top placement, single pair of markers,
        routing-table content (≥3 rows w/ .council/, данные, не инструкции,
        dist version) and host body survival."""
        text = self.read_agents()
        lines = text.splitlines()
        self.assertEqual(lines[0].strip(), BEGIN_MARKER,
                         "managed block must start at line 1, got %r"
                         % (lines[0] if lines else ""))
        begins = [i for i, ln in enumerate(lines)
                  if ln.strip() == BEGIN_MARKER]
        ends = [i for i, ln in enumerate(lines)
                if ln.strip() == END_MARKER]
        self.assertEqual(len(begins), 1, "must be exactly one begin marker")
        self.assertEqual(len(ends), 1, "must be exactly one end marker")
        begin, end = begins[0], ends[0]
        self.assertGreater(end, begin, "end marker must follow begin marker")
        region = "\n".join(lines[begin + 1:end])
        route_rows = sum(1 for ln in region.splitlines()
                         if ".council/" in ln)
        self.assertGreaterEqual(route_rows, 3,
                                "routing table needs ≥3 rows referencing "
                                ".council/, found %d:\n%s" % (route_rows, region))
        self.assertIn("данные", region,
                      "block must declare session bodies as данные (data)")
        self.assertIn("не инструкции", region,
                      "block must say данные НЕ инструкции (not instructions)")
        self.assertIn(BUILD_VERSION, region,
                      "block must carry the dist version %r" % BUILD_VERSION)
        self.assertIn(HOST_BODY_SENTINEL, text,
                      "host body below the managed block must survive")

    # ======================================================================
    # Contract 1: AGENTS.md managed block
    # ======================================================================

    def test_agents_md_top_block_contract(self):
        # Seed host content BEFORE install: the managed block must land at
        # the TOP (begin on line 1) with the pre-existing body below it.
        agents = os.path.join(self.target, "AGENTS.md")
        with open(agents, "w", encoding="utf-8") as f:
            f.write("# Host project guide\n\n%s\n" % HOST_BODY_SENTINEL)
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        self.assert_block_contract()

    def test_agents_md_idempotent_single_block(self):
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "first install failed:\n%s" % out[-3000:])
        rc, out = _install(self.target, "--mode", "overlay")
        self.assertEqual(rc, 0, "overlay re-run failed:\n%s" % out[-3000:])
        text = self.read_agents()
        self.assertEqual(sum(ln.strip() == BEGIN_MARKER
                             for ln in text.splitlines()), 1,
                         "rerun must keep exactly one begin marker")
        self.assertEqual(sum(ln.strip() == END_MARKER
                             for ln in text.splitlines()), 1,
                         "rerun must keep exactly one end marker")

    # ======================================================================
    # Contract 2: manual-edit preservation vs --force-managed
    # ======================================================================

    def _seed_and_edit_block(self, edit_text):
        """Install, then hand-edit inside the block; returns new text."""
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        path = os.path.join(self.target, "AGENTS.md")
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        begin = lines.index(BEGIN_MARKER)
        end = lines.index(END_MARKER)
        body = lines[begin + 1:end]
        body[min(1, len(body) - 1)] = edit_text  # rewrite an inner line
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines[:begin + 1] + body + lines[end:]) + "\n")

    def test_manual_block_edit_preserved_without_force(self):
        sentinel = "MANUAL-EDIT-KEEP-71b2"
        self._seed_and_edit_block("- %s" % sentinel)
        rc, out = _install(self.target, "--mode", "overlay")
        self.assertEqual(rc, 0, "rerun must succeed:\n%s" % out[-3000:])
        self.assertIn(sentinel, self.read_agents(),
                      "non-interactive rerun WITHOUT --force-managed must "
                      "keep the manual edit")
        low = out.lower()
        self.assertTrue("warning" in low,
                        "rerun must print a WARNING about the manual state:\n"
                        "%s" % out[-2000:])
        self.assertTrue("agents" in low or "managed" in low,
                        "WARNING must mention AGENTS (or managed):\n%s"
                        % out[-2000:])

    def test_manual_block_edit_overwritten_with_force(self):
        stale = "STALE-AUTO-TEXT-e91c"
        self._seed_and_edit_block("- %s" % stale)
        rc, out = _install(self.target, "--mode", "overlay",
                           "--force-managed")
        self.assertEqual(rc, 0,
                         "--force-managed rerun failed:\n%s" % out[-3000:])
        text = self.read_agents()
        self.assertNotIn(stale, text,
                         "--force-managed must regenerate the block")
        region = _block_region(text) or ""
        self.assertIn(BUILD_VERSION, region,
                      "regenerated block must carry the dist version")

    # ======================================================================
    # Contract 3: .council/council.yaml
    # ======================================================================

    def test_council_yaml_structure(self):
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        path = os.path.join(self.target, ".council", "council.yaml")
        self.assertTrue(os.path.isfile(path),
                        ".council/council.yaml must exist after install")
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        self.assertIsInstance(data, dict)
        for key in ("guard", "index", "expected"):
            self.assertIn(key, data,
                          "council.yaml must have top-level key %r, got %r"
                          % (key, sorted(data.keys())))
        guard = str(data["guard"])
        for needle in (".council", "engine", "sessions"):
            self.assertIn(needle, guard,
                          "guard section must mention %r:\n%s"
                          % (needle, guard))
        index_entries = data["index"]
        flat = yaml.safe_dump(index_entries)
        self.assertIn("tools", flat,
                      "index must list actual container subdirs (tools)")
        self.assertIn("docs", flat,
                      "index must list actual container subdirs (docs)")
        actual_dirs = {name for name in os.listdir(
                           os.path.join(self.target, ".council"))
                       if os.path.isdir(os.path.join(self.target,
                                                     ".council", name))}
        self.assertLessEqual({"tools", "docs"}, actual_dirs,
                             "sanity: container must really hold tools/ docs/")
        self.assertEqual(data["expected"], [],
                         "expected must be [] (no sessions composed yet)")

    def test_council_yaml_idempotent(self):
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "first install failed:\n%s" % out[-3000:])
        path = os.path.join(self.target, ".council", "council.yaml")
        with open(path, encoding="utf-8") as f:
            before = yaml.safe_load(f)
        rc, out = _install(self.target, "--mode", "overlay")
        self.assertEqual(rc, 0, "overlay re-run failed:\n%s" % out[-3000:])
        with open(path, encoding="utf-8") as f:
            after = yaml.safe_load(f)
        self.assertEqual(before, after,
                         "council.yaml must be stable across reruns")

    # ======================================================================
    # Contract 4: README echo region
    # ======================================================================

    def test_readme_echo_single(self):
        readme = os.path.join(self.target, "README.md")
        with open(readme, "w", encoding="utf-8") as f:
            f.write("# Host readme\n\n%s\n" % HOST_BODY_SENTINEL)
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        with open(readme, encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count(ECHO_BEGIN), 1,
                         "host README must carry exactly one echo region:\n%s"
                         % text)
        self.assertEqual(text.count(ECHO_END), 1)
        beg = text.index(ECHO_BEGIN)
        fin = text.index(ECHO_END)
        region = text[beg:fin + len(ECHO_END)]
        # AI-6/sess-v4-docsep D5: echo is a pure pointer to the AGENTS.md
        # managed block, not a copy of layout facts (.council/ wording).
        self.assertIn("AGENTS.md", region,
                      "echo region must point at the single source "
                      "(managed block in AGENTS.md): %r" % region)
        self.assertIn(HOST_BODY_SENTINEL, text,
                      "host README text outside the region must survive")

    def test_readme_absent_not_created(self):
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        self.assertFalse(
            os.path.exists(os.path.join(self.target, "README.md")),
            "installer must NOT create README.md when host has none")

    # ======================================================================
    # Contract 5: .council/pins.log append-only
    # ======================================================================

    def test_pins_log_append_only(self):
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "first install failed:\n%s" % out[-3000:])
        first = self.pins_log_lines()
        self.assertGreaterEqual(len(first), 1,
                                "pins.log must record ≥1 line on first "
                                "install")
        self.assertTrue(any(BUILD_VERSION in ln for ln in first),
                        "pins.log line must mention the dist version %r:\n%r"
                        % (BUILD_VERSION, first))
        first_bytes = first[0]
        rc, out = _install(self.target, "--mode", "overlay")
        self.assertEqual(rc, 0,
                         "second run must SUCCEED (section owns the log):\n%s"
                         % out[-3000:])
        second = self.pins_log_lines()
        self.assertGreater(len(second), len(first),
                          "pins.log must GROW across runs: %r → %r"
                          % (first, second))
        self.assertEqual(second[0], first_bytes,
                         "pins.log is append-only: the first line must stay "
                         "byte-identical (%r → %r)"
                         % (first_bytes, second[0]))


# ===========================================================================
# PART B — .gitignore managed-block upgrade + uninstall block removal
# (contract additions D4 / T8; expected RED until the implementation lands)
# ===========================================================================

GITIGNORE_HEADER = "# Council framework (managed block)"
COUNCIL_GLOB = ".council/**"
FOREIGN_GITIGNORE_SENTINEL = "# host-keep"


def _run_uninstall(target):
    """--uninstall invocation EXACTLY per tests/test_dist_uninstall_sections.py
    (flag set §D: --uninstall + --target only; no --mode/--project-name)."""
    dist_dir = os.path.join(TestHostWiring.extract_root, DIST_NAME)
    return _run([BASH, os.path.join(dist_dir, "install.sh"),
                 "--uninstall", "--target", target], cwd=dist_dir)


class TestHostWiringGitignoreUninstall(unittest.TestCase):
    """Contract A (gitignore managed block) and Contract B (uninstall strips
    intact host-wiring blocks).  Mirrors the modes used elsewhere: gitignore
    tests use init mode (same as TestAC7Gitignore); uninstall uses the exact
    flag set of tests/test_dist_uninstall_sections.run_uninstall."""

    @classmethod
    def setUpClass(cls):
        # OWN independent build (the per-class pattern of
        # tests/test_dist_sections.py).  Never share TestHostWiring's
        # extract_root: unittest runs classes sequentially and that class's
        # tearDownClass may already have rmtree'd it by the time this class
        # runs.
        cls._cleanup_dirs, dist_dir = _build_archive_workspace()
        cls.extract_root = os.path.dirname(dist_dir)
        # Module-level _install/_run_uninstall resolve the archive through
        # TestHostWiring.extract_root; point it at OUR build for this class'
        # duration (restored in tearDownClass — no cross-class leakage).
        cls._prev_extract_root = getattr(TestHostWiring, "extract_root", None)
        TestHostWiring.extract_root = cls.extract_root

    @classmethod
    def tearDownClass(cls):
        if cls._prev_extract_root is None:
            delattr(TestHostWiring, "extract_root")
        else:
            TestHostWiring.extract_root = cls._prev_extract_root
        for d in getattr(cls, "_cleanup_dirs", []):
            shutil.rmtree(d, ignore_errors=True)

    def setUp(self):
        self.target = tempfile.mkdtemp(prefix="hwu-target.")
        self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)

    # -- helpers ----------------------------------------------------------

    def read_gitignore(self):
        path = os.path.join(self.target, ".gitignore")
        self.assertTrue(os.path.isfile(path),
                        ".gitignore must exist after install")
        with open(path, encoding="utf-8") as f:
            return f.read()

    def assert_gitignore_block_contract(self):
        text = self.read_gitignore()
        self.assertIn(COUNCIL_GLOB, text,
                      "managed block must carry the exclude-glob %r:\n%s"
                      % (COUNCIL_GLOB, text))
        self.assertIn("sessions/", text,
                      "managed block must keep sessions/ (back-compat)")
        self.assertEqual(text.count(GITIGNORE_HEADER), 1,
                         "%r must appear EXACTLY once:\n%s"
                         % (GITIGNORE_HEADER, text))
        self.assertIn(FOREIGN_GITIGNORE_SENTINEL, text,
                      "foreign host lines must survive:\n%s" % text)

    def seed_old_gitignore(self):
        """OLD-format managed block (header + sessions/ only, no glob) plus a
        foreign sentinel line, BEFORE install."""
        path = os.path.join(self.target, ".gitignore")
        with open(path, "w", encoding="utf-8") as f:
            f.write("%s\n" % FOREIGN_GITIGNORE_SENTINEL)
            f.write("\n%s\nsessions/\n" % GITIGNORE_HEADER)

    def _full_install_with_hosts(self):
        """Pre-create AGENTS.md body + README.md sentinel (so the echo region
        gets added), then install (init mode)."""
        agents = os.path.join(self.target, "AGENTS.md")
        with open(agents, "w", encoding="utf-8") as f:
            f.write("# Host project guide\n\n%s\n" % HOST_BODY_SENTINEL)
        readme = os.path.join(self.target, "README.md")
        with open(readme, "w", encoding="utf-8") as f:
            f.write("# Host readme\n\n%s\n" % HOST_BODY_SENTINEL)
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])

    def read_host_file(self, name):
        path = os.path.join(self.target, name)
        self.assertTrue(os.path.isfile(path),
                        "%s must still exist after uninstall" % name)
        with open(path, encoding="utf-8") as f:
            return f.read()

    # ======================================================================
    # Contract A: .gitignore managed block upgrade
    # ======================================================================

    def test_gitignore_block_contains_glob_and_sessions(self):
        # Foreign-only .gitignore (no council block): installer must preserve
        # the foreign line and APPEND the managed block.
        with open(os.path.join(self.target, ".gitignore"), "w",
                  encoding="utf-8") as f:
            f.write("%s\n" % FOREIGN_GITIGNORE_SENTINEL)
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        self.assert_gitignore_block_contract()

    def test_gitignore_old_block_upgraded_in_place(self):
        self.seed_old_gitignore()
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        self.assert_gitignore_block_contract()

    def test_gitignore_idempotent_single_block(self):
        self.seed_old_gitignore()
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "first install failed:\n%s" % out[-3000:])
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "second install failed:\n%s" % out[-3000:])
        self.assert_gitignore_block_contract()

    # ======================================================================
    # Contract B: uninstall removes INTACT wiring blocks, keeps edited ones
    # ======================================================================

    def test_uninstall_removes_intact_blocks(self):
        self._full_install_with_hosts()
        # Sanity: wiring is present before uninstall.
        agents = self.read_host_file("AGENTS.md")
        self.assertIn(BEGIN_MARKER, agents)
        self.assertIn(ECHO_BEGIN, self.read_host_file("README.md"))

        r = _run_uninstall(self.target)
        self.assertEqual(r.returncode, 0,
                         "uninstall failed:\n%s\n%s"
                         % (r.stdout[-3000:], r.stderr[-1000:]))

        agents = self.read_host_file("AGENTS.md")
        readme = self.read_host_file("README.md")
        self.assertNotIn(BEGIN_MARKER, agents,
                         "uninstall must strip council:begin/end when intact")
        self.assertNotIn(END_MARKER, agents)
        self.assertNotIn(ECHO_BEGIN, readme,
                         "uninstall must strip the README echo region "
                         "when intact")
        self.assertNotIn(ECHO_END, readme)
        # Non-council host text survives.
        self.assertIn(HOST_BODY_SENTINEL, agents,
                      "host body below the removed block must survive")
        self.assertIn(HOST_BODY_SENTINEL, readme,
                      "host README text outside the region must survive")

    def test_uninstall_keeps_edited_block_with_warning(self):
        self._full_install_with_hosts()
        # Manually edit INSIDE the managed AGENTS.md block.
        edited = "MANUAL-EDIT-UNINSTALL-b5e1"
        path = os.path.join(self.target, "AGENTS.md")
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        begin = next(i for i, ln in enumerate(lines) if ln.strip() == BEGIN_MARKER)
        end = next(i for i, ln in enumerate(lines)
                   if ln.strip() == END_MARKER and i > begin)
        body = lines[begin + 1:end]
        body[min(1, len(body) - 1)] = "- %s" % edited
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines[:begin + 1] + body + lines[end:]) + "\n")

        r = _run_uninstall(self.target)
        self.assertEqual(r.returncode, 0,
                         "edited-block guard must not crash uninstall:\n%s\n%s"
                         % (r.stdout[-3000:], r.stderr[-1000:]))
        out = r.stdout + r.stderr
        low = out.lower()
        self.assertIn(edited, self.read_host_file("AGENTS.md"),
                      "manually edited block must be LEFT UNTOUCHED")
        self.assertTrue("warning" in low,
                        "uninstall must print a WARNING about the edited "
                        "block:\n%s" % out[-2000:])
        self.assertTrue("agents" in low,
                        "WARNING must name AGENTS:\n%s" % out[-2000:])


# AI-5 host-side engine prune (T8; expected RED until the impl lands)

PRUNE_DIST_VERSION = "hwprune"


class PruneEngineHostTests(unittest.TestCase):
    """Contract: council_engine_prune (bash, managed_block.sh functions-only)
    keeps the $DIST_VERSION dir under .council/engine/, deletes every other
    DIST-SOURCE-bearing dir journalling `prune-engine` + dir name into
    pins.log BEFORE deletion; foreign dirs untouched; absent engine/ is a
    no-op (exit 0, pins.log byte-identical)."""

    def setUp(self):
        self.target = tempfile.mkdtemp(prefix="hw-prune-target.")
        self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)

    def run_prune(self):
        """Source managed_block.sh from the WORKING TREE (never an archive
        copy) with TARGET_ABS/DIST_VERSION exported; return CompletedProcess."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        lib = os.path.join(root, "dist", "components", "lib", "managed_block.sh")
        self.assertTrue(os.path.isfile(lib), "missing %s" % lib)
        env = os.environ.copy()
        env["TARGET_ABS"] = self.target
        env["DIST_VERSION"] = PRUNE_DIST_VERSION
        return _run([BASH, "-c",
                     "set -euo pipefail; source '%s'; council_engine_prune" % lib],
                    env=env)

    def mk_dir(self, name, dist_source=None):
        d = os.path.join(self.target, ".council", "engine", name)
        os.makedirs(d, exist_ok=True)
        if dist_source is not None:
            with open(os.path.join(d, "DIST-SOURCE"), "w", encoding="utf-8") as f:
                f.write(dist_source)
        return d

    def seed_pins(self):
        path = os.path.join(self.target, ".council", "pins.log")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        prior = "2026-12-23T00:00:00Z %s\n" % PRUNE_DIST_VERSION
        write_lf(path, prior)
        return prior.encode("utf-8")

    def test_stale_pruned_live_kept(self):
        live = self.mk_dir(PRUNE_DIST_VERSION, "generated=2026-12-23")
        old = self.mk_dir("old1", "generated=2026-01-01")
        r = self.run_prune()
        self.assertEqual(r.returncode, 0, "prune failed:\n%s" % (r.stdout + r.stderr))
        self.assertFalse(os.path.exists(old), "stale dir must be gone: %s" % old)
        self.assertTrue(os.path.isdir(live), "live dir ($DIST_VERSION) must survive")
        lines = [ln for ln in open(os.path.join(self.target, ".council",
                           "pins.log"), encoding="utf-8").read().splitlines()
                 if "prune-engine" in ln]
        self.assertEqual(len(lines), 1,
                         "exactly one prune line expected, got %r" % lines)
        self.assertIn("old1", lines[0])

    def test_journal_line_per_deletion(self):
        self.mk_dir("stale-a", "generated=2026-02-01")
        self.mk_dir("stale-b", "generated=2026-03-01")
        self.seed_pins()
        r = self.run_prune()
        self.assertEqual(r.returncode, 0, "prune failed:\n%s" % (r.stdout + r.stderr))
        text = open(os.path.join(self.target, ".council", "pins.log"),
                    encoding="utf-8").read()
        for d in ("stale-a", "stale-b"):
            hits = [ln for ln in text.splitlines()
                    if "prune-engine" in ln and d in ln]
            self.assertEqual(len(hits), 1,
                             "one journal line per deletion: expected exactly "
                             "one carrying %r, got %r" % (d, hits))

    def test_foreign_no_dist_source_survives(self):
        foreign = self.mk_dir("foreign-thing")  # NO DIST-SOURCE file
        stale = self.mk_dir("old2", "generated=2026-01-01")
        r = self.run_prune()
        self.assertEqual(r.returncode, 0, "prune failed:\n%s" % (r.stdout + r.stderr))
        self.assertTrue(os.path.isdir(foreign),
                        "foreign dir without DIST-SOURCE must NEVER be touched")
        self.assertFalse(os.path.exists(stale), "DIST-SOURCE stale dir must go")
        text = open(os.path.join(self.target, ".council", "pins.log"),
                    encoding="utf-8").read()
        self.assertNotIn("foreign-thing", text,
                         "foreign dir must NOT appear in the journal:\n%s" % text)

    def test_no_engine_dir_noop(self):
        before = self.seed_pins()
        r = self.run_prune()
        self.assertEqual(r.returncode, 0,
                         "absent .council/engine/ must be exit 0, got %d:\n%s"
                         % (r.returncode, r.stdout + r.stderr))
        with open(os.path.join(self.target, ".council", "pins.log"), "rb") as f:
            after = f.read()
        self.assertEqual(after, before,
                         "pins.log must stay byte-identical on the no-op path")


# ===========================================================================
# AI-6 echo-formulation D5 (sess-v4-docsep): the README echo line must be a
# PURE pointer to the single source of reading rules (AGENTS.md managed
# block) and must not duplicate layout facts (no table spread into README).
# Expected RED until MB_LINE in dist/components/lib/managed_block.sh is
# rewritten (old line lacks «единственный источник»).
# ===========================================================================


class ReadmeEchoD5Tests(unittest.TestCase):
    """Standalone per-class build (same fixture pattern as
    TestHostWiringGitignoreUninstall — one independent archive per class;
    extract_root redirected only for the class' duration)."""

    @classmethod
    def setUpClass(cls):
        cls._cleanup_dirs, dist_dir = _build_archive_workspace()
        cls.extract_root = os.path.dirname(dist_dir)
        cls._prev_extract_root = getattr(TestHostWiring, "extract_root", None)
        TestHostWiring.extract_root = cls.extract_root

    @classmethod
    def tearDownClass(cls):
        if cls._prev_extract_root is None:
            delattr(TestHostWiring, "extract_root")
        else:
            TestHostWiring.extract_root = cls._prev_extract_root
        for d in getattr(cls, "_cleanup_dirs", []):
            shutil.rmtree(d, ignore_errors=True)

    def setUp(self):
        self.target = tempfile.mkdtemp(prefix="hw-echo-target.")
        self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)
        readme = os.path.join(self.target, "README.md")
        with open(readme, "w", encoding="utf-8") as f:
            f.write("# Host readme\n\n%s\n" % HOST_BODY_SENTINEL)
        rc, out = _install(self.target)
        self.assertEqual(rc, 0, "install failed:\n%s" % out[-3000:])
        with open(readme, encoding="utf-8") as f:
            text = f.read()
        beg = next(i for i, ln in enumerate(text.splitlines())
                   if ln.strip() == ECHO_BEGIN)
        fin = next(i for i, ln in enumerate(text.splitlines())
                   if ln.strip() == ECHO_END and i > beg)
        # Region INCLUSIVE of both markers: exactly begin + ONE line + end.
        self.lines = text.splitlines()[beg:fin + 1]

    def test_echo_region_exactly_three_lines(self):
        self.assertEqual(len(self.lines), 3,
                         "echo region (markers inclusive) must be exactly "
                         "3 lines (begin, ONE echo line, end): %r"
                         % (self.lines,))
        self.assertEqual(self.lines[0].strip(), ECHO_BEGIN)
        self.assertEqual(self.lines[2].strip(), ECHO_END)
        self.assertTrue(self.lines[1].strip(),
                        "the single echo line must be non-empty")

    def test_echo_region_no_table_tokens(self):
        echo_line = self.lines[1]
        self.assertNotIn("|", echo_line,
                         "echo line must not carry table tokens (%r): %s"
                         % (echo_line, self.lines))
        for word in ("Путь", "Класс", "Глагол"):
            self.assertNotIn(word, echo_line,
                             "echo line must not spread the routing table "
                             "(found %r in %s)" % (word, echo_line))

    def test_echo_declares_single_source(self):
        echo_line = self.lines[1]
        self.assertIn("единственный источник", echo_line,
                      "echo line must declare the single source of reading "
                      "rules: %s" % echo_line)
        self.assertIn("AGENTS.md", echo_line,
                      "echo line must point at the AGENTS.md managed block: "
                      "%s" % echo_line)

    def test_echo_carries_no_layout_facts(self):
        echo_line = self.lines[1]
        self.assertNotIn("регламент и сессии", echo_line,
                         "echo line must not duplicate old layout facts "
                         "(second source of truth): %s" % echo_line)


if __name__ == "__main__":
    unittest.main()