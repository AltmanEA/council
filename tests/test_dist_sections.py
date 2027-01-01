#!/usr/bin/env python3
"""test_dist_sections.py — unittests for dist/install.sh sectioned install.

Spec: sess-v4-dist-channel consensus D1/D3 (Action Item 2, plan item 2).
install.sh becomes a thin orchestrator over components/install.d/NN-*.sh
fragments with a common section interface (install_section_/verify_section_/
rollback_section_), per-section completion markers under
.council/.install/<name>.complete, --components selection validated against
the discovered fragments, fail-closed bundle.lock verification at INSTALL
time, and idempotent re-runs (marker + verify ⇒ skipping).

The existing council behavior (core/templates/opencode/metadata/gitignore/
hooks/telemetry/verify) must survive the move into fragment 10-council.sh
unchanged except markers + idempotent skip.  The docassist section is
plan ITEM 3 — NOT specified here beyond name validation and the bundle lock
(the aside section was retired — track 0′, 2026-12-31).

All git activity uses synthetic fixture repos (helpers imported from
tests.test_dist_vendor_lock); COUNCIL_DOCS_REPO and COUNCIL_IMPL_REPO always
point at the fixtures — the build under test never touches any real repo.

Run from repo root:
    python3 -m unittest tests.test_dist_sections -v
"""

import os
import shutil
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.test_dist_vendor_lock import (  # noqa: E402
    _run, _commit_all, _build_scratch_council_repo,
    _build_council_docs_fixture,
    _build_council_impl_fixture,
)

try:
    from tests.support import BASH, require_bash
except ImportError:
    from support import BASH, require_bash


def setUpModule():
    require_bash()

DIST_NAME = "council-dist"
BUILD_VERSION = "sectest"

# AC-5 required-file set preserved by the council section (spec §Tests 7).
AC5_FILES = (
    ".council/tools/check_protocol.py",
    ".council/update.sh",
    "AGENTS.md",
    ".council/docs/spec/documentation-rules/index.md",
)


def _first_line_containing(text, needle):
    """First line of text containing needle, or None."""
    for line in text.splitlines():
        if needle in line:
            return line
    return None


class SectionInstallMixin(unittest.TestCase):
    """Builds one archive (relock → build sectest), extracts it, installs.

    setUp builds the bundle ONCE per test (offline wheel rebuild dominates
    runtime; kept out of setUpClass so each test mutates its own extracted
    tree).  The component fixture repos are class-wide read-only inputs.
    """

    @classmethod
    def setUpClass(cls):
        cls._fx_tmp = tempfile.mkdtemp(prefix="ds-fixtures.")
        cls.council_docs_repo = _build_council_docs_fixture(cls._fx_tmp)
        cls.council_impl_repo = _build_council_impl_fixture(cls._fx_tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, "_fx_tmp", ""), ignore_errors=True)

    # -- bundle construction ---------------------------------------------------

    def _build_bundle(self):
        """Scratch council repo (fixture dist/ content) → --relock → commit →
        build sectest.  Returns the built archive path."""
        ws = tempfile.mkdtemp(prefix="ds-ws.")
        self.addCleanup(shutil.rmtree, ws, ignore_errors=True)
        repo = _build_scratch_council_repo(ws)
        env = os.environ.copy()
        env.pop("COUNCIL_ALLOW_DIRTY", None)
        env["COUNCIL_DOCS_REPO"] = self.council_docs_repo
        env["COUNCIL_IMPL_REPO"] = self.council_impl_repo

        r = _run([BASH, "dist/build.sh", "--relock"], cwd=repo, env=env)
        self.assertEqual(r.returncode, 0,
                         "--relock failed:\n%s\n%s" % (r.stdout[-3000:],
                                                       r.stderr[-1000:]))
        _commit_all(repo, "relock lock")

        r = _run([BASH, "dist/build.sh", BUILD_VERSION],
                 cwd=repo, env=env)
        self.assertEqual(r.returncode, 0,
                         "build failed:\n%s\n%s" % (r.stdout[-3000:],
                                                    r.stderr[-1000:]))
        archive = os.path.join(repo, "dist", "out",
                               "%s-%s.tar.gz" % (DIST_NAME, BUILD_VERSION))
        self.assertTrue(os.path.isfile(archive),
                        "archive not produced: %s" % archive)
        return archive

    def setUp(self):
        self.archive = self._build_bundle()

    # -- extraction + install helpers ------------------------------------------

    def extract_archive(self):
        """Extract the archive into a fresh temp dir; remember paths.

        Sets self.extract_root (parent of DIST_NAME) and self.dist_dir
        (<extract_root>/council-dist).
        """
        self.extract_root = tempfile.mkdtemp(prefix="ds-extract.")
        self.addCleanup(shutil.rmtree, self.extract_root,
                        ignore_errors=True)
        with tarfile.open(self.archive, "r:gz") as tf:
            names = tf.getnames()
            tf.extractall(self.extract_root)
        self.dist_dir = os.path.join(self.extract_root, DIST_NAME)
        self.assertTrue(os.path.isdir(self.dist_dir),
                        "archive lacks %s/: %r"
                        % (DIST_NAME, sorted(names)[:20]))
        return self.dist_dir

    def make_target(self):
        """Fresh empty host directory for an install run."""
        target = tempfile.mkdtemp(prefix="ds-target.")
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        return target

    def run_install(self, dist_dir=None, target=None, extra_args=None,
                    mode="init"):
        """Run install.sh against <target>; returns CompletedProcess.

        Default flags: init mode, --project-name sectest, --skip-deps-check.
        Pass extra_args to override the flag set (e.g. --components=...).
        """
        dist_dir = dist_dir or self.dist_dir
        if target is None:
            target = self.make_target()
        cmd = [BASH, os.path.join(dist_dir, "install.sh"),
               "--target", target]
        if extra_args is None:
            cmd += ["--mode", mode, "--project-name", "sectest",
                    "--skip-deps-check"]
        else:
            cmd += list(extra_args)
        return _run(cmd, cwd=dist_dir)


