#!/usr/bin/env python3
"""test_dist_dryrun_extensions.py — unittests for the EXTENDED dist/test-dry-run.sh.

Spec: sess-v4-dist-channel consensus D6 acceptance (target-task plan item 4).
The combined dry-run is the release gate BEFORE the first real host install;
the extended script must cover A1–A11, adding stages [7/16]…[16/16]:

    [7/16]  A1'  vendored hashes ↔ bundle.lock fail-closed at INSTALL
    [8/16]  A2'  opencode config: relative managed entry, foreign preserved
                 (retired aside not written, no /home/)
    [9/16]  A4   idempotent re-run (no sentinel loss)
    [10/16] A5+A5' partial failure + --components consistency + retired
                 aside removal on update
    [11/16] A7   uninstall three worlds
    [12/16] A8   two-machines rule (relative paths only)
    [13/16] A9   rebuild determinism
    [14/16] host-rules seed + byte-survival
    [15/16] A10  document-home pin: section delivery + core exclusion +
                 fail-closed tree digest
    [16/16] A11  implementation-home pin: section delivery + core exclusion +
                 fail-closed tree digest + skill-version pins

plus the documented test hook: env COUNCIL_DRYRUN_INJECT_A1P_SKIP=1 makes
stage [7/16] SKIP its wheel-corruption step — against a clean vendor tree the
A1' expect-fail cannot hold, so the script MUST exit non-zero (negative anchor
proving the stage has real bite instead of being a vacuous echo).

Hermeticity: T2/T3 run in a scratch council repo materialized from fixture
helpers of tests.test_dist_vendor_lock; build.sh under test reads ONLY the
repo it lives in, and the component repo comes from COUNCIL_DOCASSIST_REPO
pointing at a synthetic fixture — no real ~/projects/* repo is ever touched.

COST WARNING: T2 and T3 each execute the FULL dry-run (three builds with
offline wheel rebuilds + many installs); together they take roughly 4–8 min.
T1 is a pure source-read guard and runs nothing.

Run from repo root:
    python3 -m unittest tests.test_dist_dryrun_extensions -v
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.test_dist_vendor_lock import (  # noqa: E402
    _commit_all, _build_scratch_council_repo,
    _build_docassist_fixture, _build_council_docs_fixture,
    _build_council_impl_fixture,
)

try:
    from tests.support import BASH, require_bash, bash_path
except ImportError:
    from support import BASH, require_bash, bash_path


def setUpModule():
    require_bash()

WORKTREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY_RUN_SH_SRC = os.path.join(WORKTREE, "dist", "test-dry-run.sh")

# The acceptance tags exactly as they will appear inside pass "..." lines.
PASS_TAGS = ("A1'", "A2'", "A4", "A5'", "A7", "A8", "A9", "A10", "A11")

# The sixteen stage banners ([N/16] numbering, 1..16 inclusive).
STAGE_BANNERS = tuple("[%d/16]" % n for n in range(1, 17))

FINAL_LINE = "DRY-RUN PASSED"

HOOK_ENV = "COUNCIL_DRYRUN_INJECT_A1P_SKIP"


# ---------------------------------------------------------------------------
# T1 — static guard: the script source carries every acceptance tag
# ---------------------------------------------------------------------------
class TestDryRunStaticTags(unittest.TestCase):
    """Pure source-read guard: dist/test-dry-run.sh must carry the seven
    acceptance tags as pass-line arguments, all fourteen stage banners
    ([N/16] numbering), and retain the final "DRY-RUN PASSED" line.
    Runs NOTHING — constant cost."""

    def test_static_tags_present(self):
        self.assertTrue(os.path.isfile(DRY_RUN_SH_SRC),
                        "script missing: %s" % DRY_RUN_SH_SRC)
        with open(DRY_RUN_SH_SRC) as f:
            src = f.read()

        # Every acceptance tag appears on an actual pass() invocation line.
        for tag in PASS_TAGS:
            ok = any('pass "' in ln and tag in ln for ln in src.splitlines())
            self.assertTrue(ok,
                            "no pass() line carries tag %r" % tag)

        # All fourteen stage banners present.
        for banner in STAGE_BANNERS:
            self.assertIn(banner, src,
                          "stage banner %s missing from script" % banner)

        # Old [N/6], [N/13], [N/14] and [N/15] numbering fully retired; final
        # verdict retained.
        self.assertNotIn("[N/6]", src)
        self.assertFalse(any(("[%d/6]" % n) in src for n in range(1, 7)),
                         "old [N/6] banners must be renumbered to [N/16]")
        self.assertFalse(any(("[%d/13]" % n) in src for n in range(1, 14)),
                         "old [N/13] banners must be renumbered to [N/16]")
        self.assertFalse(any(("[%d/14]" % n) in src for n in range(1, 15)),
                         "old [N/14] banners must be renumbered to [N/16]")
        self.assertFalse(any(("[%d/15]" % n) in src for n in range(1, 16)),
                         "old [N/15] banners must be renumbered to [N/16]")
        self.assertIn(FINAL_LINE, src,
                      "final verdict line %r must remain" % FINAL_LINE)


# ---------------------------------------------------------------------------
# T1b — static guard (BLG-sess-v3--18): smoke archives never clobber dist/out/
# ---------------------------------------------------------------------------
BUILD_SH_SRC = os.path.join(WORKTREE, "dist", "build.sh")


class TestSmokeArchivesIsolated(unittest.TestCase):
    """BLG-sess-v3--18 (origin sess-v3-control-procfix/architect): smoke builds
    from test-dry-run.sh must land in the script's PRIVATE temp dir, never the
    release-staging dist/out/ — and build.sh must honour the redirect via
    COUNCIL_OUT_DIR.  Runs NOTHING — constant cost, same class of guard as T1."""

    def test_dry_run_redirects_build_output(self):
        with open(DRY_RUN_SH_SRC) as f:
            src = f.read()
        self.assertIn("COUNCIL_OUT_DIR", src,
                      "dry-run must redirect build output via COUNCIL_OUT_DIR "
                      "(BLG-sess-v3--18)")
        # No build artifact may be read from the release-staging directory:
        # every archive path must go through the redirected OUT_DIR/keep copies.
        self.assertNotIn('$SCRIPT_DIR/out', src,
                         "dry-run must not read archives from $SCRIPT_DIR/out "
                         "(release staging clobber class, BLG-sess-v3--18)")

    def test_build_sh_honors_out_dir_override(self):
        with open(BUILD_SH_SRC) as f:
            src = f.read()
        self.assertIn('COUNCIL_OUT_DIR:-$SCRIPT_DIR/out', src,
                      "build.sh must default OUT_DIR to dist/out/ but honour "
                      "COUNCIL_OUT_DIR override (BLG-sess-v3--18)")


# ---------------------------------------------------------------------------
# Shared live-run machinery (T2/T3): hermetic scratch repo + fixture env
# ---------------------------------------------------------------------------
def _seed_host_manifest_corpus(repo):
    """Seed parseable docs corpora into the scratch repo and commit them.

    Stage [2/16] of the dry-run requires BOTH host manifests.  gen_manifest.py
    exits 2 on unparsable headers ("required key(s) ... empty metadata block"):
    the HOST scan hits docs/spec/<id>/ (fix = one seeded doc), the CORE scan
    hits every .council/docs/spec/*/index.md copied from the synthetic sources
    (fix = give EACH synth spec file a minimal valid header per
    tools/docmeta.py REQUIRED_KEYS).  Without both, EVERY live run dies at the
    manifest stage regardless of what stage under test exists (fixture gap, not
    product bug: the same check passes on a real checkout whose corpus has
    proper frontmatter)."""
    seed_rel = os.path.join("docs", "spec", "dryrun-seed", "index.md")
    path = os.path.join(repo, seed_rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join([
            "# DryRun Seed Spec",
            "id: dryrun-seed",
            "title: DryRun Seed",
            "Version: 0.0.1",
            "Status: draft",
            "Abstraction: reference",
            "changelog-path: CHANGELOGS/dryrun-seed.changes.md",
            "",
            "Seed document so manifest generation has something to index.",
            "",
        ]))
    cl = os.path.join(repo, "CHANGELOGS", "dryrun-seed.changes.md")
    os.makedirs(os.path.dirname(cl), exist_ok=True)
    with open(cl, "w") as f:
        f.write("# changelog\n")
    # Every synthetic spec index.md must carry a parsable header: the installed
    # host's CORE manifest is generated over the whole .council tree.
    for rel in ("docs/spec/documentation-rules/index.md",
                "docs/spec/documenter-service/index.md",
                "docs/spec/protocol-core/index.md",
                "docs/spec/glossary/index.md",
                "docs/spec/archive/index.md"):
        p = os.path.join(repo, rel)
        if not os.path.isfile(p):
            continue
        did = os.path.basename(os.path.dirname(rel))
        with open(p, "w") as f:
            f.write("\n".join([
                "# %s" % did.title(),
                "id: %s" % did,
                "title: %s" % did.title(),
                "Version: 0.0.1",
                "Status: draft",
                "Abstraction: reference",
                "changelog-path: CHANGELOGS/%s.changes.md" % did,
                "",
                "Synthetic corpus entry for hermetic dry-run fixtures.",
                "",
            ]))
            cpath = os.path.join(repo, "CHANGELOGS", "%s.changes.md" % did)
            os.makedirs(os.path.dirname(cpath), exist_ok=True)
            if not os.path.isfile(cpath):
                with open(cpath, "w") as f:
                    f.write("# changelog\n")
    _commit_all(repo, "seed manifest corpus + tool closure")


class _LiveRunMixin(unittest.TestCase):
    """Scratch council repo (fixture dist/ content) with a relock-derived
    bundle.lock, plus COUNCIL_DOCASSIST_REPO fixture env.  Built ONCE per test
    class: the offline wheel rebuild dominates runtime and every scenario only
    READS this tree (each dry-run execution creates its own mktemp $WORK that
    the script's EXIT trap removes; dist/out/ churn is contained inside it)."""

    # build.sh stages `copy_core "tools"` wholesale; the shared builder fills
    # tools/ with a single placeholder check_all.py, but install AC-4 generates
    # BOTH manifests via .council/tools/gen_manifest.py (which imports docmeta
    # + tests_helpers + gen_manifest from its own dir).  Without these real
    # copies EVERY live run dies at the [2/16] manifest stage — fixture gap in
    # the shared builder, patched here locally (test_dist_vendor_lock.py is
    # out of scope for this task).
    _HOST_TOOL_CLOSURE = ("gen_manifest.py", "docmeta.py", "tests_helpers.py",
                          "header_geometry.py")
    _HOST_TOOL_CLOSURE_DIRS = ("gen_manifest_lib", "docmeta_lib",
                               "tests_helpers_lib", "header_geometry_lib")

    @classmethod
    def _install_tool_closure(cls, repo):
        src_tools = os.path.join(WORKTREE, "tools")
        dst_tools = os.path.join(repo, "tools")
        for name in cls._HOST_TOOL_CLOSURE:
            shutil.copy(os.path.join(src_tools, name),
                        os.path.join(dst_tools, name))
        for name in cls._HOST_TOOL_CLOSURE_DIRS:
            shutil.copytree(
                os.path.join(src_tools, name),
                os.path.join(dst_tools, name),
                ignore=shutil.ignore_patterns("__pycache__"))

    @classmethod
    def setUpClass(cls):
        cls._fx_tmp = tempfile.mkdtemp(prefix="dd-fixtures.")
        cls.docassist_repo, _, _ = _build_docassist_fixture(cls._fx_tmp)
        cls.council_docs_repo = _build_council_docs_fixture(
            cls._fx_tmp, real_writers=True)
        cls.council_impl_repo = _build_council_impl_fixture(
            cls._fx_tmp, real_skills=True)

        cls._ws_tmp = tempfile.mkdtemp(prefix="dd-ws.")
        cls.repo = _build_scratch_council_repo(cls._ws_tmp)
        cls._install_tool_closure(cls.repo)
        _seed_host_manifest_corpus(cls.repo)  # commits seed + closure together
        env = os.environ.copy()
        env.pop("COUNCIL_ALLOW_DIRTY", None)
        env["COUNCIL_DOCASSIST_REPO"] = cls.docassist_repo
        env["COUNCIL_DOCS_REPO"] = cls.council_docs_repo
        env["COUNCIL_IMPL_REPO"] = cls.council_impl_repo
        r = subprocess.run([BASH, "dist/build.sh", "--relock"],
                           cwd=cls.repo, env=env,
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise AssertionError(
                "--relock failed:\n%s\n%s" % (r.stdout[-3000:],
                                              r.stderr[-1000:]))
        _commit_all(cls.repo, "relock lock")

    @classmethod
    def tearDownClass(cls):
        for attr in ("_fx_tmp", "_ws_tmp"):
            shutil.rmtree(getattr(cls, attr, ""), ignore_errors=True)

    def run_dry_run(self, extra_env=None):
        """Execute bash dist/test-dry-run.sh inside the scratch repo with the
        fixture env; TMPDIR_OPENCODE pointed at a private temp dir; cwd=repo
        root; timeout 500 s.  Returns CompletedProcess (text mode)."""
        tmp_open = tempfile.mkdtemp(prefix="dd-tmp.", dir=self._ws_tmp)
        env = os.environ.copy()
        env.pop("COUNCIL_ALLOW_DIRTY", None)
        env["COUNCIL_DOCASSIST_REPO"] = self.docassist_repo
        env["COUNCIL_DOCS_REPO"] = self.council_docs_repo
        env["COUNCIL_IMPL_REPO"] = self.council_impl_repo
        # POSIX spelling: bash-side mktemp/tar reject Windows drive paths
        # ("Cannot connect to C:" from GNU tar).
        env["TMPDIR_OPENCODE"] = bash_path(tmp_open)
        if extra_env:
            env.update(extra_env)
        try:
            return subprocess.run(
                [BASH, os.path.join("dist", "test-dry-run.sh")],
                cwd=self.repo, env=env,
                capture_output=True, text=True, timeout=500,
            )
        finally:
            shutil.rmtree(tmp_open, ignore_errors=True)


# ---------------------------------------------------------------------------
# T2 — live gate: the whole extended dry-run passes against fixture repos
# ---------------------------------------------------------------------------
class TestLiveDryRunGate(_LiveRunMixin):
    """Runs the FULL extended dry-run hermetically.  COST: three builds +
    many installs (~2–4 min alone); RED baseline expected until the script
    gains stages [7/16]…[16/16]."""

    def test_live_dry_run_passes_with_all_tags(self):
        result = self.run_dry_run()
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0,
                         "dry-run exited non-zero:\n%s\n%s"
                         % (result.stdout[-4000:], result.stderr[-1500:]))
        self.assertIn(FINAL_LINE, result.stdout,
                      "final verdict %r absent from stdout" % FINAL_LINE)
        for tag in PASS_TAGS:
            self.assertIn(tag, out,
                          "acceptance tag %r absent from dry-run output" % tag)
        for banner in STAGE_BANNERS:
            self.assertIn(banner, out,
                          "stage banner %s absent from dry-run output"
                          % banner)


# ---------------------------------------------------------------------------
# T3 — negative anchor: the A1' injection hook proves the stage has bite
# ---------------------------------------------------------------------------
class TestA1PNegativeAnchor(_LiveRunMixin):
    """Same full dry-run as T2, but COUNCIL_DRYRUN_INJECT_A1P_SKIP=1 skips
    the wheel corruption of stage [7/16]; a clean vendor tree cannot trigger
    the mismatch the stage expects, so fail() must fire → rc != 0 and no
    final verdict.  COST: another full run (~2–4 min)."""

    def test_inject_hook_makes_a1p_stage_fail(self):
        result = self.run_dry_run({HOOK_ENV: "1"})
        out = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0,
                            "hook=%s=1 must abort at stage [7/16] (clean "
                            "tree ⇒ no mismatch ⇒ A1' cannot pass):\n%s\n%s"
                            % (HOOK_ENV, result.stdout[-4000:],
                               result.stderr[-1500:]))
        self.assertNotIn(FINAL_LINE, result.stdout,
                         "%r printed despite the injected A1' skip"
                         % FINAL_LINE)
        # The failure must be attributable to stage [7/16]: either the
        # banner was reached without a later pass, or the fail() message
        # itself names the stage/tag.
        reached_banner = "[7/16]" in out
        fail_names_a1p = any(
            ln.startswith("FAIL:") and ("A1'" in ln or "[7/16]" in ln)
            for ln in out.splitlines())
        self.assertTrue(reached_banner or fail_names_a1p,
                        "non-zero exit not traceable to stage [7/16]/A1':\n"
                        "%s" % out[-4000:])


if __name__ == "__main__":
    unittest.main()