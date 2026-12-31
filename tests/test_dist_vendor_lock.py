#!/usr/bin/env python3
"""test_dist_vendor_lock.py — unittests for dist/build.sh offline vendoring + bundle.lock.

Spec: sess-v4-dist-channel consensus D1/D5/D6 (Action Item 1).  The council-dist
archive must become a self-contained vendored bundle: the docassist wheel (built
OFFLINE from the pinned tag checkout) and the opencode-aside plugin tree are
vendored under vendor/, pins come from the committed dist/bundle.lock, every
mismatch is FATAL (fail-closed), and --relock regenerates the lock in an
explicit bump ritual without producing an archive.

All git activity uses synthetic fixture repos with fixed identity/dates; the
build under test never touches ~/projects/documenter or ~/projects/opencode-aside
(COUNCIL_DOCASSIST_REPO / COUNCIL_ASIDE_REPO always point at fixtures).

Run from repo root:
    python3 -m unittest tests.test_dist_vendor_lock -v
"""

import hashlib
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest

try:
    from tests.support import BASH, require_bash
except ImportError:
    from support import BASH, require_bash


def setUpModule():
    require_bash()

WORKTREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_SRC = os.path.join(WORKTREE, "dist")
BUILD_SH_SRC = os.path.join(DIST_SRC, "build.sh")

# Fixed git identity + dates: fixture commits must never depend on (or leak)
# the ambient git config.  FIX_DATE is also the SOURCE_DATE_EPOCH for the
# reproducible wheel rebuild build.sh must perform per consensus amendment
# (SOURCE_DATE_EPOCH = `git log -1 --format=%ct <tag>` of the fixture).
GIT_NAME = "Fix"
GIT_EMAIL = "fix@example"
FIX_DATE = "2026-01-06T12:00:00+00:00"
FIX_EPOCH = "1767700800"
GIT_ENV_BASE = {
    "GIT_AUTHOR_NAME": GIT_NAME,
    "GIT_AUTHOR_EMAIL": GIT_EMAIL,
    "GIT_AUTHOR_DATE": FIX_DATE,
    "GIT_COMMITTER_NAME": GIT_NAME,
    "GIT_COMMITTER_EMAIL": GIT_EMAIL,
    "GIT_COMMITTER_DATE": FIX_DATE,
}

DOCASSIST_TAG = "v0.1.3"
ASIDE_TAG = "v0.4.0"
WHEEL_NAME = "docassist-0.1.3-py3-none-any.whl"

LOCK_KEYS = (
    "docassist_tag",
    "docassist_commit",
    "docassist_wheel",
    "docassist_wheel_sha256",
    "aside_tag",
    "aside_tree_sha256",
)


# ---------------------------------------------------------------------------
# Helpers (small duplication of test_dist_composition.py style on purpose)
# ---------------------------------------------------------------------------

def _run(cmd, cwd=None, env=None):
    """Run a command; return CompletedProcess (text mode)."""
    return subprocess.run(
        cmd, capture_output=True, text=True, cwd=cwd, env=env,
    )


