# -*- coding: utf-8 -*-
"""test_dist_uninstall_sections.py — unittests for plan item 3 behavior.

Spec: sess-v4-dist-channel consensus D3.3 (three-world uninstall) / D3.5
(occupied keys warn-not-overwrite) / D3.1+D5 (fail-closed sums on UPDATE,
section re-install) / A7 acceptance.  Operator decision 2026-12-21: python
world lives in the dedicated ``.council/venv`` — the host ``.venv`` is NEVER
touched.  Track (0′, 2026-12-31): the opencode-aside section was retired, so
fresh installs never create aside state while update.sh migrates legacy hosts
(notice + managed removal, pattern TRANSLATOR_REMOVED).

Covers the §Tests T1–T10 anchors of the target task:

  T1   docassist section green path (venv + importable + marker + version)
  T2   framework-only distribution (no vendor/, no bundle.lock): docassist
       section SKIPPED, install stays green
  T3   retired aside removal on update: legacy marker/vendor/managed plugin
       registration removed with notice, foreign config preserved; a corrupt
       config never fails the update (notice-only)
  T4   fresh full install carries NO retired aside state (marker, vendor
       tree, plugin registration) and keeps the managed skills entry
  T5   uninstall three worlds (config / python / .council → backup)
  T6   uninstall without .council ⇒ exit 1 + FATAL-ish message
  T7   --components=council skips docassist (and never creates aside state);
       later uninstall clean
  T8   update.sh section path (bundle.lock lands on host, sections
       re-installed idempotently, --force re-run stays green)
  T9   update fail-closed: corrupted vendored wheel rejected AFTER the
       archive-level sum passes; host state untouched
  T10  shared bundle_verify helper: exists and is sourced by both
       install.sh and update.sh (grep-level regression guard)

All git activity uses synthetic fixture repos (helpers imported from
tests.test_dist_vendor_lock); COUNCIL_DOCASSIST_REPO always points at the
fixture — the build under test never touches any real repo.

Run from repo root:
    python3 -m unittest tests.test_dist_uninstall_sections -v
"""

import glob
import hashlib
import json
import os
import shutil
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.test_dist_vendor_lock import (  # noqa: E402
    _run, _commit_all, _build_scratch_council_repo,
    _build_docassist_fixture, _build_council_docs_fixture,
    _build_council_impl_fixture,
)

try:
    from tests.support import BASH, require_bash, bash_path
except ImportError:
    from support import BASH, require_bash, bash_path


def setUpModule():
    require_bash()

DIST_NAME = "council-dist"

# Spec constants (target-task §A/§C) — asserted against observable output.
# ASIDE_PLUGIN_PATH is the RETIRED managed registration (legacy pre-0′ hosts).
ASIDE_PLUGIN_PATH = "./.council/vendor/opencode-aside/plugin/aside"
FOREIGN_ENTRY = "./plugins/mine"
SKILLS_ENTRY = "./.council/skills"


def _first_line_containing(text, needle):
    """First line of text containing needle, or None."""
    for line in text.splitlines():
        if needle in line:
            return line
    return None


def _load_jsonc(path):
    """Parse a JSONC file: strip // comments line-wise with string-awareness
    (the same logic as the 10-council.sh merge heredoc), then json.loads.

    Returns (parsed_object_or_None, error_string_or_None).
    """
    with open(path, encoding="utf-8") as f:
        text = f.read()
    out_lines = []
    for line in text.splitlines():
        stripped = []
        in_str = False
        escape_next = False
        i = 0
        while i < len(line):
            c = line[i]
            if escape_next:
                stripped.append(c)
                escape_next = False
                i += 1
                continue
            if c == "\\" and in_str:
                stripped.append(c)
                escape_next = True
                i += 1
                continue
            if c == '"':
                in_str = not in_str
                stripped.append(c)
                i += 1
                continue
            if not in_str and c == "/" and i + 1 < len(line) \
                    and line[i + 1] == "/":
                break
            stripped.append(c)
            i += 1
        out_lines.append("".join(stripped))
    try:
        return json.loads("\n".join(out_lines)), None
    except Exception as exc:  # json.JSONDecodeError + parse surprises
        return None, "%s: %s" % (type(exc).__name__, exc)


def _parse_lock_dict(text):
    """key=value lines → dict (bundle.lock shape)."""
    parsed = {}
    for line in text.splitlines():
        line = line.strip()
        if line and "=" in line:
            k, v = line.split("=", 1)
            parsed[k] = v
    return parsed


def _read_lock_file(path):
    with open(path, encoding="utf-8") as f:
        return _parse_lock_dict(f.read())


def _find_config(target):
    """Locate the host opencode config the way the sections do:
    opencode.jsonc else opencode.json else None."""
    for name in ("opencode.jsonc", "opencode.json"):
        p = os.path.join(target, name)
        if os.path.isfile(p):
            return p
    return None