# ---------------------------------------------------------------------------
# Test 1: per-section completion markers written on install
# ---------------------------------------------------------------------------
class TestSectionMarkers(SectionInstallMixin):
    """Init install lands .council/ AND writes the council section marker
    .council/.install/council.complete containing "council=<DIST_VERSION>"."""

    def test_install_creates_sections_markers(self):
        self.extract_archive()
        target = self.make_target()
        result = self.run_install(target=target)
        self.assertEqual(result.returncode, 0,
                         "install failed:\n%s\n%s" % (result.stdout[-3000:],
                                                      result.stderr[-1000:]))
        council = os.path.join(target, ".council")
        self.assertTrue(os.path.isdir(council),
                        ".council/ must exist after init install")
        marker = os.path.join(council, ".install", "council.complete")
        self.assertTrue(os.path.isfile(marker),
                        "section marker missing: %s" % marker)
        with open(marker) as f:
            content = f.read()
        self.assertIn("council=", content,
                      "marker must carry 'council=<DIST_VERSION>', got %r"
                      % content)
        version = content.split("council=", 1)[1].strip().splitlines()[0]
        self.assertTrue(version,
                        "marker value after 'council=' must be non-empty")


# ---------------------------------------------------------------------------
# Test 2: idempotent re-run via marker + verify
# ---------------------------------------------------------------------------
class TestRerunIdempotent(SectionInstallMixin):
    """Second install.sh run exits 0, prints the council skipping line, and
    leaves the installed tree intact (a sentinel survives)."""

    def test_rerun_idempotent(self):
        self.extract_archive()
        target = self.make_target()
        r1 = self.run_install(target=target)
        self.assertEqual(r1.returncode, 0,
                         "first install failed:\n%s\n%s"
                         % (r1.stdout[-3000:], r1.stderr[-1000:]))
        # Sentinel inside the installed framework — must survive the re-run.
        sentinel_dir = os.path.join(target, ".council", "tools")
        os.makedirs(sentinel_dir, exist_ok=True)
        sentinel = os.path.join(sentinel_dir, "SENTINEL.txt")
        with open(sentinel, "w") as f:
            f.write("do-not-touch\n")

        r2 = self.run_install(target=target)
        self.assertEqual(r2.returncode, 0,
                         "second install failed:\n%s\n%s"
                         % (r2.stdout[-3000:], r2.stderr[-1000:]))
        out = r2.stdout + r2.stderr
        line = _first_line_containing(out, "[section council]")
        self.assertIsNotNone(line,
                             "re-run must print a '[section council]' line:\n"
                             "%s" % out[-3000:])
        self.assertIn("skipping", line,
                      "council section must be skipped on re-run, got: %s"
                      % line)
        self.assertTrue(os.path.isfile(sentinel),
                        "sentinel inside .council/tools/ must survive the "
                        "idempotent re-run")


