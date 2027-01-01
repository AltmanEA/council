#!/usr/bin/env python3
"""test_dist_vendor_lock.py — unittests for dist/build.sh offline vendoring + bundle.lock.

Spec: sess-v4-dist-channel consensus D1/D5/D6 (Action Item 1); track (0′),
2026-12-31: the opencode-aside plugin tree was retired; VA1 (2026-12-31): the
lock adds the document-home lock group (council_docs_tag / council_docs_commit
/ council_docs_tree_sha256) and the archive vendors the council-docs shipped
subset under vendor/council-docs/; VB (2026-12-31): the lock adds the
implementation-home lock group (council_impl_tag / council_impl_commit /
council_impl_tree_sha256 / council_impl_skill_implementation /
council_impl_skill_decomposition) and the archive vendors the council-impl
shipped subset under vendor/council-impl/.  DR-AC8: DocAssist now lives in
council-docs as a docassist/ package; its wheel is built OFFLINE from the
pinned council-docs tag checkout (council_docs_tag / council_docs_commit),
and the lock carries ten keys (five council_docs_* + five council_impl_*).
The old standalone docassist repo and COUNCIL_DOCASSIST_REPO are no longer
used.  Every mismatch is FATAL (fail-closed), and --relock regenerates the
lock in an explicit bump ritual without producing an archive.

All git activity uses synthetic fixture repos with fixed identity/dates; the
build under test never touches real sibling repos (COUNCIL_DOCS_REPO and
COUNCIL_IMPL_REPO always point at the fixtures).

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

WHEEL_NAME = "docassist-0.1.3-py3-none-any.whl"

LOCK_KEYS = (
    "council_docs_tag",
    "council_docs_commit",
    "council_docs_tree_sha256",
    "council_docs_docassist_wheel",
    "council_docs_docassist_wheel_sha256",
    "council_impl_tag",
    "council_impl_commit",
    "council_impl_tree_sha256",
    "council_impl_skill_implementation",
    "council_impl_skill_decomposition",
)

DOCS_HOME_TAG = "v0.1.0"
IMPL_HOME_TAG = "v0.1.0"
IMPL_SKILL_IMPL_VERSION = "1.13.0"
IMPL_SKILL_DEC_VERSION = "1.8.0"

# Shipped subset exported from the council-docs tag (VA1): documentation skill
# + the four corpus writer modules with their private _lib packages.
DOCS_HOME_FILES = (
    ".agents/skills/documentation/SKILL.md",
    "tools/header_geometry.py",
    "tools/header_geometry_lib/__init__.py",
    "tools/docmeta.py",
    "tools/docmeta_lib/__init__.py",
    "tools/gen_manifest.py",
    "tools/gen_manifest_lib/__init__.py",
    "tools/bump_version.py",
    "tools/bump_version_lib/__init__.py",
    "tools/check_docs.py",
    "tools/check_docs_lib/__init__.py",
    "tools/tests_helpers.py",
    "tools/tests_helpers_lib/__init__.py",
    "tools/classify_bump.py",
    "tools/classify_bump_lib/__init__.py",
)
# Documentation canon exported by build.sh from the same pinned home tag into
# the host core docs corpus (step 1).
DOCS_HOME_CANON_FILES = (
    "docs/spec/documentation-rules/index.md",
    "docs/spec/documenter-service/index.md",
    "docs/spec/documenter-service/impl-guide.md",
    "CHANGELOGS/documentation-rules.changes.md",
    "CHANGELOGS/documenter-service.changes.md",
    "CHANGELOGS/documenter-service-impl-guide.changes.md",
)
DOCS_HOME_WRITERS = (
    "header_geometry.py", "header_geometry_lib",
    "docmeta.py", "docmeta_lib",
    "gen_manifest.py", "gen_manifest_lib",
    "bump_version.py", "bump_version_lib",
    "check_docs.py", "check_docs_lib",
    "tests_helpers.py", "tests_helpers_lib",
    "classify_bump.py", "classify_bump_lib",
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
        "tools/check_protocol.py",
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


def _build_council_docs_fixture(tmpdir, real_writers=False):
    """Synthetic council-docs git repo tagged v0.1.0 with the shipped subset
    + the docassist setuptools package (DR-AC8: the wheel is built offline
    from this very tag; version 0.1.3).

    real_writers=True copies the real writer modules (worktree tools/, identical
    to the home copies) and the real documentation SKILL.md so installed
    manifests can be generated in live dry-run fixtures.
    Returns the repo path.
    """
    repo = os.path.join(tmpdir, "council-docs")
    if real_writers:
        for name in DOCS_HOME_WRITERS:
            src = os.path.join(WORKTREE, "tools", name)
            dst = os.path.join(repo, "tools", name)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.isdir(src):
                shutil.copytree(src, dst,
                                ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(src, dst)
        skill_dst = os.path.join(repo, ".agents", "skills",
                                 "documentation", "SKILL.md")
        os.makedirs(os.path.dirname(skill_dst), exist_ok=True)
        shutil.copy2(os.path.join(WORKTREE, ".agents", "skills",
                                  "documentation", "SKILL.md"), skill_dst)
    else:
        for rel in DOCS_HOME_FILES:
            path = os.path.join(repo, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("# synthetic council-docs fixture\n")
    # Documentation canon files are needed in both fixture variants (build.sh
    # exports them into the host core docs corpus from the pinned home tag).
    canon_stubs = {
        "docs/spec/documentation-rules/index.md": (
            "documentation-rules", "Documentation Rules",
            "CHANGELOGS/documentation-rules.changes.md", ""),
        "docs/spec/documenter-service/index.md": (
            "documenter-service", "Documenter",
            "CHANGELOGS/documenter-service.changes.md",
            "allow_non_index_paths: true\n"),
        "docs/spec/documenter-service/impl-guide.md": (
            "documenter-service-impl-guide", "Documenter Implementation Guide",
            "CHANGELOGS/documenter-service-impl-guide.changes.md",
            "allow_non_index_paths: true\n"),
    }
    for rel in DOCS_HOME_CANON_FILES:
        path = os.path.join(repo, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            if rel.startswith("docs/"):
                did, title, cl, extra = canon_stubs[rel]
                stub = ("# %s\n\nid: %s\nVersion: 0.0.1\nStatus: active\n"
                        "Abstraction: reference\n%s"
                        "changelog-path: %s\n\n---\n\nStub document.\n"
                        % (title, did, extra, cl))
            else:
                stub = "<!-- CHANGES: seed -->\n"
            f.write(stub)
    # DR-AC8: minimal docassist setuptools package inside council-docs; the
    # wheel is built offline from the tag below.  Explicit package list so
    # auto-discovery never trips over tools/.  LF bytes everywhere: the git
    # archive and the wheel must stay deterministic.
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
        "[tool.setuptools]",
        'packages = ["docassist"]',
        "",
    ])
    with open(os.path.join(repo, "pyproject.toml"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write(pyproject)
    pkg_dir = os.path.join(repo, "docassist")
    os.makedirs(pkg_dir, exist_ok=True)
    with open(os.path.join(pkg_dir, "__init__.py"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write('__version__ = "0.1.3"\n')
    assert _git(repo, "init", "-q").returncode == 0
    assert _git(repo, "add", "-A").returncode == 0
    assert _git(repo, "commit", "-q", "-m", "release v0.1.0").returncode == 0
    assert _git(repo, "tag", DOCS_HOME_TAG).returncode == 0
    return repo


def _build_council_impl_fixture(tmpdir, real_skills=False):
    """Synthetic council-impl git repo tagged v0.1.0 with the shipped subset
    (implementation + decomposition skills, as-is).

    real_skills=True copies the real skills from the worktree (materialized
    pin).  Returns the repo path.
    """
    repo = os.path.join(tmpdir, "council-impl")
    if real_skills:
        for name in ("implementation", "decomposition"):
            src = os.path.join(WORKTREE, ".agents", "skills", name)
            dst = os.path.join(repo, ".agents", "skills", name)
            shutil.copytree(src, dst,
                            ignore=shutil.ignore_patterns("__pycache__"))
    else:
        imp_skill = os.path.join(repo, ".agents", "skills", "implementation",
                                 "SKILL.md")
        dec_skill = os.path.join(repo, ".agents", "skills", "decomposition",
                                 "SKILL.md")
        for path in (imp_skill, dec_skill,
                     os.path.join(repo, ".agents", "skills", "implementation",
                                  "helpers", "path-gate.sh"),
                     os.path.join(repo, ".agents", "skills", "decomposition",
                                  "helpers", "boundary_check.py")):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(imp_skill, "w", encoding="utf-8", newline="\n") as f:
            f.write('---\nname: implementation\nmetadata:\n'
                    '  version: "%s"\n---\n# synthetic impl\n'
                    % IMPL_SKILL_IMPL_VERSION)
        with open(dec_skill, "w", encoding="utf-8", newline="\n") as f:
            f.write('---\nname: decomposition\nmetadata:\n'
                    '  version: "%s"\n---\n# synthetic dec\n'
                    % IMPL_SKILL_DEC_VERSION)
        with open(os.path.join(repo, ".agents", "skills", "implementation",
                               "helpers", "path-gate.sh"),
                  "w", encoding="utf-8", newline="\n") as f:
            f.write("#!/usr/bin/env bash\n")
        with open(os.path.join(repo, ".agents", "skills", "decomposition",
                               "helpers", "boundary_check.py"),
                  "w", encoding="utf-8", newline="\n") as f:
            f.write("# boundary\n")
    assert _git(repo, "init", "-q").returncode == 0
    # Byte-exact fixture: never let ambient git eol conversion rewrite
    # archive bytes (Windows core.autocrlf would turn committed LF into CRLF).
    assert _git(repo, "config", "core.autocrlf", "false").returncode == 0
    assert _git(repo, "add", "-A").returncode == 0
    assert _git(repo, "commit", "-q", "-m", "release v0.1.0").returncode == 0
    assert _git(repo, "tag", IMPL_HOME_TAG).returncode == 0
    return repo


class _FixtureMixin(unittest.TestCase):
    """Shared fixture machinery: component repos + a relock-derived lock."""

    @classmethod
    def setUpClass(cls):
        cls._fixture_tmp = tempfile.mkdtemp(prefix="dl-fixtures.")
        cls.council_docs_repo = _build_council_docs_fixture(cls._fixture_tmp)
        cls.council_impl_repo = _build_council_impl_fixture(cls._fixture_tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, "_fixture_tmp", ""), ignore_errors=True)

    # -- per-test scratch workspace --------------------------------------

    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="dl-ws.")
        self.repo = _build_scratch_council_repo(self.ws)
        self.env = os.environ.copy()
        self.env.pop("COUNCIL_ALLOW_DIRTY", None)
        self.env["COUNCIL_DOCS_REPO"] = self.council_docs_repo
        self.env["COUNCIL_IMPL_REPO"] = self.council_impl_repo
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
class TestBuildVendorsWheel(_FixtureMixin):
    """Archive contains the vendored wheel + bundle.lock, no retired aside
    tree, and no core-manifest contamination."""

    def test_build_vendors_wheel(self):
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
                           % lock["council_docs_docassist_wheel"])
            self.assertIn(wheel_entry, names)
            self.assertIn("council-dist/bundle.lock", names)
            # VA1: the document-home shipped subset rides under
            # vendor/council-docs/ (skill + writer cluster).
            self.assertIn(
                "council-dist/vendor/council-docs/.agents/skills/documentation/SKILL.md",
                names)
            for name in DOCS_HOME_WRITERS:
                entry = "council-dist/vendor/council-docs/tools/%s" % name
                self.assertTrue(
                    entry in names or any(n.startswith(entry + "/") for n in names),
                    "missing vendored document-home entry: %s" % entry)
            # VB: the implementation-home shipped subset rides under
            # vendor/council-impl/ (both skills, as-is).
            self.assertIn(
                "council-dist/vendor/council-impl/.agents/skills/implementation/SKILL.md",
                names)
            self.assertIn(
                "council-dist/vendor/council-impl/.agents/skills/decomposition/SKILL.md",
                names)
            # Retired component: no aside tree may be shipped any more.
            self.assertFalse(
                [n for n in names if "vendor/aside" in n],
                "retired vendor/aside must NOT be vendored: %r"
                % [n for n in names if "vendor/aside" in n])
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
            # VA1: the moved writer cluster and documentation skill are not
            # part of core (delivered by the 15-docshome section).
            for moved in DOCS_HOME_WRITERS:
                if moved.endswith("_lib"):
                    self.assertNotIn(".council/tools/%s/" % moved, manifest,
                                     "core-manifest must not ship %s" % moved)
                else:
                    self.assertNotIn(".council/tools/%s" % moved, manifest,
                                     "core-manifest must not ship %s" % moved)
            self.assertNotIn("skills/documentation", manifest,
                             "core-manifest must not ship the documentation skill")
            # VB: the implementation and decomposition skills are pin-delivered
            # by the 16-implhome section, never core.
            self.assertNotIn("skills/implementation", manifest,
                             "core-manifest must not ship the implementation skill")
            self.assertNotIn("skills/decomposition", manifest,
                             "core-manifest must not ship the decomposition skill")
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
        bad = self._flip_last_hex(lock["council_docs_docassist_wheel_sha256"])
        assert bad != lock["council_docs_docassist_wheel_sha256"]
        self.edit_lock_value("council_docs_docassist_wheel_sha256", bad)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "wrong wheel sha must abort the build")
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
        self.drop_lock_key("council_docs_docassist_wheel")
        with open(self.lock_path) as f:
            self.assertNotIn("council_docs_docassist_wheel=", f.read())
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "incomplete lock must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)

    def test_commit_pin_mismatch_fatal(self):
        # Lock claims a wrong commit while the tag points at its real commit
        lock = self.relock_lock()
        head = _git(self.council_docs_repo, "rev-list", "-n", "1",
                    DOCS_HOME_TAG).stdout.strip()
        self.assertEqual(lock["council_docs_commit"], head)
        self.edit_lock_value("council_docs_commit", "0" * 40)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "commit pin mismatch must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)

    def test_docshome_tree_hash_mismatch_fatal(self):
        # VA1: a wrong council_docs_tree_sha256 aborts the build (fail-closed)
        lock = self.relock_lock()
        bad = self._flip_last_hex(lock["council_docs_tree_sha256"])
        assert bad != lock["council_docs_tree_sha256"]
        self.edit_lock_value("council_docs_tree_sha256", bad)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "wrong document-home tree sha must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("mismatch", out.lower())

    def test_docshome_missing_key_fatal(self):
        self.relock_lock()
        self.drop_lock_key("council_docs_tag")
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "missing document-home lock key must abort the build")
        self.assertIn("FATAL", result.stdout + result.stderr)

    def test_implhome_tree_hash_mismatch_fatal(self):
        # VB: a wrong council_impl_tree_sha256 aborts the build (fail-closed)
        lock = self.relock_lock()
        bad = self._flip_last_hex(lock["council_impl_tree_sha256"])
        assert bad != lock["council_impl_tree_sha256"]
        self.edit_lock_value("council_impl_tree_sha256", bad)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "wrong implementation-home tree sha must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("mismatch", out.lower())

    def test_implhome_missing_key_fatal(self):
        self.relock_lock()
        self.drop_lock_key("council_impl_tag")
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "missing implementation-home lock key must abort the build")
        self.assertIn("FATAL", result.stdout + result.stderr)

    def test_implhome_skill_version_mismatch_fatal(self):
        # VB: the lock skill pins must agree with the staged metadata.version
        self.relock_lock()
        self.edit_lock_value("council_impl_skill_implementation", "9.9.9")
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "skill-version pin mismatch must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("version", out.lower())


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
        # Exactly the ten sanctioned keys — no extras (DR-AC8: five
        # council_docs_* + five council_impl_*; the old docassist_* group is
        # gone, its absence covered by this set equality)
        self.assertEqual(set(parsed.keys()), set(LOCK_KEYS),
                         "lock must carry exactly the ten keys, got %r"
                         % sorted(parsed.keys()))
        self.assertEqual(parsed["council_docs_tag"], DOCS_HOME_TAG)
        head = _git(self.council_docs_repo, "rev-list", "-n", "1",
                    DOCS_HOME_TAG).stdout.strip()
        self.assertEqual(parsed["council_docs_commit"], head)
        self.assertTrue(parsed["council_docs_tree_sha256"],
                        "council_docs_tree_sha256 must be non-empty")
        self.assertEqual(parsed["council_docs_docassist_wheel"], WHEEL_NAME)
        wheel_sha = parsed["council_docs_docassist_wheel_sha256"]
        self.assertRegex(wheel_sha, r"^[0-9a-f]{64}$",
                         "council_docs_docassist_wheel_sha256 must be "
                         "64 lowercase hex chars, got %r" % wheel_sha)
        self.assertEqual(parsed["council_impl_tag"], IMPL_HOME_TAG)
        self.assertTrue(parsed["council_impl_commit"],
                        "council_impl_commit must be non-empty")
        self.assertTrue(parsed["council_impl_tree_sha256"],
                        "council_impl_tree_sha256 must be non-empty")
        self.assertEqual(parsed["council_impl_skill_implementation"],
                         IMPL_SKILL_IMPL_VERSION)
        self.assertEqual(parsed["council_impl_skill_decomposition"],
                         IMPL_SKILL_DEC_VERSION)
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
        self.assertEqual(first["council_docs_docassist_wheel_sha256"],
                         parsed["council_docs_docassist_wheel_sha256"])
        # NO archive produced by re-lock
        self.assertFalse(
            os.path.isdir(os.path.join(self.repo, "dist", "out")),
            "--relock must NOT produce an archive (no dist/out/)")


# ---------------------------------------------------------------------------
# Test 8: deterministic tree digest across builds
# ---------------------------------------------------------------------------
class TestDeterministicWheelRebuild(_FixtureMixin):
    """A single relock lock verifies against TWO independent builds: the
    offline wheel rebuild is deterministic (SOURCE_DATE_EPOCH-pinned)."""

    def test_deterministic_wheel_rebuild(self):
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
                self.assertEqual(names, [lock["council_docs_docassist_wheel"]])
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
    """A nonexistent component repo aborts the build before anything else."""

    def test_docshome_repo_missing_fatal(self):
        self.relock_lock()
        self.env["COUNCIL_DOCS_REPO"] = "/nonexistent/council-docs"
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "missing council-docs repo must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("/nonexistent/council-docs", out)

    def test_implhome_repo_missing_fatal(self):
        self.relock_lock()
        self.env["COUNCIL_IMPL_REPO"] = "/nonexistent/council-impl"
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0,
                            "missing council-impl repo must abort the build")
        out = result.stdout + result.stderr
        self.assertIn("FATAL", out)
        self.assertIn("/nonexistent/council-impl", out)


if __name__ == "__main__":
    unittest.main()