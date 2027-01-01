"""Tests for tools/sync_docshome.sh — VA2 reverse pin delivery (2026-12-31).

The script materializes the document-home shipped subset (documentation skill
+ writers + document engine + classifier + helpers) from the sibling council-docs repository at the
tag pinned in dist/bundle.lock (tag commit + shipped-tree digest, fail-closed)
into the gitignored workspace paths tools/ and .agents/skills/documentation/.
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
SYNC_SH = os.path.join(WORKTREE, "tools", "sync_docshome.sh")
REMAP_PY = os.path.join(WORKTREE, "dist", "remap_host_paths.py")

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Fix", "GIT_AUTHOR_EMAIL": "fix@example",
    "GIT_AUTHOR_DATE": "2026-01-06T12:00:00+00:00",
    "GIT_COMMITTER_NAME": "Fix", "GIT_COMMITTER_EMAIL": "fix@example",
    "GIT_COMMITTER_DATE": "2026-01-06T12:00:00+00:00",
}

SHIPPED_FILES = {
    ".agents/skills/documentation/SKILL.md":
        "# Documentation Worker\nRun `python3 tools/check_docs.py` on the bundle.\n",
    "tools/header_geometry.py": "# hg\n",
    "tools/header_geometry_lib/__init__.py": "#\n",
    "tools/docmeta.py": "# dm\n",
    "tools/docmeta_lib/__init__.py": "#\n",
    "tools/gen_manifest.py": "# gm\n",
    "tools/gen_manifest_lib/__init__.py": "#\n",
    "tools/bump_version.py": "# bv\n",
    "tools/bump_version_lib/__init__.py": "#\n",
    "tools/check_docs.py": "# cd\n",
    "tools/check_docs_lib/__init__.py": "#\n",
    "tools/tests_helpers.py": "# th\n",
    "tools/tests_helpers_lib/__init__.py": "#\n",
    "tools/classify_bump.py": "# cb\n",
    "tools/classify_bump_lib/__init__.py": "#\n",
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
    repo = os.path.join(base, "council-docs")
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
    # staged shipped tree (host-remapped skill) → digest matching build.sh
    stage = os.path.join(base, "stage")
    for rel, content in SHIPPED_FILES.items():
        path = os.path.join(stage, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    # Run remap through the same bash-resolved python as the script itself, so
    # platform newline translation in the staged tree is identical.
    r = _run([BASH, "-c", 'python3 "$1" "$2"', "_", bash_path(REMAP_PY),
              bash_path(os.path.join(stage, ".agents", "skills",
                                     "documentation", "SKILL.md"))])
    assert r.returncode == 0, r.stderr
    digest = _tree_digest(stage)
    return repo, commit, digest


def _make_council_ws(base, home_repo, commit, digest, tag="v0.1.0"):
    ws = os.path.join(base, "council")
    os.makedirs(os.path.join(ws, "tools"))
    os.makedirs(os.path.join(ws, "dist"))
    shutil.copyfile(SYNC_SH, os.path.join(ws, "tools", "sync_docshome.sh"))
    shutil.copyfile(REMAP_PY, os.path.join(ws, "dist", "remap_host_paths.py"))
    with open(os.path.join(ws, "dist", "bundle.lock"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write("council_docs_tag=%s\n" % tag)
        fh.write("council_docs_commit=%s\n" % commit)
        fh.write("council_docs_tree_sha256=%s\n" % digest)
    env = os.environ.copy()
    env["COUNCIL_DOCS_REPO"] = bash_path(home_repo)
    return ws, env


class TestSyncDocshome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_bash()

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="docshome-sync.")
        self.addCleanup(rmtree_force, self.tmp)
        self.home_repo, self.commit, self.digest = _make_home_repo(self.tmp)

    def _sync(self, ws, env, *args):
        return _run([BASH, "tools/sync_docshome.sh"] + list(args),
                    cwd=ws, env=env)

    def test_materializes_pinned_subset_and_check_passes(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        r = self._sync(ws, env)
        self.assertEqual(r.returncode, 0, r.stderr)
        for rel in SHIPPED_FILES:
            self.assertTrue(os.path.isfile(os.path.join(ws, *rel.split("/"))),
                            rel)
        # materialized skill is the RAW home copy (not host-remapped)
        with open(os.path.join(ws, ".agents", "skills", "documentation",
                               "SKILL.md"), encoding="utf-8") as fh:
            self.assertIn("python3 tools/check_docs.py", fh.read())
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
            os.path.join(ws, "tools", "docmeta.py")))

    def test_wrong_digest_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   "f" * 64)
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("tree digest mismatch", r.stderr)
        self.assertFalse(os.path.exists(
            os.path.join(ws, "tools", "docmeta.py")))

    def test_unknown_tag_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest, tag="v9.9.9")
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unknown pin tag", r.stderr)

    def test_missing_repo_fails_closed(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        env["COUNCIL_DOCS_REPO"] = bash_path(os.path.join(self.tmp, "nope"))
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("council-docs repo not found", r.stderr)

    def test_check_detects_drift(self):
        ws, env = _make_council_ws(self.tmp, self.home_repo, self.commit,
                                   self.digest)
        self.assertEqual(self._sync(ws, env).returncode, 0)
        target = os.path.join(ws, "tools", "docmeta.py")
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
                     if not l.startswith("council_docs_tree_sha256=")]
        with open(lock, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
        r = self._sync(ws, env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("missing key: council_docs_tree_sha256", r.stderr)

    def test_check_protocol_fails_closed_without_materialized_helpers(self):
        """check_protocol.py without the delivered document-home helpers exits 2
        with a remediation hint naming tools/sync_docshome.sh."""
        isolated = os.path.join(self.tmp, "isolated-tools")
        os.makedirs(isolated)
        shutil.copyfile(os.path.join(WORKTREE, "tools", "check_protocol.py"),
                        os.path.join(isolated, "check_protocol.py"))
        r = _run(["python3", os.path.join(isolated, "check_protocol.py"),
                  "--root", isolated], cwd=self.tmp)
        self.assertEqual(r.returncode, 2)
        self.assertIn("check_protocol: INTERNAL ERROR", r.stderr)
        self.assertIn("sync_docshome.sh", r.stderr)

    def test_check_docs_fails_closed_without_materialized_support(self):
        """check_docs.py without the delivered document-home support modules
        exits 2 with a remediation hint naming tools/sync_docshome.sh."""
        isolated = os.path.join(self.tmp, "isolated-tools-docs")
        os.makedirs(isolated)
        shutil.copyfile(os.path.join(WORKTREE, "tools", "check_docs.py"),
                        os.path.join(isolated, "check_docs.py"))
        r = _run(["python3", os.path.join(isolated, "check_docs.py"),
                  "--root", isolated], cwd=self.tmp)
        self.assertEqual(r.returncode, 2)
        self.assertIn("check_docs: INTERNAL ERROR", r.stderr)
        self.assertIn("sync_docshome.sh", r.stderr)

    def test_classify_bump_fails_closed_without_materialized_writers(self):
        isolated = os.path.join(self.tmp, "isolated-tools2")
        os.makedirs(isolated)
        shutil.copyfile(os.path.join(WORKTREE, "tools", "classify_bump.py"),
                        os.path.join(isolated, "classify_bump.py"))
        r = _run(["python3", os.path.join(isolated, "classify_bump.py"),
                  "--help"], cwd=self.tmp)
        self.assertEqual(r.returncode, 2)
        self.assertIn("sync_docshome.sh", r.stderr)


if __name__ == "__main__":
    unittest.main()