# ---------------------------------------------------------------------------
# Test 3: bogus marker + failing verify ⇒ reinstall (never silent skip)
# ---------------------------------------------------------------------------
class TestMarkerVerifyFailureReinstalls(SectionInstallMixin):
    """A garbage marker left BEFORE install must not trigger a skip: the
    section reinstalls and the run still succeeds."""

    def test_marker_verify_failure_reinstalls(self):
        self.extract_archive()
        target = self.make_target()
        # Bogus marker present before anything was ever installed.
        install_dir = os.path.join(target, ".council", ".install")
        os.makedirs(install_dir, exist_ok=True)
        with open(os.path.join(install_dir, "council.complete"), "w") as f:
            f.write("council=bogus-not-a-real-marker\n")

        result = self.run_install(target=target)
        self.assertEqual(result.returncode, 0,
                         "install must proceed past a bogus marker:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        out = result.stdout + result.stderr
        council_lines = [ln for ln in out.splitlines()
                         if "[section council]" in ln]
        for ln in council_lines:
            self.assertNotIn("skipping", ln,
                             "bogus marker must NOT cause a council skip: %s"
                             % ln)
        # Sanity: the install actually happened (framework files present).
        self.assertTrue(os.path.isfile(
                            os.path.join(target, ".council", "tools",
                                         "check_protocol.py")),
                        "framework must be installed after recovery re-run")


# ---------------------------------------------------------------------------
# Test 4: --components validation
# ---------------------------------------------------------------------------
class TestUnknownComponentFatal(SectionInstallMixin):
    """A requested component with no fragment on disk ⇒ ERROR exit 1."""

    def test_unknown_component_fatal(self):
        self.extract_archive()
        result = self.run_install(
            extra_args=["--mode", "init", "--project-name", "sectest",
                        "--skip-deps-check", "--components=council,bogus"])
        self.assertEqual(result.returncode, 1,
                         "unknown component must exit 1 (got %d):\n%s\n%s"
                         % (result.returncode, result.stdout[-3000:],
                            result.stderr[-1000:]))
        out = result.stdout + result.stderr
        self.assertIn("unknown component", out.lower(),
                      "output must name the unknown component:\n%s"
                      % out[-3000:])
        self.assertIn("bogus", out,
                      "error output must mention the offending name")


# ---------------------------------------------------------------------------
# Test 5: council-only selection without bundle.lock stays green
# ---------------------------------------------------------------------------
class TestComponentsSelectionCouncilOnly(SectionInstallMixin):
    """Framework-only host install keeps working: vendor/ + bundle.lock
    deleted from the extracted dist, --components=council installs ok
    (no lock ⇒ nothing to verify)."""

    def test_components_selection_council_only(self):
        dist_dir = self.extract_archive()
        vendor = os.path.join(dist_dir, "vendor")
        if os.path.isdir(vendor):
            shutil.rmtree(vendor)
        lock = os.path.join(dist_dir, "bundle.lock")
        if os.path.isfile(lock):
            os.remove(lock)
        target = self.make_target()
        result = self.run_install(dist_dir=dist_dir, target=target,
                                  extra_args=["--mode", "init",
                                              "--project-name", "sectest",
                                              "--skip-deps-check",
                                              "--components=council"])
        self.assertEqual(result.returncode, 0,
                         "council-only install without lock must succeed:\n"
                         "%s\n%s" % (result.stdout[-3000:],
                                     result.stderr[-1000:]))
        # The framework itself still landed fully.
        for rel in AC5_FILES:
            self.assertTrue(
                os.path.isfile(os.path.join(target, rel)),
                "framework-only install missing required file: %s" % rel)


# ---------------------------------------------------------------------------
# Test 6: fail-closed bundle verification at install time
# ---------------------------------------------------------------------------
class TestBundleLockMismatchFatal(SectionInstallMixin):
    """With the full archive (vendor/ + bundle.lock), corrupting ONE vendored
    wheel makes the default install exit 1 with FATAL mismatch — before
    any section runs."""

    def test_bundle_lock_mismatch_fatal(self):
        dist_dir = self.extract_archive()
        target = self.make_target()
        wheels_dir = os.path.join(dist_dir, "vendor", "wheels")
        wheels = [n for n in os.listdir(wheels_dir) if n.endswith(".whl")]
        self.assertEqual(len(wheels), 1,
                         "expected exactly one vendored wheel: %r" % wheels)
        victim = os.path.join(wheels_dir, wheels[0])
        self.assertTrue(os.path.isfile(victim),
                        "expected vendored wheel file: %s" % victim)
        with open(victim, "ab") as f:
            f.write(b"\n# corruption probe - digest must change\n")

        result = self.run_install(dist_dir=dist_dir, target=target)
        self.assertEqual(result.returncode, 1,
                         "corrupted vendor tree must abort install (exit 1):\n"
                         "%s\n%s" % (result.stdout[-3000:],
                                     result.stderr[-1000:]))
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out,
                      "mismatch must be reported as FATAL:\n%s" % out[-3000:])
        self.assertIn("mismatch", out.lower(),
                      "output must mention mismatch:\n%s" % out[-3000:])
        # Fail-CLOSED: verification precedes every section — nothing installed.
        self.assertFalse(os.path.exists(os.path.join(target, ".council")),
                         "no section may run before bundle verification")


