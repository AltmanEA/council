#!/usr/bin/env python3
"""test_dist_docs_home.py — VA1 document-home pin: remap adaptation + update migration.

Covers:
- remap_host_paths.py host adaptation of the council-docs documentation
  SKILL.md (home adaptation note stripped, home-specific AGENTS.md §2/§3 and
  "Council `...`" wording normalised to host wording);
- update.sh VA1 migration: a host installed before the 15-docshome section
  existed receives the section on update (old core paths removed through the
  manifest union, writer cluster + skill re-delivered from the pin).

Hermetic: scratch council repo + synthetic component repos (tests.test_dist_vendor_lock).
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from tests.test_dist_vendor_lock import (  # noqa: E402
    _run, _commit_all, _build_scratch_council_repo,
    _build_docassist_fixture, _build_council_docs_fixture,
    _build_council_impl_fixture,
)
from tests.support import BASH, require_bash, bash_path  # noqa: E402


def setUpModule():
    require_bash()


def _load_remap():
    path = os.path.join(REPO, "dist", "remap_host_paths.py")
    spec = importlib.util.spec_from_file_location("remap_host_paths_va1", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HOME_SKILL = """---
name: documentation
description: synthetic home skill
---

Intro referencing `docs/spec/documentation-rules/index.md` and `tools/check_all.py`.
Run: `python3 tools/check_all.py` on the proposed change.

**Home adaptation note (council-docs).** This copy lives in the document
home. Norms `docs/spec/documentation-rules/index.md` and
`docs/spec/glossary/index.md` are the home's own derivative extracts. The
Council canon remains in the Council repository, and Council-side tools
`tools/check_all.py` are not part of this home's inventory.

---

## Activation

Implementation files at repository root are excluded per `AGENTS.md` §2 (exemptions).

### Docassist write path (operator disposition (a), Council `AGENTS.md` §2)

**Doctrine canonical home.** The canonical body is Council `docs/spec/documenter-service/index.md`.

- [ ] classification is aligned with shipped `tools/` behavior and **Instant operator approval** non-gating (§Change Classification, `AGENTS.md` §3); no write without approve.

## References

- `docs/spec/documentation-rules/index.md` — normative documentation rules
- `AGENTS.md` (§2, §3) — write rule and home boundaries
- Council `fallback/index.md` — protocol
"""


class TestDocHomeSkillRemap(unittest.TestCase):
    def setUp(self):
        self.remap = _load_remap()

    def test_home_note_stripped_and_paths_remapped(self):
        out = self.remap.remap(HOME_SKILL)
        self.assertNotIn("Home adaptation note", out)
        self.assertNotIn("home's own derivative extracts", out)
        self.assertNotIn("Council `docs/spec/", out)
        self.assertIn(".council/docs/spec/documenter-service/index.md", out)
        self.assertIn(".council/docs/spec/documentation-rules/index.md", out)
        self.assertIn(".council/fallback/index.md", out)
        self.assertIn("python3 .council/tools/check_all.py --root . --core-root .council", out)

    def test_home_section_references_normalised_for_host(self):
        out = self.remap.remap(HOME_SKILL)
        self.assertNotIn("`AGENTS.md` §2 (exemptions)", out)
        self.assertIn("`AGENTS.md` §1.6 (Documentation Separation)", out)
        self.assertIn("`AGENTS.md` §1.7", out)
        self.assertNotIn("`AGENTS.md` §3", out)
        self.assertIn(
            "- `AGENTS.md` (§1.6, §1.7) — documentation/tooling separation guards",
            out)
        self.assertIn("`AGENTS.md` §2)", out)

    def test_remap_idempotent(self):
        once = self.remap.remap(HOME_SKILL)
        twice = self.remap.remap(once)
        self.assertEqual(once, twice)


class TestUpdateDocHomeMigration(unittest.TestCase):
    """update.sh installs the 15-docshome section once for a pre-VA1 host."""

    @classmethod
    def setUpClass(cls):
        cls._fx = tempfile.mkdtemp(prefix="dm-fx.")
        cls.da_repo, _, _ = _build_docassist_fixture(cls._fx)
        cls.cd_repo = _build_council_docs_fixture(cls._fx, real_writers=True)
        cls.ci_repo = _build_council_impl_fixture(cls._fx)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, "_fx", ""), ignore_errors=True)

    def _build_archive(self, version="va1-migration"):
        ws = tempfile.mkdtemp(prefix="dm-ws.")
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

    def test_update_migrates_pre_va1_host(self):
        archive = self._build_archive()
        extract = tempfile.mkdtemp(prefix="dm-extract.")
        self.addCleanup(shutil.rmtree, extract, ignore_errors=True)
        with tarfile.open(archive, "r:gz") as tf:
            tf.extractall(extract)
        dist_dir = os.path.join(extract, "council-dist")
        host = tempfile.mkdtemp(prefix="dm-host.")
        self.addCleanup(shutil.rmtree, host, ignore_errors=True)
        r = _run([BASH, "install.sh", "--target", host, "--mode", "init",
                  "--project-name", "dmhost", "--skip-deps-check"],
                 cwd=dist_dir)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-1000:])

        # Simulate the pre-VA1 host state: no docshome marker; old core paths
        # (documentation skill in .agents/skills, writer cluster listed in the
        # old core manifest) are present; one delivered writer is missing so
        # the migration's reinstall is observable.
        os.remove(os.path.join(host, ".council", ".install",
                               "docshome.complete"))
        os.remove(os.path.join(host, ".council", "tools", "docmeta.py"))
        old_skill = os.path.join(host, ".council", ".agents", "skills",
                                 "documentation", "SKILL.md")
        os.makedirs(os.path.dirname(old_skill), exist_ok=True)
        with open(old_skill, "w", encoding="utf-8") as f:
            f.write("# legacy core-shipped skill\n")
        manifest = os.path.join(host, ".council", "core-manifest.txt")
        with open(manifest, "a", encoding="utf-8", newline="\n") as f:
            f.write(".council/.agents/skills/documentation/SKILL.md\n")

        r = _run([BASH, ".council/update.sh", bash_path(archive), "--force"],
                 cwd=host)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-1000:])
        self.assertIn("Installing section: docshome (VA1 migration)", r.stdout)
        # writer restored by the migration section
        self.assertTrue(os.path.isfile(
            os.path.join(host, ".council", "tools", "docmeta.py")))
        self.assertTrue(os.path.isfile(
            os.path.join(host, ".council", "skills", "documentation",
                         "SKILL.md")))
        self.assertTrue(os.path.isfile(
            os.path.join(host, ".council", ".install", "docshome.complete")))
        # old core path removed through the manifest union
        self.assertFalse(os.path.exists(old_skill))
        self.assertIn("[removed] .council/.agents/skills/documentation/SKILL.md",
                      r.stdout)


if __name__ == "__main__":
    unittest.main()