def _git(repo, *args):
    """git -C <repo> with fixed identity (env dates + -c user flags) so fixture
    commits never depend on the ambient git config.  Returns CompletedProcess."""
    env = os.environ.copy()
    env.update(GIT_ENV_BASE)
    return subprocess.run(
        ["git", "-C", repo,
         "-c", "user.name=%s" % GIT_NAME,
         "-c", "user.email=%s" % GIT_EMAIL] + list(args),
        capture_output=True, text=True, cwd=repo, env=env,
    )


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _build_scratch_council_repo(tmpdir, build_sh_content=None):
    """Materialize a scratch council repo and git-init it (untagged HEAD).

    Returns the repo path.  Sources: synthetic minimal stubs (fallback/,
    docs/spec corpus, tools/) + the REAL dist/ scripts, stubs/ and
    remap_host_paths.py copied from the worktree (the existing scratch pattern
    in test_dist_composition.py / test_build_exact_match.py).  No bundle.lock —
    callers write it per scenario (an untracked file would trip the dirty-tree
    guard, so committing is the caller's job after writing).
    """
    repo = os.path.join(tmpdir, "council")
    os.makedirs(repo)

    # Synthetic council sources (enough for build.sh to stage core/templates)
    synth_dirs = [
        "fallback",
        os.path.join("docs", "spec", "documentation-rules"),
        os.path.join("docs", "spec", "documenter-service"),
        os.path.join("docs", "spec", "protocol-core"),
        os.path.join("docs", "spec", "glossary"),
        os.path.join("docs", "spec", "archive"),
        "tools",
        os.path.join(".agents", "skills", "documentation"),
        os.path.join(".opencode", "agents"),
    ]
    for d in synth_dirs:
        os.makedirs(os.path.join(repo, d), exist_ok=True)
    synth_files = [
        "fallback/index.md",
        "docs/spec/documentation-rules/index.md",
        "docs/spec/documenter-service/index.md",
        "docs/spec/protocol-core/index.md",
        "docs/spec/glossary/index.md",
        "docs/spec/archive/index.md",
        "tools/check_all.py",
        ".agents/skills/documentation/SKILL.md",
        "AGENTS.md",
    ]
    for rel in synth_files:
        with open(os.path.join(repo, rel), "w") as f:
            f.write("# placeholder\n")

    # Real dist/ content into the scratch repo
    dist_dir = os.path.join(repo, "dist")
    shutil.copytree(DIST_SRC, dist_dir,
                    ignore=shutil.ignore_patterns("out", "__pycache__"))
    if build_sh_content is not None:
        with open(os.path.join(dist_dir, "build.sh"), "w") as f:
            f.write(build_sh_content)

    r = _git(repo, "init", "-q")
    assert r.returncode == 0, r.stderr
    r = _git(repo, "add", ".")
    assert r.returncode == 0, r.stderr
    r = _git(repo, "commit", "-q", "-m", "init")
    assert r.returncode == 0, r.stderr

    # Isolation check: fresh repo, no tags, own toplevel
    r = _git(repo, "tag", "-l")
    assert r.stdout.strip() == "", "scratch repo must start untagged"
    return repo


def _commit_all(repo, msg="lock"):
    r = _git(repo, "add", "-A")
    assert r.returncode == 0, r.stderr
    r = _git(repo, "commit", "-q", "-m", msg)
    assert r.returncode == 0, r.stderr


def _build_docassist_fixture(tmpdir):
    """Synthetic docassist git repo: setuptools package tagged v0.1.3.

    Two commits; the tag points at HEAD.  The FIRST commit sha doubles as the
    'wrong' older commit for the pin-mismatch scenario.
    Returns (repo_path, head_sha, older_sha).
    """
    repo = os.path.join(tmpdir, "docassist")
    pkg = os.path.join(repo, "docassist")
    os.makedirs(pkg)

    pyproject = "\n".join([
        "[build-system]",
        'requires = ["setuptools>=61"]',
        'build-backend = "setuptools.build_meta"',
        "",
        "[project]",
        'name = "docassist"',
        'version = "0.1.3"',
        'requires-python = ">=3.9"',
        "description = \"synthetic fixture\"",
        "",
        "[tool.setuptools.packages.find]",
        "include = [\"docassist*\"]",
        "",
    ])
    with open(os.path.join(repo, "pyproject.toml"), "w") as f:
        f.write(pyproject)
    with open(os.path.join(pkg, "__init__.py"), "w") as f:
        f.write('__version__ = "0.1.3"\n')

    assert _git(repo, "init", "-q").returncode == 0
    assert _git(repo, "add", ".").returncode == 0
    assert _git(repo, "commit", "-q", "-m", "older seed").returncode == 0
    older_sha = _git(repo, "rev-list", "-n", "1", "HEAD").stdout.strip()

    with open(os.path.join(repo, "CHANGELOG.md"), "w") as f:
        f.write("# changelog\n")
    assert _git(repo, "add", "-A").returncode == 0
    assert _git(repo, "commit", "-q", "-m", "release v0.1.3").returncode == 0
    assert _git(repo, "tag", DOCASSIST_TAG).returncode == 0
    head_sha = _git(repo, "rev-list", "-n", "1", DOCASSIST_TAG).stdout.strip()
    return repo, head_sha, older_sha