# ---------------------------------------------------------------------------
# Test 7: regression guard — pre-existing council behavior unchanged
# ---------------------------------------------------------------------------
class TestOldInstallPathsStillGreen(SectionInstallMixin):
    """Regression guard: the legacy install outcome survives the sectioning —
    AC-5 file set present, opencode.jsonc wired to ./.council/skills."""

    def test_old_install_paths_still_green(self):
        self.extract_archive()
        target = self.make_target()
        result = self.run_install(target=target)
        self.assertEqual(result.returncode, 0,
                         "install failed:\n%s\n%s" % (result.stdout[-3000:],
                                                      result.stderr[-1000:]))
        for rel in AC5_FILES:
            self.assertTrue(
                os.path.isfile(os.path.join(target, rel)),
                "AC-5 required file missing after sectioned install: %s" % rel)
        opencode = os.path.join(target, "opencode.jsonc")
        self.assertTrue(os.path.isfile(opencode),
                        "opencode.jsonc must be created by init install")
        with open(opencode) as f:
            cfg = f.read()
        self.assertIn("./.council/skills", cfg,
                      "opencode.jsonc must wire ./.council/skills:\n%s" % cfg)


# ---------------------------------------------------------------------------
# Test 8: archive ships the section fragments
# ---------------------------------------------------------------------------
class TestArchiveContainsComponents(SectionInstallMixin):
    """The built archive carries the section fragments — the orchestrator has
    something to orchestrate (10-council, 15-docshome, 16-implhome, 20-docassist)."""

    def test_archive_contains_components(self):
        expected = (
            "council-dist/components/install.d/10-council.sh",
            "council-dist/components/install.d/15-docshome.sh",
            "council-dist/components/install.d/16-implhome.sh",
            "council-dist/components/install.d/20-docassist.sh",
        )
        with tarfile.open(self.archive, "r:gz") as tf:
            names = set(tf.getnames())
        for entry in expected:
            self.assertIn(entry, names,
                          "archive must contain %s (found %d entries)"
                          % (entry, len(names)))


# ---------------------------------------------------------------------------
# Test 9: VA1 document-home section (15-docshome)
# ---------------------------------------------------------------------------
class TestDocHomeSection(SectionInstallMixin):
    """VA1: the documentation skill and writer cluster are delivered by the
    15-docshome section from vendor/council-docs/, not from core."""

    def test_docshome_section_delivers_skill_and_writers(self):
        self.extract_archive()
        target = self.make_target()
        result = self.run_install(target=target)
        self.assertEqual(result.returncode, 0,
                         "install failed:\n%s\n%s" % (result.stdout[-3000:],
                                                      result.stderr[-1000:]))
        for rel in (".council/skills/documentation/SKILL.md",
                    ".council/tools/header_geometry.py",
                    ".council/tools/docmeta.py",
                    ".council/tools/gen_manifest.py",
                    ".council/tools/bump_version.py",
                    ".council/tools/check_docs.py",
                    ".council/tools/classify_bump.py",
                    ".council/tools/tests_helpers.py",
                    ".council/.install/docshome.complete"):
            self.assertTrue(os.path.isfile(os.path.join(target, rel)),
                            "missing after install: %s" % rel)
        self.assertFalse(
            os.path.exists(os.path.join(
                target, ".council", ".agents", "skills", "documentation")),
            "documentation skill must not be installed from core (.agents)")
        with open(os.path.join(target, ".council", "core-manifest.txt")) as f:
            manifest = f.read()
        self.assertNotIn("docmeta.py", manifest)
        self.assertNotIn("classify_bump.py", manifest)
        self.assertNotIn("skills/documentation", manifest)

    def test_council_only_selection_has_no_docshome_state(self):
        self.extract_archive()
        target = self.make_target()
        result = self.run_install(
            target=target,
            extra_args=["--mode", "init", "--project-name", "sectest",
                        "--skip-deps-check", "--components=council"])
        self.assertEqual(result.returncode, 0,
                         "council-only install failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        self.assertFalse(
            os.path.exists(os.path.join(target, ".council", ".install",
                                        "docshome.complete")),
            "docshome marker must not exist when the section was not selected")
        self.assertFalse(
            os.path.exists(os.path.join(target, ".council", "tools",
                                        "docmeta.py")),
            "doc-home writer must not appear when docshome was not selected")


