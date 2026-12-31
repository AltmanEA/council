#!/usr/bin/env python3
"""test_dist_impl_home.py — VB implementation-home pin: update migration.

Covers:
- update.sh VB migration: a host installed before the 16-implhome section
  existed receives the section on update (old core paths removed through the
  manifest union, implementation + decomposition skills re-delivered from the
  pin).

Hermetic: scratch council repo + synthetic component repos (tests.test_dist_vendor_lock).
"""
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys
sys.path.insert(0, REPO)

from tests.test_dist_vendor_lock import (  # noqa: E402
    _run, _commit_all, _build_scratch_council_repo,
    _build_docassist_fixture, _build_council_docs_fixture,
    _build_council_impl_fixture,
)
from tests.support import BASH, require_bash, bash_path  # noqa: E402


def setUpModule():
    require_bash()


class TestUpdateImplHomeMigration(unittest.TestCase):
    """update.sh installs the 16-implhome section once for a pre-VB host."""

    @classmethod
    def setUpClass(cls):
        cls._fx = tempfile.mkdtemp(prefix="im-fx.")
        cls.da_repo, _, _ = _build_docassist_fixture(cls._fx)
        cls.cd_repo = _build_council_docs_fixture(cls._fx, real_writers=True)
        cls.ci_repo = _build_council_impl_fixture(cls._fx)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, "_fx", ""), ignore_errors=True)

    def _build_archive(self, version="vb-migration"):
        ws = tempfile.mkdtemp(prefix="im-ws.")
        self.addCleanup(shutil.rmtree, ws, ignore_errors=True)
        repo = _build_scratch_council_repo(ws)
        env = os.environ.copy()
        env.pop("COUNCIL_ALLOW_DIRTY", None)
        env["COUNCIL_DOCASSIST_REPO"] = self.da_repo
        env["COUNCIL_DOCS_REPO"] = self.cd_repo
        env["COUNCIL_IMPL_REPO"] = self.ci_repo
        r = _run([BASH, "dist/build.sh", "--relock"], cwd=repo, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _commit_all(repo, "relock")
        r = _run([BASH, "dist/build.sh", version], cwd=repo, env=env)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-1000:])
        archive = os.path.join(repo, "dist", "out",
                               "council-dist-%s.tar.gz" % version)
        self.assertTrue(os.path.isfile(archive))
        return archive

    def test_update_migrates_pre_vb_host(self):
        archive = self._build_archive()
        extract = tempfile.mkdtemp(prefix="im-extract.")
        self.addCleanup(shutil.rmtree, extract, ignore_errors=True)
        with tarfile.open(archive, "r:gz") as tf:
            tf.extractall(extract)
        dist_dir = os.path.join(extract, "council-dist")
        host = tempfile.mkdtemp(prefix="im-host.")
        self.addCleanup(shutil.rmtree, host, ignore_errors=True)
        r = _run([BASH, "install.sh", "--target", host, "--mode", "init",
                  "--project-name", "imhost", "--skip-deps-check"],
                 cwd=dist_dir)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-1000:])

        # Simulate the pre-VB host state: no implhome marker; the skills live
        # in the old core .agents/skills tree listed in the old core manifest;
        # one delivered skill dir is missing so the migration's reinstall is
        # observable.
        os.remove(os.path.join(host, ".council", ".install",
                               "implhome.complete"))
        shutil.rmtree(os.path.join(host, ".council", "skills",
                                   "decomposition"))
        old_skill = os.path.join(host, ".council", ".agents", "skills",
                                 "implementation", "SKILL.md")
        os.makedirs(os.path.dirname(old_skill), exist_ok=True)
        with open(old_skill, "w", encoding="utf-8") as f:
            f.write("# legacy core-shipped skill\n")
        manifest = os.path.join(host, ".council", "core-manifest.txt")
        with open(manifest, "a", encoding="utf-8", newline="\n") as f:
            f.write(".council/.agents/skills/implementation/SKILL.md\n")

        r = _run([BASH, ".council/update.sh", bash_path(archive), "--force"],
                 cwd=host)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-1000:])
        self.assertIn("Installing section: implhome (VB migration)", r.stdout)
        # skills restored by the migration section
        self.assertTrue(os.path.isfile(
            os.path.join(host, ".council", "skills", "implementation",
                         "SKILL.md")))
        self.assertTrue(os.path.isfile(
            os.path.join(host, ".council", "skills", "decomposition",
                         "SKILL.md")))
        self.assertTrue(os.path.isfile(
            os.path.join(host, ".council", ".install", "implhome.complete")))
        # old core path removed through the manifest union
        self.assertFalse(os.path.exists(old_skill))
        self.assertIn("[removed] .council/.agents/skills/implementation/SKILL.md",
                      r.stdout)


if __name__ == "__main__":
    unittest.main()