def _build_aside_fixture(tmpdir):
    """Synthetic opencode-aside git repo: tracked plugin/ tree tagged v0.4.0,
    plus an UNTRACKED node_modules/ that must never be vendored."""
    repo = os.path.join(tmpdir, "opencode-aside")
    aside = os.path.join(repo, "plugin", "aside")
    os.makedirs(aside)
    nm = os.path.join(aside, "node_modules")
    os.makedirs(nm)

    with open(os.path.join(aside, "index.ts"), "w") as f:
        f.write("// aside plugin entry\nexport const version = '%s';\n" % ASIDE_TAG)
    with open(os.path.join(aside, "package.json"), "w") as f:
        f.write('{"name": "opencode-aside", "version": "%s"}\n' % ASIDE_TAG[1:])
    with open(os.path.join(nm, "junk.js"), "w") as f:
        f.write("// untracked junk — must NEVER enter the vendor tree\n")

    with open(os.path.join(repo, ".gitignore"), "w") as f:
        f.write("node_modules/\n")

    assert _git(repo, "init", "-q").returncode == 0
    assert _git(repo, "add", ".").returncode == 0
    assert _git(repo, "commit", "-q", "-m", "aside plugin").returncode == 0
    assert _git(repo, "tag", ASIDE_TAG).returncode == 0
    return repo