# ---------------------------------------------------------------------------
# Test 10: VB implementation-home section (16-implhome)
# ---------------------------------------------------------------------------
class TestImplHomeSection(SectionInstallMixin):
    """VB: the implementation and decomposition skills are delivered as-is by
    the 16-implhome section from vendor/council-impl/, not from core; the two
    SKILL.md metadata.version values are checked fail-closed against the lock
    skill pins."""

    def test_implhome_section_delivers_skills(self):
        self.extract_archive()
        target = self.make_target()
        result = self.run_install(target=target)
        self.assertEqual(result.returncode, 0,
                         "install failed:\n%s\n%s" % (result.stdout[-3000:],
                                                      result.stderr[-1000:]))
        for rel in (".council/skills/implementation/SKILL.md",
                    ".council/skills/implementation/helpers/path-gate.sh",
                    ".council/skills/decomposition/SKILL.md",
                    ".council/skills/decomposition/helpers/boundary_check.py",
                    ".council/.install/implhome.complete"):
            self.assertTrue(os.path.isfile(os.path.join(target, rel)),
                            "missing after install: %s" % rel)
        for name in ("implementation", "decomposition"):
            self.assertFalse(
                os.path.exists(os.path.join(
                    target, ".council", ".agents", "skills", name)),
                "%s skill must not be installed from core (.agents)" % name)
        with open(os.path.join(target, ".council", "core-manifest.txt")) as f:
            manifest = f.read()
        self.assertNotIn("skills/implementation", manifest)
        self.assertNotIn("skills/decomposition", manifest)
        with open(os.path.join(target, ".council", "bundle.lock")) as f:
            lock = f.read()
        self.assertIn("council_impl_skill_implementation=1.13.0", lock)
        self.assertIn("council_impl_skill_decomposition=1.8.0", lock)

    def test_council_only_selection_has_no_implhome_state(self):
        self.extract_archive()
        target = self.make_target()
        result = self.run_install(
            target=target,
            extra_args=["--mode", "init", "--project-name", "sectest",
                        "--skip-deps-check", "--components=council"])
        self.assertEqual(result.returncode, 0,
                         "council-only install failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        self.assertFalse(
            os.path.exists(os.path.join(target, ".council", ".install",
                                        "implhome.complete")),
            "implhome marker must not exist when the section was not selected")
        self.assertFalse(
            os.path.exists(os.path.join(target, ".council", "skills",
                                        "implementation")),
            "implementation skill must not appear when implhome was not selected")

    def test_skill_version_pin_mismatch_fails_closed(self):
        dist_dir = self.extract_archive()
        lock = os.path.join(dist_dir, "bundle.lock")
        with open(lock, encoding="utf-8") as f:
            text = f.read()
        text = text.replace("council_impl_skill_implementation=1.13.0",
                            "council_impl_skill_implementation=9.9.9")
        with open(lock, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        target = self.make_target()
        result = self.run_install(dist_dir=dist_dir, target=target)
        self.assertEqual(result.returncode, 1,
                         "skill-version pin mismatch must abort install:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        out = result.stdout + result.stderr
        self.assertIn("section implhome", out)
        self.assertIn("version", out.lower())


if __name__ == "__main__":
    unittest.main()