def _venv_python(target):
    """Path to the .council/venv interpreter for this platform layout.

    POSIX venv puts it at bin/python; Windows venv at Scripts/python.exe.
    Returns the first existing candidate (falls back to the POSIX path).
    """
    venv = os.path.join(target, ".council", "venv")
    for rel in (("Scripts", "python.exe"), ("bin", "python")):
        candidate = os.path.join(venv, *rel)
        if os.path.exists(candidate):
            return candidate
    return os.path.join(venv, "bin", "python")


def _listdir_names(path):
    try:
        return set(os.listdir(path))
    except OSError:
        return set()


class UninstallSectionsMixin(unittest.TestCase):
    """Harness copied from tests/test_dist_sections.py SectionInstallMixin
    (per-test bundle via --relock + build, extract, make_target, run_install)
    plus the uninstall-era helpers: seeded host configs, full installs,
    config parsing, backup/uninstall discovery, honest second builds.
    """

    @classmethod
    def setUpClass(cls):
        cls._fx_tmp = tempfile.mkdtemp(prefix="us-fixtures.")
        cls.docassist_repo, _, _ = _build_docassist_fixture(cls._fx_tmp)
        cls.council_docs_repo = _build_council_docs_fixture(cls._fx_tmp)
        cls.council_impl_repo = _build_council_impl_fixture(cls._fx_tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, "_fx_tmp", ""), ignore_errors=True)

    # -- bundle construction ---------------------------------------------------

    def _build_bundle(self, version):
        """Scratch council repo (fixture dist/ content) → --relock → commit →
        build <version>.  Returns the built archive path."""
        ws = tempfile.mkdtemp(prefix="us-ws.")
        self.addCleanup(shutil.rmtree, ws, ignore_errors=True)
        repo = _build_scratch_council_repo(ws)
        env = os.environ.copy()
        env.pop("COUNCIL_ALLOW_DIRTY", None)
        env["COUNCIL_DOCASSIST_REPO"] = self.docassist_repo
        env["COUNCIL_DOCS_REPO"] = self.council_docs_repo
        env["COUNCIL_IMPL_REPO"] = self.council_impl_repo

        r = _run([BASH, "dist/build.sh", "--relock"], cwd=repo, env=env)
        self.assertEqual(r.returncode, 0,
                         "--relock failed:\n%s\n%s" % (r.stdout[-3000:],
                                                       r.stderr[-1000:]))
        _commit_all(repo, "relock lock")

        r = _run([BASH, "dist/build.sh", version], cwd=repo, env=env)
        self.assertEqual(r.returncode, 0,
                         "build %s failed:\n%s\n%s" % (version,
                                                       r.stdout[-3000:],
                                                       r.stderr[-1000:]))
        archive = os.path.join(repo, "dist", "out",
                               "%s-%s.tar.gz" % (DIST_NAME, version))
        self.assertTrue(os.path.isfile(archive),
                        "archive not produced: %s" % archive)
        self._last_build_repo = repo
        self._last_build_env = env
        return archive

    def setUp(self):
        # Default single archive (built per test — same pattern as
        # test_dist_sections.SectionInstallMixin.setUp).  Update tests
        # call _build_bundle again for their second version.
        self.archive = self._build_bundle("sectest")

    # -- extraction + install helpers ------------------------------------------

    def extract_archive(self):
        """Extract the archive into a fresh temp dir; remember paths."""
        self.extract_root = tempfile.mkdtemp(prefix="us-extract.")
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
        target = tempfile.mkdtemp(prefix="us-target.")
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        return target

    def run_install(self, dist_dir=None, target=None, extra_args=None,
                    mode="init"):
        """Run install.sh against <target>; returns CompletedProcess.

        Default flags: init mode, --project-name sectest, --skip-deps-check.
        Pass extra_args to override the flag set (e.g. --components=...).
        """
        dist_dir = dist_dir or getattr(self, "dist_dir", None)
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

    # -- uninstall invocation (§D flag set) -------------------------------------

    def run_uninstall(self, dist_dir=None, target=None):
        """Run install.sh in --uninstall mode.

        Flag set per spec §D: --uninstall + --target only (--mode/--project-
        name are irrelevant to uninstall and must NOT be required; do not
        pass them so CODE is free to reject --mode combos).
        """
        dist_dir = dist_dir or getattr(self, "dist_dir", None)
        if target is None:
            target = self.make_target()
        return _run([BASH, os.path.join(dist_dir, "install.sh"),
                     "--uninstall", "--target", target], cwd=dist_dir)

    def _full_install(self, seed_config=False):
        """Bundle → extract → default-flag install into a fresh host.

        seed_config=True writes a foreign opencode.jsonc BEFORE install so
        the merge/warn-not-overwrite path is exercised.
        Returns (dist_dir, target).
        """
        dist_dir = self.extract_archive()
        target = self.make_target()
        if seed_config:
            # Foreign host plugin entries must actually exist for the
            # warn-not-overwrite assertions (orchestrator repro 2026-12-21).
            self.seed_foreign_config(target, plugins_entries=[FOREIGN_ENTRY])
        result = self.run_install(dist_dir=dist_dir, target=target)
        self.assertEqual(result.returncode, 0,
                         "full install failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        return dist_dir, target

    def _council_only_install(self, seed_config=False):
        """Bundle → extract → --components=council install into a fresh host
        (no docassist venv dependence — runs on every platform)."""
        dist_dir = self.extract_archive()
        target = self.make_target()
        if seed_config:
            self.seed_foreign_config(target, plugins_entries=[FOREIGN_ENTRY])
        result = self.run_install(
            dist_dir=dist_dir, target=target,
            extra_args=["--mode", "init", "--project-name", "sectest",
                        "--skip-deps-check", "--components=council"])
        self.assertEqual(result.returncode, 0,
                         "council-only install failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        return dist_dir, target

    # -- host config seeding / inspection ----------------------------------------

    def seed_foreign_config(self, target, plugins_entries=None):
        """Write an opencode.jsonc with host-owned entries BEFORE install.

        plugins_entries: list of raw plugin entries (strings/objects) placed
        in data["plugins"].  Returns the config path.
        """
        cfg = {"$schema": "https://opencode.ai/schema.json",
               "skills": ["./host/skill"]}
        if plugins_entries:
            cfg["plugins"] = list(plugins_entries)
        path = os.path.join(target, "opencode.jsonc")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
        return path

    def add_legacy_aside_entry(self, target):
        """Inject the retired managed aside plugin entry into a host config
        (simulates a pre-0′ host) and return the config path."""
        cfg_path, data, err = self.read_config(target)
        self.assertIsNone(err, "host config must parse: %s" % err)
        data.setdefault("plugins", []).append(
            {"package": ASIDE_PLUGIN_PATH,
             "options": {"keybind": "ctrl+alt+s",
                         "aside": {"language": "ru"}}})
        with open(cfg_path, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return cfg_path

    def read_config(self, target):
        """Return (path, parsed-or-None, error-or-None) for host config."""
        cfg_path = _find_config(target)
        if cfg_path is None:
            return None, None, "no opencode config found in %s" % target
        data, err = _load_jsonc(cfg_path)
        return cfg_path, data, err

    def assert_no_absolute_home(self, target):
        """A2′/A8: no '/home/' substring ever written into the host config."""
        cfg_path = _find_config(target)
        self.assertIsNotNone(cfg_path, "expected host config to exist")
        with open(cfg_path, encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("/home/", text,
                         "host config carries an absolute path:\n%s" % text)

    # -- filesystem probes ---------------------------------------------------------

    def find_backup_dirs(self, target):
        """Entries matching '.council.uninstalled-<digits>' under target."""
        return [p for p in os.listdir(target)
                if p.startswith(".council.uninstalled-")]

    def find_rollback_leftovers(self, target):
        """Leftover per-section stash dirs (.council-rollback*)."""
        return [p for p in os.listdir(target) if p.startswith(".council-rollback")]

    def walk_has_venv_python(self, root):
        """True iff any .council/venv interpreter exists below root
        (POSIX bin/python or Windows Scripts/python.exe)."""
        for dirpath, dirnames, _filenames in os.walk(root):
            base = os.path.basename(dirpath)
            parent = os.path.basename(os.path.dirname(dirpath))
            if base == "venv" and parent == ".council":
                for rel in (("bin", "python"), ("Scripts", "python.exe")):
                    if os.path.exists(os.path.join(dirpath, *rel)):
                        return True
        return False

    # -- update-invocation helpers (T8/T9) ---------------------------------------

    def build_version(self, version):
        """Honest second build via build.sh <version> (same repo + lock)."""
        return self._build_bundle(version)

    def update_archive_sha256(self, archive):
        h = hashlib.sha256()
        with open(archive, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def regen_checksums_dir(self, directory):
        """Rebuild dist/out/SHA256SUMS covering EVERY *.tar.gz in directory.

        build.sh emits one line per its own archive only; multi-archive
        scenarios need the sidecar to cover all of them or unrelated
        leftovers trip update.sh's dirname-based checksum check.
        """
        lines = []
        for ar in sorted(glob.glob(os.path.join(directory, "*.tar.gz"))):
            lines.append("%s  %s\n" % (self.update_archive_sha256(ar),
                                       os.path.basename(ar)))
        with open(os.path.join(directory, "SHA256SUMS"), "w") as f:
            f.writelines(lines)

    def repack_corrupt_update(self, src_archive, dst_archive):
        """Unpack <src_archive>, flip ONE byte of the vendored wheel, re-pack
        with the same top-level layout, regenerate the sibling SHA256SUMS so
        the ARCHIVE-level check passes while the vendor↔lock check must fail.

        Returns (dst_archive, corrupt_member_relpath).
        """
        work = tempfile.mkdtemp(prefix="us-corrupt.")
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        with tarfile.open(src_archive, "r:gz") as tf:
            tf.extractall(work)
        wheels_dir = os.path.join(work, DIST_NAME, "vendor", "wheels")
        self.assertTrue(os.path.isdir(wheels_dir),
                        "expected vendored wheels dir: %s" % wheels_dir)
        whl_names = [n for n in os.listdir(wheels_dir) if n.endswith(".whl")]
        self.assertEqual(len(whl_names), 1,
                         "expected exactly one wheel, got %r" % whl_names)
        rel = "%s/vendor/wheels/%s" % (DIST_NAME, whl_names[0])
        whl_path = os.path.join(work, DIST_NAME, "vendor", "wheels",
                                whl_names[0])
        with open(whl_path, "r+b") as f:
            f.seek(0)
            b = f.read(1)
            self.assertTrue(b, "wheel is empty?")
            f.seek(0)
            f.write(bytes([(b[0] ^ 0xFF)]))
        with tarfile.open(dst_archive, "w:gz") as tf:
            tf.add(os.path.join(work, DIST_NAME), DIST_NAME)
        self.regen_checksums_dir(os.path.dirname(dst_archive))
        return dst_archive, rel

    # ---------------------------------------------------------------------------
    # T8 scaffolding
    # ---------------------------------------------------------------------------

    def _build_sectest2(self):
        """Second honest build from the SAME lock/repo → sectest2 archive."""
        repo = getattr(self, "_last_build_repo", None)
        self.assertTrue(repo, "no prior build recorded — cannot rebuild")
        env = getattr(self, "_last_build_env", None) or os.environ.copy()
        r = _run([BASH, "dist/build.sh", "sectest2"], cwd=repo, env=env)
        self.assertEqual(r.returncode, 0,
                         "second build failed:\n%s\n%s"
                         % (r.stdout[-3000:], r.stderr[-1000:]))
        archive2 = os.path.join(repo, "dist", "out",
                                "%s-sectest2.tar.gz" % DIST_NAME)
        self.assertTrue(os.path.isfile(archive2),
                        "second archive not produced: %s" % archive2)
        return archive2

    def _host_update(self, target, archive):
        """Run the HOST copy of update.sh (installed .council/update.sh)
        against <archive> from cwd=<target>.  The host script was shipped by
        the vA install — it exercises the installed updater, not dist/."""
        host_script = os.path.join(target, ".council", "update.sh")
        self.assertTrue(os.path.isfile(host_script),
                        "host updater missing: %s" % host_script)
        return _run([BASH, ".council/update.sh",
                     bash_path(os.path.abspath(archive))], cwd=target)


# ---------------------------------------------------------------------------
# T1 — docassist section green path
# ---------------------------------------------------------------------------
class TestDocassistGreenPath(UninstallSectionsMixin):
    """Full-bundle install lands a dedicated .council/venv whose python
    imports docassist; orchestrator marker + section version file carry the
    tag pinned in bundle.lock."""

    def test_docassist_green_path(self):
        self.extract_archive()
        target = self.make_target()
        result = self.run_install(target=target)
        self.assertEqual(result.returncode, 0,
                         "install failed:\n%s\n%s" % (result.stdout[-3000:],
                                                      result.stderr[-1000:]))

        lock = _read_lock_file(os.path.join(self.dist_dir, "bundle.lock"))
        tag = lock.get("docassist_tag")
        self.assertTrue(tag, "bundle.lock must pin docassist_tag")

        venv_py = _venv_python(target)
        self.assertTrue(os.path.exists(venv_py),
                        "venv python missing: %s" % venv_py)
        imp = _run([venv_py, "-c", "import docassist"])
        self.assertEqual(imp.returncode, 0,
                         "docassist must import from .council/venv:\n%s\n%s"
                         % (imp.stdout[-1500:], imp.stderr[-1500:]))

        marker = os.path.join(target, ".council", ".install",
                              "docassist.complete")
        self.assertTrue(os.path.isfile(marker),
                        "docassist section marker missing: %s" % marker)
        ver_file = os.path.join(target, ".council", ".install",
                                "docassist.version")
        self.assertTrue(os.path.isfile(ver_file),
                        "docassist version file missing: %s" % ver_file)
        with open(ver_file, encoding="utf-8") as f:
            content = f.read().strip()
        self.assertIn(tag, content,
                      "version file must record the locked tag %r, got %r"
                      % (tag, content))


# ---------------------------------------------------------------------------
# T2 — framework-only distribution: both component sections skip gracefully
# ---------------------------------------------------------------------------
class TestFrameworkOnlySkip(UninstallSectionsMixin):
    """vendor/ + bundle.lock deleted from the extracted tree: council-only
    install stays green, BOTH component sections report
    'SKIPPED — no bundle.lock', nothing vendored lands on the host."""

    def test_framework_only_skip(self):
        dist_dir = self.extract_archive()
        vendor = os.path.join(dist_dir, "vendor")
        if os.path.isdir(vendor):
            shutil.rmtree(vendor)
        lock = os.path.join(dist_dir, "bundle.lock")
        if os.path.isfile(lock):
            os.remove(lock)

        target = self.make_target()
        result = self.run_install(dist_dir=dist_dir, target=target)
        self.assertEqual(result.returncode, 0,
                         "framework-only install must stay green:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))

        out = result.stdout + result.stderr
        for section in ("docassist",):
            line = _first_line_containing(out, "[section %s]" % section)
            self.assertIsNotNone(
                line,
                "missing '[section %s]' line:\n%s" % (section, out[-3000:]))
            self.assertIn("SKIPPED — no bundle.lock", line,
                          "[section %s] must report the no-lock skip, got: %s"
                          % (section, line))
        self.assertNotIn("[section aside]", out,
                         "the retired aside section must not exist any more")

        self.assertFalse(os.path.exists(
            os.path.join(target, ".council", "venv")),
            "no venv may appear in a framework-only install")
        self.assertFalse(
            os.path.exists(os.path.join(
                target, ".council", "vendor", "opencode-aside")),
            "no vendored aside tree may appear in a framework-only install")
        cfg_path, data, err = self.read_config(target)
        self.assertIsNone(err, "host config must parse: %s" % err)
        plugins = (data or {}).get("plugins") or []
        packages = [e.get("package") if isinstance(e, dict) else e
                    for e in plugins]
        self.assertNotIn(ASIDE_PLUGIN_PATH, packages,
                         "framework-only install must register NO aside "
                         "plugin, got %r" % plugins)


# ---------------------------------------------------------------------------
# T3 — retired aside removal on update (track 0′; pattern TRANSLATOR_REMOVED)
# ---------------------------------------------------------------------------
class TestRetiredAsideRemovalOnUpdate(UninstallSectionsMixin):
    """A legacy host that still carries the retired opencode-aside section
    (marker + vendored tree + managed plugin registration) is migrated in
    place by update.sh: notice + managed cleanup, foreign config preserved,
    exit 0 (never fail-stop)."""

    def test_retired_aside_removed_on_update(self):
        _dist_dir, target = self._council_only_install(seed_config=True)
        # Simulate the pre-0′ legacy aside state on the installed host.
        legacy_plugin_dir = os.path.join(
            target, ".council", "vendor", "opencode-aside", "plugin", "aside")
        os.makedirs(legacy_plugin_dir)
        with open(os.path.join(legacy_plugin_dir, "index.ts"), "w") as f:
            f.write("// legacy aside plugin\n")
        marker = os.path.join(target, ".council", ".install",
                              "aside.complete")
        with open(marker, "w") as f:
            f.write("aside=sectest\n")
        self.add_legacy_aside_entry(target)

        archive2 = self._build_sectest2()
        upd = self._host_update(target, archive2)
        self.assertEqual(upd.returncode, 0,
                         "update with legacy aside state failed:\n%s\n%s"
                         % (upd.stdout[-3000:], upd.stderr[-1000:]))
        out = upd.stdout + upd.stderr
        self.assertIn("retired opencode-aside", out,
                      "update must print the retired-aside notice:\n%s"
                      % out[-3000:])

        cfg_path, data, err = self.read_config(target)
        self.assertIsNone(err, "host config must parse after update: %s" % err)
        plugins = data.get("plugins") or []
        packages = [e.get("package") if isinstance(e, dict) else e
                    for e in plugins]
        self.assertNotIn(ASIDE_PLUGIN_PATH, packages,
                         "legacy managed aside entry must be removed, got %r"
                         % plugins)
        self.assertIn(FOREIGN_ENTRY, plugins,
                      "foreign plugin entry must survive aside removal, "
                      "got %r" % plugins)
        self.assertFalse(
            os.path.exists(os.path.join(target, ".council", "vendor",
                                        "opencode-aside")),
            "legacy .council/vendor/opencode-aside must be removed")
        self.assertFalse(os.path.exists(marker),
                         "legacy aside.complete marker must be removed")

    def test_removal_is_notice_only_on_corrupt_config(self):
        _dist_dir, target = self._council_only_install()
        marker = os.path.join(target, ".council", ".install",
                              "aside.complete")
        with open(marker, "w") as f:
            f.write("aside=sectest\n")
        cfg_path = os.path.join(target, "opencode.jsonc")
        with open(cfg_path, "w", encoding="utf-8") as f:
            f.write("{ not valid jsonc")
        archive2 = self._build_sectest2()
        upd = self._host_update(target, archive2)
        self.assertEqual(upd.returncode, 0,
                         "corrupt host config must not fail the update:\n%s\n%s"
                         % (upd.stdout[-3000:], upd.stderr[-1000:]))
        out = upd.stdout + upd.stderr
        self.assertIn("retired opencode-aside", out,
                      "notice must still print:\n%s" % out[-3000:])
        self.assertFalse(os.path.exists(marker),
                         "legacy aside.complete marker must be removed")
        with open(cfg_path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "{ not valid jsonc",
                             "corrupt config must be left untouched")


# ---------------------------------------------------------------------------
# T4 — fresh full install carries no retired aside state
# ---------------------------------------------------------------------------
class TestFreshInstallNoAsideState(UninstallSectionsMixin):
    """A fresh full install never creates aside artifacts: no marker, no
    vendor tree, no managed plugin registration; the managed skills entry is
    present and a foreign plugin entry survives untouched."""

    def test_fresh_install_has_no_aside_state(self):
        dist_dir, target = self._council_only_install(seed_config=True)
        cfg_path, data, err = self.read_config(target)
        self.assertIsNone(err, "host config must parse: %s" % err)
        plugins = data.get("plugins") or []
        packages = [e.get("package") if isinstance(e, dict) else e
                    for e in plugins]
        self.assertNotIn(ASIDE_PLUGIN_PATH, packages,
                         "fresh install must not register the retired aside "
                         "plugin, got %r" % plugins)
        self.assertIn(FOREIGN_ENTRY, plugins,
                      "foreign plugin entry must survive the merge, got %r"
                      % plugins)
        self.assertIn(SKILLS_ENTRY, data.get("skills") or [],
                      "managed skills entry must be registered")
        self.assertFalse(
            os.path.exists(os.path.join(target, ".council", "vendor",
                                        "opencode-aside")),
            "fresh install must not vendor the retired aside tree")
        self.assertFalse(
            os.path.exists(os.path.join(target, ".council", ".install",
                                        "aside.complete")),
            "fresh install must not write an aside completion marker")
        self.assert_no_absolute_home(target)


# ---------------------------------------------------------------------------
# T5 — uninstall: three worlds
# ---------------------------------------------------------------------------
class TestUninstallThreeWorlds(UninstallSectionsMixin):
    """install.sh --uninstall removes the config registrations (world 1),
    the dedicated venv (world 2) and moves .council/ to a timestamped
    backup (world 3) — host foreign config survives, no stash leftovers."""

    def test_uninstall_three_worlds(self):
        dist_dir, target = self._full_install(seed_config=True)
        self.add_legacy_aside_entry(target)  # legacy pre-0′ config cleanup

        # Sanity before uninstall: everything the contract removes exists.
        self.assertTrue(os.path.isdir(os.path.join(target, ".council")))
        self.assertTrue(os.path.exists(_venv_python(target)))

        result = self.run_uninstall(dist_dir=dist_dir, target=target)
        self.assertEqual(result.returncode, 0,
                         "uninstall failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        out = result.stdout + result.stderr
        self.assertIn("[uninstall]", out,
                      "uninstall must echo its [uninstall] summary:\n%s"
                      % out[-3000:])

        # World 3: .council GONE; timestamped backup holds the old core.
        self.assertFalse(os.path.exists(os.path.join(target, ".council")),
                         ".council must be gone after uninstall")
        backups = self.find_backup_dirs(target)
        self.assertEqual(len(backups), 1,
                         "exactly one .council.uninstalled-* backup expected, "
                         "got %r" % backups)
        backup_name = backups[0]
        suffix = backup_name[len(".council.uninstalled-"):]
        self.assertTrue(suffix.isdigit(),
                        "backup suffix must be epoch digits, got %r" % suffix)
        self.assertTrue(
            os.path.isfile(os.path.join(target, backup_name, "core-manifest.txt"))
            or os.path.isdir(os.path.join(target, backup_name, "docs")),
            "backup dir must contain the old framework: %r"
            % os.listdir(os.path.join(target, backup_name)))

        # World 1: config registrations removed, FOREIGN entry survives.
        cfg_path, data, err = self.read_config(target)
        self.assertIsNotNone(cfg_path, "host config file must remain")
        self.assertIsNone(err, "host config must still parse: %s" % err)
        plugins = data.get("plugins") or []
        packages = [e.get("package") if isinstance(e, dict) else e
                    for e in plugins]
        self.assertNotIn(ASIDE_PLUGIN_PATH, packages,
                         "managed aside entry must be removed, got %r" % plugins)
        self.assertIn(FOREIGN_ENTRY, plugins,
                      "foreign entry must survive uninstall, got %r" % plugins)
        skills = data.get("skills") or []
        self.assertNotIn(SKILLS_ENTRY, skills,
                         "'./.council/skills' must be stripped from skills, "
                         "got %r" % skills)

        # World 2: no LIVE venv anywhere on the host (the spec carve-out:
        # only inside the backup could one remain — never assert on the
        # backup's inner content beyond holding the old framework above).
        backup_abs = os.path.abspath(os.path.join(target, backup_name))
        for dirpath, dirnames, _filenames in os.walk(target):
            if os.path.abspath(dirpath) == backup_abs:
                dirnames[:] = []  # do not descend into the backup itself
            base = os.path.basename(dirpath)
            parent = os.path.basename(os.path.dirname(dirpath))
            if (base == "venv" and parent == ".council"
                    and os.path.exists(os.path.join(dirpath, "bin", "python"))):
                self.fail("live .council/venv found under %s" % dirpath)
        # Stash hygiene
        self.assertEqual(self.find_rollback_leftovers(target), [],
                         "no .council-rollback* dir may be left behind")
        # Echoed restore path points at the actual backup location.
        self.assertIn(backup_name, out,
                      "uninstall must echo the backup restore path:\n%s"
                      % out[-3000:])


# ---------------------------------------------------------------------------
# T6 — uninstall without .council ⇒ fatal
# ---------------------------------------------------------------------------
class TestUninstallWithoutCouncilFatal(UninstallSectionsMixin):
    """--uninstall on a host with no .council exits 1 with a FATAL-ish
    message naming the situation."""

    def test_uninstall_without_council_fatal(self):
        dist_dir = self.extract_archive()
        target = self.make_target()  # bare host, never installed
        result = self.run_uninstall(dist_dir=dist_dir, target=target)
        self.assertEqual(result.returncode, 1,
                         "uninstall without .council must exit 1 (got %d):\n"
                         "%s\n%s" % (result.returncode,
                                     result.stdout[-3000:],
                                     result.stderr[-1000:]))
        out = result.stdout + result.stderr
        low = out.lower()
        self.assertTrue("fatal" in low or "error" in low,
                        "message must be FATAL-ish:\n%s" % out[-2000:])
        self.assertIn(".council", out,
                      "message must name .council:\n%s" % out[-2000:])


# ---------------------------------------------------------------------------
# T7 — --components=council: others skipped entirely; uninstall tolerant
# ---------------------------------------------------------------------------
class TestComponentsCouncilOnlyThenUninstall(UninstallSectionsMixin):
    """Selecting only the council section leaves NO docassist/aside markers
    (sections never ran); the later --uninstall still exits 0 because every
    world tolerates absent pieces."""

    def test_components_council_only_then_uninstall(self):
        dist_dir = self.extract_archive()
        target = self.make_target()
        result = self.run_install(
            dist_dir=dist_dir, target=target,
            extra_args=["--mode", "init", "--project-name", "sectest",
                        "--skip-deps-check", "--components=council"])
        self.assertEqual(result.returncode, 0,
                         "council-only install failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))

        marker_dir = os.path.join(target, ".council", ".install")
        names = _listdir_names(marker_dir)
        self.assertIn("council.complete", names,
                      "council marker must be present, got %r" % names)
        for forbidden in ("docassist.complete", "aside.complete"):
            self.assertNotIn(forbidden, names,
                             "%s must NOT appear — section never ran (%r)"
                             % (forbidden, names))
        self.assertFalse(os.path.exists(os.path.join(
            target, ".council", "venv")),
            "docassist section must not have created a venv")
        self.assertFalse(os.path.exists(os.path.join(
            target, ".council", "vendor", "opencode-aside")),
            "aside section must not have vendored anything")

        un = self.run_uninstall(dist_dir=dist_dir, target=target)
        self.assertEqual(un.returncode, 0,
                         "uninstall after council-only install must exit 0:\n"
                         "%s\n%s" % (un.stdout[-3000:], un.stderr[-1000:]))
        self.assertFalse(os.path.exists(os.path.join(target, ".council")),
                         ".council must be gone after uninstall")
        self.assertEqual(self.find_rollback_leftovers(target), [],
                         "no .council-rollback* leftovers tolerated")


# ---------------------------------------------------------------------------
# T8 — update.sh section path
# ---------------------------------------------------------------------------
class TestUpdateSectionPath(UninstallSectionsMixin):
    """update.sh grows a SECTIONS block: bundle.lock re-verified fail-closed
    against the NEW archive, then host-marker sections re-installed (venv
    still imports docassist afterwards); lock provenance lands on the host;
    an immediate --force re-run with the SAME archive stays green."""

    def test_update_section_path(self):
        # vA install (sectest) into a host.
        _dist_dir, target = self._full_install()
        host_lock = os.path.join(target, ".council", "bundle.lock")
        self.assertTrue(os.path.isfile(host_lock),
                        "full install must land .council/bundle.lock")

        # Honest second build: same lock/fixtures, version sectest2.
        archive2 = self._build_sectest2()

        upd = self._host_update(target, archive2)
        self.assertEqual(upd.returncode, 0,
                         "update failed:\n%s\n%s" % (upd.stdout[-3000:],
                                                     upd.stderr[-1000:]))
        out = upd.stdout + upd.stderr
        self.assertIn("re-install", out.lower(),
                      "update must mention re-installing sections:\n%s"
                      % out[-3000:])

        # Lock provenance: host lock now EQUALS the archive's lock.
        self.assertTrue(os.path.isfile(host_lock),
                        "host .council/bundle.lock must exist post-update")
        new_lock_text = open(host_lock, encoding="utf-8").read()
        archive_lock = os.path.join(self._last_build_repo, "dist",
                                    "bundle.lock")
        with open(archive_lock, encoding="utf-8") as f:
            expected_lock = f.read()
        self.assertEqual(new_lock_text, expected_lock,
                         "host bundle.lock must equal the archive lock")

        # Sections actually re-ran: docassist still imports.
        imp = _run([_venv_python(target),
                    "-c", "import docassist"])
        self.assertEqual(imp.returncode, 0,
                         "docassist must import after update:\n%s\n%s"
                         % (imp.stdout[-1500:], imp.stderr[-1500:]))

        # Idempotent second pass: SAME archive + --force stays green.
        upd2 = _run([BASH, ".council/update.sh",
                     bash_path(os.path.abspath(archive2)), "--force"], cwd=target)
        self.assertEqual(upd2.returncode, 0,
                         "forced re-update must stay green:\n%s\n%s"
                         % (upd2.stdout[-3000:], upd2.stderr[-1000:]))
        imp2 = _run([_venv_python(target),
                     "-c", "import docassist"])
        self.assertEqual(imp2.returncode, 0,
                         "docassist must import after forced re-update:\n"
                         "%s\n%s" % (imp2.stdout[-1500:], imp2.stderr[-1500:]))


# ---------------------------------------------------------------------------
# T9 — update fail-closed on corrupted vendor payload
# ---------------------------------------------------------------------------
class TestUpdateFailClosedVendor(UninstallSectionsMixin):
    """Corrupting the vendored wheel AFTER the archive-sidecar sums are
    fixed makes the bundle re-verify FATAL: host lock stays at the OLD
    value and the venv is untouched."""

    def test_update_fail_closed_vendor(self):
        dist_dir, target = self._full_install()
        host_lock = os.path.join(target, ".council", "bundle.lock")
        self.assertTrue(os.path.isfile(host_lock),
                        "full install must land .council/bundle.lock")
        old_lock_text = open(host_lock, encoding="utf-8").read()
        old_lock = _parse_lock_dict(old_lock_text)

        # Build the update archive, then corrupt its vendored wheel and
        # regenerate the sibling SHA256SUMS (archive check PASSES on purpose).
        archive2 = self._build_sectest2()
        corrupt_dir = tempfile.mkdtemp(prefix="us-t9-out.")
        self.addCleanup(shutil.rmtree, corrupt_dir, ignore_errors=True)
        corrupt_archive = os.path.join(corrupt_dir,
                                       "%s-sectest2.tar.gz" % DIST_NAME)
        _corrupt, relmember = self.repack_corrupt_update(archive2,
                                                         corrupt_archive)

        upd = self._host_update(target, corrupt_archive)
        self.assertEqual(upd.returncode, 1,
                         "corrupted vendor wheel must abort the update:\n"
                         "%s\n%s" % (upd.stdout[-3000:],
                                     upd.stderr[-1000:]))
        out = upd.stdout + upd.stderr
        low = out.lower()
        self.assertTrue("mismatch" in low or "checksum" in low or "sha256" in low,
                        "failure must name the digest mismatch:\n%s"
                        % out[-3000:])
        self.assertIn(relmember.split("/")[-1], out,
                      "failure must name the offending wheel")

        # Host untouched: old lock intact, venv still functional.
        new_lock_text = open(host_lock, encoding="utf-8").read()
        self.assertEqual(new_lock_text, old_lock_text,
                         "host .council/bundle.lock must stay UNCHANGED on a "
                         "failed update")
        imp = _run([_venv_python(target),
                    "-c", "import docassist"])
        self.assertEqual(imp.returncode, 0,
                         "venv must survive a refused update:\n%s\n%s"
                         % (imp.stdout[-1500:], imp.stderr[-1500:]))
        # Sanity: the corruption really changed the wheel vs the lock pin.
        self.assertTrue(old_lock.get("docassist_wheel_sha256"),
                        "lock must pin docassist_wheel_sha256")


# ---------------------------------------------------------------------------
# T10 — shared bundle_verify helper (grep-level regression guard)
# ---------------------------------------------------------------------------
class TestBundleVerifyShared(UninstallSectionsMixin):
    """dist/components/lib/bundle_verify.sh exists and BOTH install.sh and
    update.sh source/reference it — ONE implementation of the fail-closed
    vendor verification (consensus D3.1/D5 'shared helper')."""

    def test_bundle_verify_shared(self):
        lib = os.path.join(self.extract_archive(), "components", "lib",
                           "bundle_verify.sh")
        self.assertTrue(os.path.isfile(lib),
                        "shared helper missing from archive: %s" % lib)
        for script in ("install.sh", "update.sh"):
            path = os.path.join(self.dist_dir, script)
            self.assertTrue(os.path.isfile(path), "%s missing" % script)
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            self.assertIn("bundle_verify.sh", text,
                          "%s must source/reference bundle_verify.sh "
                          "(single implementation)" % script)


if __name__ == "__main__":
    unittest.main()