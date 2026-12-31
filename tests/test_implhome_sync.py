"""Tests for tools/sync_implhome.sh — VB reverse pin delivery (2026-12-31).

The script materializes the implementation-home shipped subset
(implementation + decomposition skills, as-is) from the sibling council-impl
repository at the tag pinned in dist/bundle.lock (tag commit + shipped-tree
digest + both SKILL.md metadata.version values, fail-closed) into the
gitignored workspace paths .agents/skills/implementation/ and
.agents/skills/decomposition/.
"""

import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest

try:
    from tests.support import BASH, bash_path, rmtree_force, require_bash
except ImportError:
    from support import BASH, bash_path, rmtree_force, require_bash

WORKTREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYNC_SH = os.path.join(WORKTREE, "tools", "sync_implhome.sh")

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Fix", "GIT_AUTHOR_EMAIL": "fix@example",
    "GIT_AUTHOR_DATE": "2026-01-06T12:00:00+00:00",
    "GIT_COMMITTER_NAME": "Fix", "GIT_COMMITTER_EMAIL": "fix@example",
    "GIT_COMMITTER_DATE": "2026-01-06T12:00:00+00:00",
}

IMPL_VER = "1.13.0"
DEC_VER = "1.8.0"

SHIPPED_FILES = {
    ".agents/skills/implementation/SKILL.md":
        '---\nname: implementation\nmetadata:\n  version: "%s"\n---\n# impl\n' % IMPL_VER,
    ".agents/skills/implementation/helpers/path-gate.sh":
        "#!/usr/bin/env bash\n# path-gate\n",
    ".agents/skills/decomposition/SKILL.md":
        '---\nname: decomposition\nmetadata:\n  version: "%s"\n---\n# dec\n' % DEC_VER,
    ".agents/skills/decomposition/helpers/boundary_check.py":
        "# boundary_check\n",
}


def _run(cmd, cwd=None, env=None):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env)


def _git(repo, *args):
    env = os.environ.copy()
    env.update(GIT_ENV)
    return subprocess.run(
        ["git", "-C", repo, "-c", "user.name=Fix", "-c", "user.email=fix@example"]
        + list(args), capture_output=True, text=True, env=env)


def _tree_digest(root):
    rows = []
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            with open(full, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
            rows.append((rel, digest))
    rows.sort(key=lambda r: r[0].encode("utf-8"))
    blob = "".join("%s  %s\n" % (d, p) for p, d in rows).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _make_home_repo(base):
    repo = os.path.join(base, "council-impl")
    for rel, content in SHIPPED_FILES.items():
        path = os.path.join(repo, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    assert _git(repo, "init", "-q").returncode == 0
    # Byte-exact fixture: never let ambient git eol conversion rewrite archive
    # bytes (Windows core.autocrlf would turn committed LF into CRLF).
    assert _git(repo, "config", "core.autocrlf", "false").returncode == 0
    assert _git(repo, "add", "-A").returncode == 0
    assert _git(repo, "commit", "-q", "-m", "home").returncode == 0
    assert _git(repo, "tag", "v0.1.0").returncode == 0
    commit = _git(repo, "rev-parse", "v0.1.0^{commit}").stdout.strip()
    # No remap for the implementation-home subset: the staged tree is the raw
    # shipped files.
    stage = os.path.join(base, "stage")
    for rel, content in SHIPPED_FILES.items():
        path = os.path.join(stage, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    digest = _tree_digest(stage)
    return repo, commit, digest


def _make_council_ws(base, home_repo, commit, digest, tag="v0.1.0",
                     impl_ver=IMPL_VER, dec_ver=DEC_VER):
    ws = os.path.join(base, "council")
    os.makedirs(os.path.join(ws, "tools"))
    os.makedirs(os.path.join(ws, "dist"))
    shutil.copyfile(SYNC_SH, os.path.join(ws, "tools", "sync_implhome.sh"))
    with open(os.path.join(ws, "dist", "bundle.lock"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write("docassist_tag=v0.1.3\n")
        fh.write("council_impl_tag=%s\n" % tag)
        fh.write("council_impl_commit=%s\n" % commit)
        fh.write("council_impl_tree_sha256=%s\n" % digest)
        fh.write("council_impl_skill_implementation=%s\n" % impl_ver)
        fh.write("council_impl_skill_decomposition=%s\n" % dec_ver)
    env = os.environ.copy()
    env["COUNCIL_IMPL_REPO"] = bash_path(home_repo)
    return ws, env


class TestSyncImplhome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_bash()

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="implhome-sync.")
        self.addCleanup(rmtree_force, self.tmp)
        self.home_repo, self.commit, self.digest = _make_home_repo(self.tmp)

    def _sync(self, ws, env, *args):
        return _run([BASH, "tools/sync_implhome.sh"] + list(args),
                    cwd=ws, env=env)

    def test_materializes_pinned_subset_and_check_passes(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        r = self._sync(ws, env)
        self.assertEqual(r.returncode, 0, r.stderr)
        for rel in SHIPPED_FILES:
            self.assertTrue(os.path.isfile(os.path.join(ws, *rel.split("/"))),
                            rel)
        # materialized skill is the RAW home copy (as-is, no host remap)
        with open(os.path.join(ws, ".agents", "skills", "implementation",
                               "helpers", "path-gate.sh"), encoding="utf-8") as fh:
            self.assertIn("#!/usr/bin/env bash", fh.read())
        r = self._sync(ws, env, "--check")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("check ok", r.stdout)

    def test_wrong_commit_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, "0" * 40,
                                   self.digest)
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("pin commit mismatch", r.stderr)
        self.assertFalse(os.path.exists(
            os.path.join(ws, ".agents", "skills", "implementation")))

    def test_wrong_digest_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   "f" * 64)
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("tree digest mismatch", r.stderr)
        self.assertFalse(os.path.exists(
            os.path.join(ws, ".agents", "skills", "implementation")))

    def test_unknown_tag_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest, tag="v9.9.9")
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unknown pin tag", r.stderr)

    def test_missing_repo_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        env["COUNCIL_IMPL_REPO"] = bash_path(os.path.join(self.tmp, "nope"))
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("council-impl repo not found", r.stderr)

    def test_check_detects_drift(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        self.assertEqual(self._sync(ws, env).returncode, 0)
        target = os.path.join(ws, ".agents", "skills", "decomposition",
                              "SKILL.md")
        with open(target, "a", encoding="utf-8") as fh:
            fh.write("# drift\n")
        r = self._sync(ws, env, "--check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("differs from pin", r.stderr)

    def test_check_without_materialization_fails(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        r = self._sync(ws, env, "--check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("missing materialized", r.stderr)

    def test_missing_lock_key_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        lock = os.path.join(ws, "dist", "bundle.lock")
        with open(lock, encoding="utf-8") as fh:
            lines = [l for l in fh.read().splitlines()
                     if not l.startswith("council_impl_tree_sha256=")]
        with open(lock, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("missing key: council_impl_tree_sha256", r.stderr)

    def test_skill_version_pin_mismatch_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest, impl_ver="9.9.9")
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("implementation SKILL.md version mismatch", r.stderr)
        self.assertFalse(os.path.exists(
            os.path.join(ws, ".agents", "skills", "implementation")))


if __name__ == "__main__":
    unittest.main()