class _FixtureMixin(unittest.TestCase):
    """Shared fixture machinery: two component repos + a relock-derived lock."""

    @classmethod
    def setUpClass(cls):
        cls._fixture_tmp = tempfile.mkdtemp(prefix="dl-fixtures.")
        cls.docassist_repo, cls.da_head, cls.da_older = \
            _build_docassist_fixture(cls._fixture_tmp)
        cls.aside_repo = _build_aside_fixture(cls._fixture_tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, "_fixture_tmp", ""), ignore_errors=True)

    # -- per-test scratch workspace --------------------------------------

    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="dl-ws.")
        self.repo = _build_scratch_council_repo(self.ws)
        self.env = os.environ.copy()
        self.env.pop("COUNCIL_ALLOW_DIRTY", None)
        self.env["COUNCIL_DOCASSIST_REPO"] = self.docassist_repo
        self.env["COUNCIL_ASIDE_REPO"] = self.aside_repo
        self.lock_path = os.path.join(self.repo, "dist", "bundle.lock")

        if os.path.isfile(self.lock_path):
            # A committed dist/bundle.lock in the real repo gets copied into
            # scratch by the fixture builder; scenarios write their own.
            os.remove(self.lock_path)
            _commit_all(self.repo, "drop pre-copied lock")

    def tearDown(self):
        shutil.rmtree(getattr(self, "ws", ""), ignore_errors=True)

    # -- scenario helpers --------------------------------------------------

    def run_relock(self):
        return _run([BASH, "dist/build.sh", "--relock"],
                    cwd=self.repo, env=self.env)

    def run_build(self, version="vtest"):
        return _run([BASH, "dist/build.sh", version],
                    cwd=self.repo, env=self.env)

    def relock_lock(self):
        """Run --relock against the fixtures, commit the produced lock, and
        return its parsed key=value dict.  The expected hashes are DERIVED by
        this relock itself — never hardcoded."""
        result = self.run_relock()
        self.assertEqual(result.returncode, 0,
                         "--relock failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        parsed = {}
        with open(self.lock_path) as f:
            for line in f:
                line = line.strip()
                if line and "=" in line:
                    k, v = line.split("=", 1)
                    parsed[k] = v
        _commit_all(self.repo, "relock lock")
        return parsed

    def edit_lock_value(self, key, value):
        """Corrupt one value in the relock-produced lock and commit it."""
        lines = []
        seen = False
        with open(self.lock_path) as f:
            for line in f:
                s = line.rstrip("\n")
                if s.startswith(key + "="):
                    lines.append("%s=%s" % (key, value))
                    seen = True
                else:
                    lines.append(s)
        assert seen, "lock has no key %s" % key
        with open(self.lock_path, "w") as f:
            f.write("\n".join(lines) + "\n")
        _commit_all(self.repo, "corrupt lock")

    def drop_lock_key(self, key):
        """Remove one key entirely from the lock; commit the rest."""
        lines = [line for line in open(self.lock_path).read().splitlines()
                 if line.strip() and not line.startswith(key + "=")]
        with open(self.lock_path, "w") as f:
            f.write("\n".join(lines) + "\n")
        _commit_all(self.repo, "incomplete lock")

    def archive_path(self, version="vtest"):
        return os.path.join(self.repo, "dist", "out",
                            "council-dist-%s.tar.gz" % version)


# ---------------------------------------------------------------------------
# Test 1: full vendoring build
# ---------------------------------------------------------------------------
class TestBuildVendorsWheelAndAside(_FixtureMixin):
    """Archive contains the vendored wheel + aside tree + bundle.lock;
    node_modules and core-manifest contamination are impossible."""

    def test_build_vendors_wheel_and_aside(self):
        # Two-step pattern: relock first (derives correct pins from the
        # fixtures), then a normal build must succeed against that lock.
        lock = self.relock_lock()
        result = self.run_build()
        self.assertEqual(result.returncode, 0,
                         "build failed:\n%s\n%s"
                         % (result.stdout[-3000:], result.stderr[-1000:]))
        archive = self.archive_path()
        self.assertTrue(os.path.isfile(archive),
                        "archive not produced: %s" % archive)
        extract = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                names = tf.getnames()
                tf.extractall(extract)
            wheel_entry = ("council-dist/vendor/wheels/%s"
                           % lock["docassist_wheel"])
            self.assertIn(wheel_entry, names)
            self.assertIn("council-dist/vendor/aside/plugin/aside/index.ts",
                          names)
            self.assertIn("council-dist/bundle.lock", names)
            # git archive ships tracked files only → node_modules can't enter
            self.assertFalse(
                [n for n in names if "node_modules" in n],
                "node_modules must NOT be vendored: %r"
                % [n for n in names if "node_modules" in n])
            # Vendored material lives OUTSIDE core/ and out of the manifest
            self.assertFalse(
                any("/core/vendor/" in n for n in names),
                "vendor/ must live at archive root, not under core/")
            with open(os.path.join(extract, "council-dist",
                                   "core-manifest.txt")) as f:
                manifest = f.read()
            self.assertNotIn("vendor/", manifest,
                             "core-manifest must carry no vendor/ entries")
            self.assertNotIn("bundle.lock", manifest,
                             "core-manifest must carry no bundle.lock entries")
        finally:
            shutil.rmtree(extract, ignore_errors=True)


# ---------------------------------------------------------------------------
# Tests 2–6: fail-closed guards
# ---------------------------------------------------------------------------
class TestFailClosedGuards(_FixtureMixin):
    """Every pin/hash mismatch and malformed lock state aborts the build.
    All scenarios start from a relock-produced (correct) lock and corrupt it."""

    def _flip_last_hex(self, hexvalue):
        last = hexvalue[-1]
        return hexvalue[:-1] + ("0" if last != "0" else "1")

    def test_wheel_hash_mismatch_fatal(self):
        lock = self.relock_lock()
        # Corrupt the wheel sha by flipping its last hex char
        bad = self._flip_last_hex(lock["docassist_wheel_sha256"])
        assert bad != lock["docassist_wheel_sha256"]
        self.edit_lock_value("docassist_wheel_sha256", bad)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "wrong wheel sha must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("mismatch", out.lower())

    def test_tree_hash_mismatch_fatal(self):
        lock = self.relock_lock()
        bad = self._flip_last_hex(lock["aside_tree_sha256"])
        assert bad != lock["aside_tree_sha256"]
        self.edit_lock_value("aside_tree_sha256", bad)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "wrong aside tree sha must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("mismatch", out.lower())

    def test_missing_lock_fatal(self):
        # No dist/bundle.lock at all (scratch repo is committed clean)
        self.assertFalse(os.path.isfile(self.lock_path))
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "missing bundle.lock must abort the build")
        self.assertIn("FATAL", result.stdout + result.stderr)

    def test_incomplete_lock_fatal(self):
        # Drop one key entirely; everything else valid
        lock = self.relock_lock()
        self.drop_lock_key("aside_tag")
        with open(self.lock_path) as f:
            self.assertNotIn("aside_tag=", f.read())
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "incomplete lock must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)

    def test_commit_pin_mismatch_fatal(self):
        # Lock claims the OLDER commit while the tag points at HEAD
        lock = self.relock_lock()
        self.assertEqual(lock["docassist_commit"], self.da_head)
        self.assertNotEqual(self.da_head, self.da_older)
        self.edit_lock_value("docassist_commit", self.da_older)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "commit pin mismatch must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)


# ---------------------------------------------------------------------------
# Test 7: explicit re-lock ritual
# ---------------------------------------------------------------------------
class TestRelockGeneratesLock(_FixtureMixin):
    """--relock regenerates dist/bundle.lock from the component repos and
    exits WITHOUT producing an archive."""

    def test_relock_generates_lock(self):
        result = self.run_relock()
        self.assertEqual(result.returncode, 0,
                         "--relock failed:\n%s\n%s"
                         % (result.stdout[-2000:], result.stderr[-1000:]))
        self.assertTrue(os.path.isfile(self.lock_path),
                        "--relock must write dist/bundle.lock")
        parsed = {}
        with open(self.lock_path) as f:
            for line in f:
                line = line.strip()
                if line and "=" in line:
                    k, v = line.split("=", 1)
                    parsed[k] = v
        for key in LOCK_KEYS:
            self.assertIn(key, parsed, "lock missing key %s" % key)
            self.assertTrue(parsed[key], "lock key %s must be non-empty" % key)
        # Exactly the six sanctioned keys — no extras
        self.assertEqual(set(parsed.keys()), set(LOCK_KEYS),
                         "lock must carry exactly the six keys, got %r"
                         % sorted(parsed.keys()))
        self.assertEqual(parsed["docassist_tag"], DOCASSIST_TAG)
        self.assertEqual(parsed["aside_tag"], ASIDE_TAG)
        self.assertEqual(parsed["docassist_commit"], self.da_head)
        # The hashes are DERIVED from this relock's own rebuild/export: a
        # second --relock over the same fixtures must reproduce them
        # byte-identically (determinism of the lock-bump ritual).
        first = dict(parsed)
        with open(self.lock_path) as f:
            first_bytes = f.read()
        result2 = self.run_relock()
        self.assertEqual(result2.returncode, 0,
                         "second --relock failed:\n%s\n%s"
                         % (result2.stdout[-2000:], result2.stderr[-1000:]))
        with open(self.lock_path) as f:
            self.assertEqual(f.read(), first_bytes,
                             "--relock over identical fixture tags must "
                             "produce a byte-identical lock")
        self.assertEqual(first["docassist_wheel_sha256"],
                         parsed["docassist_wheel_sha256"])
        # The wheel name must be the pip-canonical artifact of version 0.1.3
        self.assertEqual(parsed["docassist_wheel"], WHEEL_NAME)
        # NO archive produced by re-lock
        self.assertFalse(
            os.path.isdir(os.path.join(self.repo, "dist", "out")),
            "--relock must NOT produce an archive (no dist/out/)")


# ---------------------------------------------------------------------------
# Test 8: deterministic tree digest across builds
# ---------------------------------------------------------------------------
class TestDeterministicTreeSha(_FixtureMixin):
    """A single relock lock verifies against TWO independent builds: the
    aside-export+hash routine is deterministic (SOURCE_DATE_EPOCH-pinned
    wheel rebuild included)."""

    def test_deterministic_tree_sha(self):
        lock = self.relock_lock()
        r1 = self.run_build("det-a")
        self.assertEqual(r1.returncode, 0,
                         "first build failed:\n%s\n%s"
                         % (r1.stdout[-2000:], r1.stderr[-1000:]))
        # wheel hash must be captured BEFORE the second build wipes dist/out/
        def vendored_wheel_sha(version):
            archive = self.archive_path(version)
            self.assertTrue(os.path.isfile(archive),
                            "archive %s missing" % version)
            extract = tempfile.mkdtemp()
            try:
                with tarfile.open(archive, "r:gz") as tf:
                    tf.extractall(extract)
                vendored = os.path.join(extract, "council-dist", "vendor",
                                        "wheels")
                names = sorted(os.listdir(vendored))
                self.assertEqual(names, [lock["docassist_wheel"]])
                return _sha256_file(os.path.join(vendored, names[0]))
            finally:
                shutil.rmtree(extract, ignore_errors=True)
        sha_a = vendored_wheel_sha("det-a")
        # Second build from the identical tags + same lock: every recomputed
        # hash must verify, and the wheel BYTES must be identical (catches a
        # rebuild not pinned by SOURCE_DATE_EPOCH).
        r2 = self.run_build("det-b")
        self.assertEqual(r2.returncode, 0,
                         "second build failed (non-deterministic digest?):\n"
                         "%s\n%s" % (r2.stdout[-2000:], r2.stderr[-1000:]))
        sha_b = vendored_wheel_sha("det-b")
        self.assertEqual(sha_a, sha_b,
                         "wheel rebuild is not reproducible across builds")


# ---------------------------------------------------------------------------
# Test 9: missing component repo
# ---------------------------------------------------------------------------
class TestRepoMissingFatal(_FixtureMixin):
    """A nonexistent COUNCIL_ASIDE_REPO aborts the build before anything else."""

    def test_repo_missing_fatal(self):
        self.relock_lock()
        self.env["COUNCIL_ASIDE_REPO"] = "/nonexistent/repo/path"
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "missing aside repo must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("/nonexistent/repo/path", out)


if __name__ == "__main__":
    unittest.main()