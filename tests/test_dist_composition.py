#!/usr/bin/env python3
"""test_dist_composition.py — self-contained unittests for Council distribution scripts.

Validates the Variant-B distribution composition: build.sh content set,
bytecode exclusion, dirty-tree guard, install.sh precheck + verification,
update.sh orphan-removal, and the dry-run test expectations.

Run from repo root:
    python3 -m unittest tests.test_dist_composition -v
"""

import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import unittest

try:
    from tests.support import BASH, require_bash, bash_path, write_lf
except ImportError:
    from support import BASH, require_bash, bash_path, write_lf


def setUpModule():
    require_bash()

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(REPO, "dist")

BUILD_SH = os.path.join(DIST, "build.sh")
INSTALL_SH = os.path.join(DIST, "install.sh")
UPDATE_SH = os.path.join(DIST, "update.sh")

# Source directories a real build reads.  The dev workspace (council-dev) has
# no fallback/ by design (AGENTS.md §1.8), so full-build tests skip there;
# representative validation runs against a synthetic staging tree instead
# (consensus sess-dist-spec-guide-migration C-4).
REQUIRED_SOURCE_DIRS = (
    "fallback",
    os.path.join("docs", "spec", "protocol-core"),
    os.path.join("docs", "spec", "glossary"),
    os.path.join("docs", "spec", "operator-communication"),
    os.path.join("docs", "spec", "project-boundaries"),
    os.path.join("docs", "spec", "council-workspace"),
)


def _missing_source_dirs():
    """Source paths absent from this checkout (dev workspace → fallback/)."""
    return [d for d in REQUIRED_SOURCE_DIRS
            if not os.path.isdir(os.path.join(REPO, d))]


def _run(cmd, **kw):
    """Run a command and return CompletedProcess."""
    return subprocess.run(
        cmd, capture_output=True, text=True, cwd=kw.pop("cwd", REPO), **kw
    )


def _clean_env():
    """Return env without COUNCIL_ALLOW_DIRTY so guards fire."""
    env = os.environ.copy()
    env.pop("COUNCIL_ALLOW_DIRTY", None)
    return env


# ---------------------------------------------------------------------------
# Helper: build a full distribution archive and return its path
# ---------------------------------------------------------------------------
class BuildHelper(unittest.TestCase):
    """Utilities for building distribution archives in temp dirs."""

    @classmethod
    def _guard_real_build(cls):
        """Skip heavy build tests in the dev workspace (C-4).

        The council-dev workspace has no fallback/ by design (AGENTS.md §1.8),
        so build.sh against it produces an incomplete archive.  Representative
        validation from dev goes through the synthetic staging tree below;
        full coverage runs in CI on the operational master workspace.
        """
        missing = _missing_source_dirs()
        if missing:
            raise unittest.SkipTest(
                "dev workspace: no fallback/ (missing: %s)" % ", ".join(missing))

    def build_archive(self, version, allow_dirty=True):
        """Run build.sh and return (archive_path, build_stdout).
        allow_dirty=True (default): sets COUNCIL_ALLOW_DIRTY=1.
        allow_dirty=False: leaves env clean → dirty tree → build fails.
        """
        self._guard_real_build()
        env = os.environ.copy()
        if allow_dirty:
            env["COUNCIL_ALLOW_DIRTY"] = "1"
        result = _run([BASH, BUILD_SH, version], env=env)
        archive = os.path.join(DIST, "out", f"council-dist-{version}.tar.gz")
        self.assertTrue(
            os.path.isfile(archive),
            f"build.sh did not produce {archive}: {result.stderr}",
        )
        return archive, result.stdout


# ---------------------------------------------------------------------------
# Test 1: Dirty-tree guard
# ---------------------------------------------------------------------------
class TestDirtyTreeGuard(BuildHelper):
    """build.sh refuses to build a dirty checkout (unless overridden)."""

    def test_dirty_guard_refuses(self):
        """The build.sh source must contain dirty-tree guard logic."""
        with open(BUILD_SH) as f:
            content = f.read()
        self.assertIn(
            "dirty", content.lower(),
            "build.sh must contain dirty-tree guard",
        )
        self.assertIn(
            "FATAL", content,
            "build.sh must mention FATAL for dirty-tree",
        )
        self.assertIn(
            "COUNCIL_ALLOW_DIRTY", content,
            "build.sh must support COUNCIL_ALLOW_DIRTY override",
        )

    def test_dirty_guard_scratch_repo(self):
        """In a scratch repo that's clean, build succeeds. After modifying
        dist/build.sh uncommitted, build fails. COUNCIL_ALLOW_DIRTY=1 overrides."""
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = os.path.join(tmpdir, "council")
            dist_dir = os.path.join(repo, "dist")

            os.makedirs(os.path.join(repo, "tools"))
            with open(os.path.join(repo, "tools", "check_protocol.py"), "w") as f:
                f.write("# check_all\n")
            os.makedirs(os.path.join(repo, ".agents", "skills"))
            os.makedirs(os.path.join(repo, ".opencode", "agents"))
            for d in [
                "docs/en/documentation-rules", "docs/en/documenter-service",
                "docs/en/translation-project", "docs/en/protocol-core",
                "docs/en/glossary", "docs/en/archive", "fallback", "defaults",
            ]:
                os.makedirs(os.path.join(repo, d), exist_ok=True)
            for fpath in [
                "docs/en/documentation-rules/index.md",
                "docs/en/documenter-service/index.md",
                "docs/en/documenter-service/impl-guide.md",
                "docs/en/translation-project/contract.md",
                "docs/en/protocol-core/index.md",
                "docs/en/glossary/index.md",
                "docs/en/archive/index.md",
                "fallback/index.md",
                "defaults/translation.lock",
            ]:
                with open(os.path.join(repo, fpath), "w") as f:
                    f.write("# test\n")
            with open(os.path.join(repo, "AGENTS.md"), "w") as f:
                f.write("# AGENTS.md\n")

            # Write a minimal build.sh with dirty-tree guard
            os.makedirs(dist_dir)
            build_sh_lines = [
                '#!/usr/bin/env bash',
                'set -euo pipefail',
                'SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"',
                'ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"',
                'VERSION="${1:-}"',
                'OUT_DIR="$SCRIPT_DIR/out"',
                'DIST_NAME="council-dist"',
                'ARCHIVE="$DIST_NAME-$VERSION.tar.gz"',
                '',
                '# Dirty-tree guard',
                'if [[ "${COUNCIL_ALLOW_DIRTY:-0}" != "1" ]]; then',
                '  DIRTY=0',
                '  if ! git -C "$ROOT_DIR" diff --quiet HEAD -- dist/; then',
                '    echo "FATAL: Uncommitted changes in dist/"',
                '    DIRTY=1',
                '  fi',
                '  if ! git -C "$ROOT_DIR" diff --cached --quiet HEAD -- dist/; then',
                '    echo "FATAL: Staged changes in dist/"',
                '    DIRTY=1',
                '  fi',
                '  UNTRACKED=$(git -C "$ROOT_DIR" ls-files --others --exclude-standard dist/ 2>/dev/null || true)',
                '  if [[ -n "$UNTRACKED" ]]; then',
                '    echo "FATAL: Untracked files in dist/"',
                '    DIRTY=1',
                '  fi',
                '  if [[ "$DIRTY" -eq 1 ]]; then',
                '    echo "HINT: Set COUNCIL_ALLOW_DIRTY=1 to bypass"',
                '    exit 1',
                '  fi',
                'else',
                '  echo "WARNING: COUNCIL_ALLOW_DIRTY=1 — building despite dirty tree."',
                'fi',
                '',
                'mkdir -p "$OUT_DIR/$DIST_NAME/core"',
                'echo "$VERSION" > "$OUT_DIR/$DIST_NAME/core/version.txt"',
                'cd "$OUT_DIR/$DIST_NAME/core"',
                "find . -type f | sed 's|^\\./||' > \"../core-manifest.txt\"",
                'cd "$ROOT_DIR"',
                'cd "$OUT_DIR"',
                'tar czf "$ARCHIVE" "$DIST_NAME"',
                'echo "Built: $OUT_DIR/$ARCHIVE"',
            ]
            with open(os.path.join(dist_dir, "build.sh"), "w") as f:
                f.write("\n".join(build_sh_lines) + "\n")
            os.chmod(os.path.join(dist_dir, "build.sh"), 0o755)

            # Init git, commit everything
            _run(["git", "init"], cwd=repo)
            _run(["git", "config", "user.email", "test@test.com"], cwd=repo)
            _run(["git", "config", "user.name", "test"], cwd=repo)
            _run(["git", "add", "."], cwd=repo)
            _run(["git", "commit", "-m", "init"], cwd=repo)

            # --- Clean build should succeed ---
            build_env = _clean_env()
            result = _run([BASH, "dist/build.sh", "scratch-clean"], env=build_env, cwd=repo)
            archive = os.path.join(dist_dir, "out", "council-dist-scratch-clean.tar.gz")
            self.assertTrue(
                os.path.isfile(archive),
                f"Clean scratch build failed: {result.stderr}",
            )

            # --- Modify dist/build.sh uncommitted → build must fail ---
            with open(os.path.join(dist_dir, "build.sh"), "a") as f:
                f.write("\n# dirty\n")

            result = _run([BASH, "dist/build.sh", "scratch-dirty"], env=build_env, cwd=repo)
            self.assertNotEqual(
                result.returncode, 0,
                "build.sh must fail with dirty dist/",
            )
            self.assertIn(
                "FATAL", result.stdout,
                "build.sh must print FATAL for dirty tree",
            )

            # --- Override must succeed ---
            override_env = os.environ.copy()
            override_env["COUNCIL_ALLOW_DIRTY"] = "1"
            result2 = _run([BASH, "dist/build.sh", "scratch-override"], env=override_env, cwd=repo)
            archive2 = os.path.join(dist_dir, "out", "council-dist-scratch-override.tar.gz")
            self.assertTrue(
                os.path.isfile(archive2),
                f"COUNCIL_ALLOW_DIRTY=1 build should succeed: {result2.stderr}",
            )


# ---------------------------------------------------------------------------
# Test 2: Bytecode exclusion
# ---------------------------------------------------------------------------
class TestBytecodeExclusion(BuildHelper):
    """No __pycache__ or *.pyc files should be in the archive."""

    def test_no_pycache_in_archive(self):
        archive, _ = self.build_archive("no-pycache-test")
        with tarfile.open(archive, "r:gz") as tf:
            names = tf.getnames()
        pycache = [n for n in names if "__pycache__" in n]
        self.assertEqual(pycache, [], f"Found __pycache__ entries: {pycache}")
        pyc_files = [n for n in names if n.endswith(".pyc")]
        self.assertEqual(pyc_files, [], f"Found .pyc entries: {pyc_files}")

    def test_no_pycache_in_manifest(self):
        archive, _ = self.build_archive("manifest-no-pycache-test")
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)
            manifest_path = os.path.join(tmpdir, "council-dist", "core-manifest.txt")
            with open(manifest_path) as f:
                entries = f.read().strip().split("\n")
            pycache = [e for e in entries if "__pycache__" in e or e.endswith(".pyc")]
            self.assertEqual(pycache, [], f"Manifest lists pycache: {pycache}")
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 3: Content set — core (Variant B)
# ---------------------------------------------------------------------------
class TestContentSetCore(BuildHelper):
    """The core manifest lists the correct files per Variant B.

    Per .council/ layout (AC-1): all manifest entries carry .council/ prefix.
    """

    @classmethod
    def setUpClass(cls):
        missing = _missing_source_dirs()
        if missing:
            raise unittest.SkipTest(
                "dev workspace: no fallback/ (missing: %s)" % ", ".join(missing))
        cls.archive_path = None
        env = os.environ.copy()
        env["COUNCIL_ALLOW_DIRTY"] = "1"
        result = _run([BASH, BUILD_SH, "composition-test"], env=env)
        cls.archive_path = os.path.join(DIST, "out", "council-dist-composition-test.tar.gz")
        cls.assertTrue(
            os.path.isfile(cls.archive_path),
            f"build.sh did not produce {cls.archive_path}: {result.stderr}",
        )

    def test_archive_core_contents(self):
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(self.archive_path, "r:gz") as tf:
                tf.extractall(tmpdir)
            manifest_path = os.path.join(tmpdir, "council-dist", "core-manifest.txt")
            with open(manifest_path) as f:
                entries = sorted(f.read().strip().split("\n"))

            # Must contain tools (under .council/ prefix)
            self.assertTrue(any(".council/tools/" in e for e in entries))

            # Spec+Guide (C-1): shipped framework corpus is docs/spec/
            for doc_id in ("documentation-rules", "documenter-service",
                           "protocol-core", "glossary"):
                self.assertTrue(
                    any(f".council/docs/spec/{doc_id}/" in e for e in entries),
                    f".council/docs/spec/{doc_id}/ must be in core manifest",
                )

            # C-3: translation machinery is NOT shipped
            self.assertFalse(
                any(".council/defaults/translation.lock" in e for e in entries),
                "defaults/translation.lock must NOT be in core manifest (C-3)",
            )
            self.assertFalse(
                any(".council/vendor/" in e for e in entries),
                "vendor/ must NOT be in core manifest (C-3)",
            )

            # defaults/policy.yaml must NOT be present (with .council/ prefix check)
            self.assertFalse(
                any(".council/defaults/policy.yaml" in e for e in entries),
                "defaults/policy.yaml must NOT be in core manifest",
            )

            # docs/spec/archive/index.md must be present (exactly 1 archive doc,
            # with .council/ prefix)
            self.assertTrue(
                any(".council/docs/spec/archive/index.md" in e for e in entries),
                "docs/spec/archive/index.md must be in core manifest",
            )

            # No other archive files (only .council/ entries in core manifest)
            archive_entries = [e for e in entries if ".council/docs/spec/archive/" in e]
            self.assertEqual(
                archive_entries, [".council/docs/spec/archive/index.md"],
                f"Archive subtree must have only index.md, got: {archive_entries}",
            )

            # NO docs/ru or legacy docs/en entries (in manifest)
            ru_entries = [e for e in entries if ".council/docs/ru/" in e]
            self.assertEqual(ru_entries, [], f"docs/ru entries found: {ru_entries}")
            en_entries = [e for e in entries if ".council/docs/en/" in e]
            self.assertEqual(en_entries, [], f"docs/en entries found: {en_entries}")

            # Check fallback (with .council/ prefix)
            self.assertTrue(
                any(".council/fallback/index.md" in e for e in entries),
                "fallback/index.md must be in core",
            )

            # Templates must NOT be in core manifest (they install to host root)
            self.assertFalse(
                any(e.startswith("templates/") for e in entries),
                "templates/ must not appear in core manifest",
            )

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 4: Content set — templates (Variant B)
# ---------------------------------------------------------------------------
class TestContentSetTemplates(BuildHelper):
    """The templates shipped match Variant B exactly."""

    def test_template_contents(self):
        archive, _ = self.build_archive("template-test")
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)

            tpl = os.path.join(tmpdir, "council-dist", "templates")

            # Must have: docs/spec/project-concept/
            self.assertTrue(
                os.path.isdir(os.path.join(tpl, "docs", "spec", "project-concept")),
                "project-concept template must exist",
            )

            # Must have: CHANGELOGS/project-concept.changes.md
            self.assertTrue(
                os.path.isfile(os.path.join(tpl, "CHANGELOGS", "project-concept.changes.md")),
                "project-concept.changes.md template must exist",
            )

            # Must have: AGENTS.md.template
            self.assertTrue(
                os.path.isfile(os.path.join(tpl, "AGENTS.md.template")),
                "AGENTS.md.template must exist",
            )

            # Template project-concept must be a NEUTRAL stub (consensus
            # sess-dist-isolated-install-2026-11-22 follow-up): the host is the
            # operator's project, not Council. It must carry the project-name
            # placeholder and TODO markers, and must NOT carry Council's own
            # concept text or council CHANGELOG history.
            with open(
                os.path.join(tpl, "docs", "spec", "project-concept", "index.md")
            ) as f:
                stub = f.read()
            self.assertIn(
                "{{PROJECT_NAME}}", stub,
                "template project-concept must carry {{PROJECT_NAME}} placeholder",
            )
            self.assertIn(
                "TODO", stub,
                "template project-concept must carry TODO markers for the operator",
            )
            self.assertNotIn(
                "collaborative decision-making", stub,
                "template project-concept must NOT ship Council's own concept text",
            )
            with open(
                os.path.join(tpl, "CHANGELOGS", "project-concept.changes.md")
            ) as f:
                seed_cl = f.read()
            self.assertNotIn(
                "CHANGES v0.3", seed_cl,
                "seed changelog must NOT carry council's project-concept history",
            )

            # Must NOT have: v0.x docs that are purged
            for purge_path in [
                "docs/spec/execution-runtime",
                "docs/spec/operator-ingress",
                "docs/spec/planned-architecture",
                "docs/spec/project-reference",
                "docs/spec/scenario",
                "docs/spec/selector",
                "docs/spec/service-contract",
                "docs/spec/archive",
            ]:
                self.assertFalse(
                    os.path.exists(os.path.join(tpl, purge_path)),
                    f"{purge_path} must NOT be in templates",
                )

            # No bulk CHANGELOGS (only project-concept.changes.md)
            cl = os.path.join(tpl, "CHANGELOGS")
            self.assertTrue(os.path.isdir(cl), "CHANGELOGS dir must exist in templates")
            cl_files = [f for f in os.listdir(cl) if f.endswith(".changes.md")]
            self.assertEqual(
                cl_files, ["project-concept.changes.md"],
                f"Only project-concept.changes.md should be in CHANGELOGS, got: {cl_files}",
            )

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 5: Host installation — no docs/ru, guard exists, templates purge
# ---------------------------------------------------------------------------
class TestHostInstall(BuildHelper):
    """After install.sh on a clean host, the expected files/directories exist or don't.

    Per .council/ layout (AC-2):
    - Framework files under <host>/.council/
    - Host-owned templates at host root
    - No core docs at host root (only project-concept)
    - No docs/ru anywhere
    """

    def test_host_no_ru(self):
        archive, _ = self.build_archive("host-test")
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)

            host = os.path.join(tmpdir, "host")
            os.makedirs(host)
            # Run install
            dist_dir = os.path.join(tmpdir, "council-dist")
            result = _run(
                [BASH, "install.sh", "--target", host, "--mode", "init",
                 "--project-name", "testhost"],
                cwd=dist_dir,
            )
            self.assertEqual(result.returncode, 0, f"install.sh failed: {result.stderr}")

            # No docs/ru anywhere on host
            self.assertFalse(
                os.path.isdir(os.path.join(host, "docs", "ru")),
                "docs/ru must NOT exist on host",
            )

            # Core docs are under .council/ — NOT at host root docs/
            core_doc_dirs = [
                "documentation-rules",
                "glossary",
                "protocol-core",
                "documenter-service",
            ]
            host_docs_spec = os.path.join(host, "docs", "spec")
            for d in core_doc_dirs:
                self.assertFalse(
                    os.path.isdir(os.path.join(host_docs_spec, d)),
                    f"host root must NOT contain core docs/ ({d}/)",
                )

            # Framework files under .council/
            self.assertTrue(
                os.path.isfile(os.path.join(host, ".council", "tools", "check_protocol.py")),
                ".council/tools/check_protocol.py must exist on host",
            )
            self.assertTrue(
                os.path.isfile(os.path.join(host, ".council", "update.sh")),
                ".council/update.sh must exist on host",
            )

            # Spec+Guide (C-1): corpus under .council/docs/spec/; C-3: no
            # translation lock, no vendor, no legacy docs/en on the host
            self.assertTrue(
                os.path.isdir(os.path.join(host, ".council", "docs", "spec")),
                ".council/docs/spec/ must exist on host",
            )
            self.assertFalse(
                os.path.isfile(os.path.join(host, ".council", "defaults", "translation.lock")),
                ".council/defaults/translation.lock must NOT exist on host (C-3)",
            )
            self.assertFalse(
                os.path.isdir(os.path.join(host, ".council", "vendor")),
                ".council/vendor/ must NOT exist on host (C-3)",
            )
            self.assertFalse(
                os.path.isdir(os.path.join(host, ".council", "docs", "en")),
                ".council/docs/en/ must NOT exist on host (Spec+Guide)",
            )

            # defaults/policy.yaml absent from .council/
            self.assertFalse(
                os.path.isfile(os.path.join(host, ".council", "defaults", "policy.yaml")),
                ".council/defaults/policy.yaml must NOT exist on host",
            )

            # Host-owned templates at host root
            self.assertTrue(
                os.path.isfile(os.path.join(host, "AGENTS.md")),
                "AGENTS.md (host template) must exist at host root",
            )
            self.assertTrue(
                os.path.isfile(os.path.join(host, "docs", "spec", "project-concept", "index.md")),
                "docs/spec/project-concept/index.md (host template) must exist at host root",
            )
            self.assertTrue(
                os.path.isfile(os.path.join(host, "CHANGELOGS", "project-concept.changes.md")),
                "CHANGELOGS/project-concept.changes.md (host template) must exist at host root",
            )

            # Templates purge
            self.assertFalse(
                os.path.isdir(os.path.join(host, "templates", "docs", "spec", "operator-ingress")),
                "operator-ingress must NOT be in templates on host",
            )
            self.assertFalse(
                os.path.isdir(os.path.join(host, "templates", "docs", "spec", "service-contract")),
                "service-contract must NOT be in templates on host",
            )

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 6: retired translation sanitizers — corpus carries no translation tokens
# ---------------------------------------------------------------------------
class TestTranslationArtifactsAbsent(BuildHelper):
    """Spec+Guide (C-3): the shipped corpus contains no has_translation: lines
    and no concrete docs/ru/...md path tokens, which is the precondition for
    having removed the build.sh sanitizers.  Guards against a spec silently
    reintroducing them (the sanitizer deletion would then be a defect)."""

    def test_no_translation_tokens(self):
        archive, _ = self.build_archive("no-translation-test")
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)

            core = os.path.join(tmpdir, "council-dist", "core")
            tpl = os.path.join(tmpdir, "council-dist", "templates")
            all_md = []
            for base in (core, tpl):
                for root, _dirs, files in os.walk(base):
                    all_md += [os.path.join(root, fn) for fn in files
                               if fn.endswith(".md")]
            self.assertTrue(all_md, "shipped corpus must contain .md files")

            flagged_ht, flagged_ru = [], []
            for fpath in all_md:
                with open(fpath) as f:
                    for i, line in enumerate(f, 1):
                        if line.startswith("has_translation:"):
                            flagged_ht.append(f"{os.path.relpath(fpath, tmpdir)}:{i}")
                        if re.search(r"docs/ru/[^ ]+\.md", line) and "<" not in line:
                            flagged_ru.append(f"{os.path.relpath(fpath, tmpdir)}:{i}")

            self.assertEqual(flagged_ht, [],
                             f"has_translation: lines found: {flagged_ht[:10]}")
            self.assertEqual(flagged_ru, [],
                             f"concrete docs/ru/ paths found: {flagged_ru[:10]}")

            # Manifest: exactly 1 archive doc, and no vendor/translation.lock
            manifest_path = os.path.join(tmpdir, "council-dist", "core-manifest.txt")
            with open(manifest_path) as f:
                content = f.read()
            self.assertNotIn("has_translation", content)
            archive_entries = [l for l in content.strip().split("\n")
                               if ".council/docs/spec/archive/" in l]
            self.assertEqual(
                archive_entries, [".council/docs/spec/archive/index.md"],
            )
            self.assertNotIn("vendor/", content)
            self.assertNotIn("translation.lock", content)

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 7: build.sh translation-machinery removal (C-3)
# ---------------------------------------------------------------------------
class TestSanitizersRemoved(unittest.TestCase):
    """C-3: vendor/, defaults/translation.lock and the has_translation:
    sanitizer are gone from build.sh.  The docs/ru/ body sanitizer is RETAINED
    (C-3 conditional: the shipped seed CHANGELOGS still carry concrete
    docs/ru/...md history tokens — convert, don't delete)."""

    def test_sanitizer_blocks_gone(self):
        with open(BUILD_SH) as f:
            content = f.read()
        self.assertNotIn(
            "/^has_translation:/d", content,
            "build.sh must not retain the has_translation: sed sanitizer")
        self.assertNotIn('copy_core "vendor"', content,
                         "build.sh must not copy vendor/")
        self.assertNotIn(
            'defaults/translation.lock"', content,
            "build.sh must not copy defaults/translation.lock")
        self.assertNotIn("techdoc-translator", content,
                         "build.sh must not reference the retired translator")
        # docs/ru sanitizer retained per the C-3 conditional
        self.assertIn("sanitize_ru_refs", content,
                      "docs/ru sanitizer must be retained (C-3 conditional)")
        # (c) transform survives under the Spec+Guide path
        self.assertIn("core/docs/spec/documentation-rules/index.md", content,
                      "service-contract cross-ref transform must survive")


# ---------------------------------------------------------------------------
# Test 7b: docs/ru legacy path references in shipped corpus carry placeholders
# ---------------------------------------------------------------------------
class TestRUPathSanitization(BuildHelper):
    """docs/ru/<id>/...md body references (if any survive in specs as retired
    prose) must never appear in concrete form in the shipped corpus."""

    def test_ru_paths_replaced(self):
        archive, _ = self.build_archive("ru-san-test")
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)

            core = os.path.join(tmpdir, "council-dist", "core")
            tpl = os.path.join(tmpdir, "council-dist", "templates")

            # Walk all .md files and check no concrete docs/ru/...md references
            all_files = []
            for root, dirs, files in os.walk(core):
                for fn in files:
                    if fn.endswith(".md"):
                        all_files.append(os.path.join(root, fn))
            for root, dirs, files in os.walk(tpl):
                for fn in files:
                    if fn.endswith(".md"):
                        all_files.append(os.path.join(root, fn))

            import re
            link_re = re.compile(
                r"(?<![\w/.-])(docs/(?:spec|ru)/[\w./-]+\.md)(?![\w-])"
            )

            flagged = []
            for fpath in all_files:
                with open(fpath) as f:
                    for i, line in enumerate(f, 1):
                        for m in link_re.finditer(line):
                            token = m.group(0)
                            if "/ru/" in token:
                                # Must be a placeholder with angle brackets
                                if "<" not in token:
                                    flagged.append(
                                        f"{os.path.relpath(fpath, REPO)}:{i}: {token}"
                                    )

            self.assertEqual(
                flagged, [],
                f"Concrete docs/ru/ paths found in body text: {flagged[:10]}",
            )

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 8: install.sh — core/ missing → FATAL + no "installed successfully"
# ---------------------------------------------------------------------------
class TestInstallFatalPrecheck(BuildHelper):
    """install.sh refuses to install when core/ is missing."""

    def test_install_core_missing(self):
        archive, _ = self.build_archive("install-precheck-test")
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)

            dist_dir = os.path.join(tmpdir, "council-dist")
            # Remove core/ to simulate broken distribution
            shutil.rmtree(os.path.join(dist_dir, "core"))

            host = os.path.join(tmpdir, "host")
            os.makedirs(host)
            result = _run(
                [BASH, "install.sh", "--target", host, "--mode", "init",
                 "--project-name", "testhost"],
                cwd=dist_dir,
            )

            self.assertNotEqual(
                result.returncode, 0,
                "install.sh must fail when core/ is missing",
            )
            self.assertNotIn(
                "installed successfully", result.stdout.lower(),
                "install.sh must NOT print 'installed successfully' when core/ is missing",
            )

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 9: install.sh — host verification after clean install
# ---------------------------------------------------------------------------
class TestInstallVerification(BuildHelper):
    """After install.sh succeeds, all required files must exist on the host.

    Per .council/ layout (AC-2):
    - Framework files install under <host>/.council/
    - Host-owned templates (project-concept, AGENTS.md, CHANGELOGS) stay at host root
    """

    def test_install_verification(self):
        archive, _ = self.build_archive("verify-test")
        tmpdir = tempfile.mkdtemp()
        try:
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)

            host = os.path.join(tmpdir, "host")
            os.makedirs(host)
            dist_dir = os.path.join(tmpdir, "council-dist")
            result = _run(
                [BASH, "install.sh", "--target", host, "--mode", "init",
                 "--project-name", "testhost", "--skip-deps-check"],
                cwd=dist_dir,
            )
            self.assertEqual(
                result.returncode, 0, f"install.sh failed: {result.stderr}"
            )

            # Framework files under .council/
            required_files = [
                ".council/tools/check_protocol.py",
                ".council/update.sh",
                ".council/fallback/index.md",
                ".council/docs/spec/documentation-rules/index.md",
            ]
            for rel in required_files:
                fpath = os.path.join(host, rel)
                self.assertTrue(
                    os.path.isfile(fpath), f"Missing after install: {rel}"
                )

            # Host-owned templates at host root (not under .council/)
            host_templates = [
                "AGENTS.md",
                "CHANGELOGS/project-concept.changes.md",
                "docs/spec/project-concept/index.md",
            ]
            for rel in host_templates:
                fpath = os.path.join(host, rel)
                self.assertTrue(
                    os.path.isfile(fpath), f"Host template missing: {rel}"
                )

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 10: update.sh UNION-based orphan removal (MF-3 regression test)
# ---------------------------------------------------------------------------
class TestUpdateOrphanRemoval(unittest.TestCase):
    """update.sh must remove files listed in old manifest but absent from
    the new archive's manifest (UNION-based orphan removal, MF-3).

    This test builds a minimal fake archive containing only the updated
    files plus a manifest listing only those files — a file present in the
    old host manifest but NOT in the new manifest must be [removed]'d.
    """

    def test_orphan_removal_with_manifest(self):
        # 1. Set up a fake host project
        tmpdir = tempfile.mkdtemp()
        try:
            host = os.path.join(tmpdir, "host")
            os.makedirs(host)

            # .council/
            os.makedirs(os.path.join(host, ".council"))
            write_lf(os.path.join(host, ".council", "version.lock"), "v1.0.0\n")
            write_lf(os.path.join(host, ".council", "core-manifest.txt"),
                     "tools/keep.txt\ntools/orphan.txt\n")
            # Copy update.sh into .council/ (as install.sh would)
            shutil.copy2(UPDATE_SH, os.path.join(host, ".council", "update.sh"))
            os.chmod(os.path.join(host, ".council", "update.sh"), 0o755)

            # Host files
            os.makedirs(os.path.join(host, "tools"))
            with open(os.path.join(host, "tools", "keep.txt"), "w") as f:
                f.write("OLD KEEP\n")
            with open(os.path.join(host, "tools", "orphan.txt"), "w") as f:
                f.write("ORPHAN\n")

            # .agents/ (required so update.sh doesn't fail on checks)
            os.makedirs(os.path.join(host, ".agents", "skills"))

            # 2. Build a minimal fake archive (no SHA256SUMS → use --force)
            archive_dir = tempfile.mkdtemp()
            arch_content = os.path.join(archive_dir, "council-dist")
            os.makedirs(os.path.join(arch_content, "core", "tools"))
            write_lf(os.path.join(arch_content, "core", "tools", "keep.txt"),
                     "NEW KEEP\n")
            write_lf(os.path.join(arch_content, "core-manifest.txt"),
                     "tools/keep.txt\n")
            write_lf(os.path.join(arch_content, "version.txt"), "v2.0.0\n")

            # Copy update.sh into the archive so update.sh updates itself
            shutil.copy2(UPDATE_SH, os.path.join(arch_content, "update.sh"))

            archive_path = os.path.join(archive_dir, "council-dist-test.tar.gz")
            with tarfile.open(archive_path, "w:gz") as tf:
                tf.add(arch_content, arcname="council-dist")

            # 3. Run update.sh --force from the host
            result = _run(
                [BASH, ".council/update.sh", bash_path(archive_path), "--force"],
                cwd=host,
            )

            self.assertEqual(
                result.returncode, 0,
                f"update.sh failed (exit {result.returncode}):\n"
                f"stdout: {result.stdout[:2000]}\n"
                f"stderr: {result.stderr[:2000]}",
            )

            # 4. Verify [removed] reported
            self.assertIn(
                "[removed] tools/orphan.txt", result.stdout,
                "update.sh must report [removed] for the orphaned file",
            )

            # 5. Verify orphan.txt is deleted
            self.assertFalse(
                os.path.isfile(os.path.join(host, "tools", "orphan.txt")),
                "tools/orphan.txt must be deleted after update",
            )

            # 6. Verify keep.txt was updated
            with open(os.path.join(host, "tools", "keep.txt")) as f:
                self.assertEqual(f.read().strip(), "NEW KEEP", "tools/keep.txt must be updated")

            # 7. Verify version.lock updated
            with open(os.path.join(host, ".council", "version.lock")) as f:
                self.assertEqual(f.read().strip(), "v2.0.0")

            # 8. Verify orphan.txt preserved in backup
            backup_dirs = [
                d for d in os.listdir(os.path.join(host, ".council"))
                if d.startswith("backup-")
            ]
            self.assertTrue(len(backup_dirs) >= 1, "backup dir must exist")
            backup_path = os.path.join(host, ".council", backup_dirs[0])
            self.assertTrue(
                os.path.isfile(os.path.join(backup_path, "tools", "orphan.txt")),
                f"orphan.txt must exist in backup {backup_dirs[0]}",
            )
            with open(os.path.join(backup_path, "tools", "orphan.txt")) as f:
                self.assertEqual(f.read().strip(), "ORPHAN", "backup must contain original orphan content")

            # 9. Verify new core-manifest.txt updated
            with open(os.path.join(host, ".council", "core-manifest.txt")) as f:
                entries = [l.strip() for l in f if l.strip()]
            self.assertEqual(entries, ["tools/keep.txt"])

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 10b: Spec+Guide transition notices in update.sh (C-3 host transition)
# ---------------------------------------------------------------------------
class TestUpdateTransitionNotices(unittest.TestCase):
    """update.sh prints the (a) credential advisory when removing files under
    .council/vendor/techdoc-translator/ and the (b) [action required] banner
    when the old manifest carried docs/en/ paths the new release drops."""

    def _make_host_and_update(self, old_manifest_lines, new_manifest_lines):
        tmpdir = tempfile.mkdtemp()
        try:
            host = os.path.join(tmpdir, "host")
            os.makedirs(os.path.join(host, ".council"))
            write_lf(os.path.join(host, ".council", "version.lock"), "v1.0.0\n")
            write_lf(os.path.join(host, ".council", "core-manifest.txt"),
                     "".join(line + "\n" for line in old_manifest_lines))
            shutil.copy2(UPDATE_SH, os.path.join(host, ".council", "update.sh"))
            # Materialize old host files named by the old manifest
            for line in old_manifest_lines:
                rel = line[len(".council/"):]
                p = os.path.join(host, ".council", *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                write_lf(p, "OLD " + line + "\n")

            arch_dir = tempfile.mkdtemp()
            try:
                content = os.path.join(arch_dir, "council-dist")
                os.makedirs(os.path.join(content, "core"))
                for line in new_manifest_lines:
                    rel = line[len(".council/"):]
                    p = os.path.join(content, "core", *rel.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    write_lf(p, "NEW " + line + "\n")
                write_lf(os.path.join(content, "core-manifest.txt"),
                         "".join(line + "\n" for line in new_manifest_lines))
                write_lf(os.path.join(content, "version.txt"), "v2.0.0\n")
                shutil.copy2(UPDATE_SH, os.path.join(content, "update.sh"))
                archive = os.path.join(arch_dir, "council-dist-notices.tar.gz")
                with tarfile.open(archive, "w:gz") as tf:
                    tf.add(content, arcname="council-dist")

                result = _run([BASH, ".council/update.sh", bash_path(archive),
                               "--force"], cwd=host)
                return result, host
            finally:
                shutil.rmtree(arch_dir, ignore_errors=True)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    def test_credential_advisory_on_vendor_removal(self):
        result, _ = self._make_host_and_update(
            old_manifest_lines=[
                ".council/tools/keep.txt",
                ".council/vendor/techdoc-translator/.env",
            ],
            new_manifest_lines=[".council/tools/keep.txt"],
        )
        self.assertEqual(result.returncode, 0,
                         f"update.sh failed: {result.stderr[:1000]}")
        self.assertIn("techdoc-translator", result.stdout)
        self.assertIn("preserved", result.stdout.lower(),
                      "credential advisory must mention .env preserved in backup")

    def test_action_required_on_docs_en_drift(self):
        result, _ = self._make_host_and_update(
            old_manifest_lines=[
                ".council/tools/keep.txt",
                ".council/docs/en/glossary/index.md",
            ],
            new_manifest_lines=[
                ".council/tools/keep.txt",
                ".council/docs/spec/glossary/index.md",
            ],
        )
        self.assertEqual(result.returncode, 0,
                         f"update.sh failed: {result.stderr[:1000]}")
        self.assertIn("[action required]", result.stdout,
                      "docs/en drift must raise an [action required] notice")
        self.assertIn(".council/docs/en/glossary/index.md", result.stdout,
                      "notice must list the stale docs/en path")

    def test_no_notices_when_clean(self):
        result, _ = self._make_host_and_update(
            old_manifest_lines=[".council/tools/keep.txt"],
            new_manifest_lines=[".council/tools/keep.txt"],
        )
        self.assertEqual(result.returncode, 0,
                         f"update.sh failed: {result.stderr[:1000]}")
        self.assertNotIn("[action required]", result.stdout,
                         "no docs/en drift must print no notice")


# ---------------------------------------------------------------------------
# Test 10c: representative build from dev via synthetic staging tree (C-4)
# ---------------------------------------------------------------------------
class TestStagingRepresentativeBuild(unittest.TestCase):
    """Dev-workspace representative validation (D4): materialize a minimal
    staging tree (placeholder fallback/, real-shape docs/spec/, tools/,
    .agents/, AGENTS.md) in $TMPDIR, copy dist/ into it and run build.sh with
    COUNCIL_ALLOW_DIRTY=1 — build.sh derives ROOT_DIR from its own location,
    so the copied dist/ is self-contained.  This exercises the real build.sh
    composition logic despite the dev workspace lacking fallback/ (AGENTS.md
    §1.8)."""

    def test_staging_build_composition(self):
        staging = tempfile.mkdtemp()
        try:
            repo = os.path.join(staging, "council")
            os.makedirs(repo)
            # Synthetic sources
            for d in ("fallback",
                      "docs/spec/documentation-rules",
                      "docs/spec/documenter-service",
                      "docs/spec/protocol-core",
                      "docs/spec/glossary",
                      "docs/spec/archive",
                      "tools", ".agents/skills",
                      ".agents/skills/documentation",
                      ".opencode/agents"):
                os.makedirs(os.path.join(repo, d), exist_ok=True)
            for fpath in ("fallback/index.md",
                          "docs/spec/documentation-rules/index.md",
                          "docs/spec/documenter-service/index.md",
                          "docs/spec/protocol-core/index.md",
                          "docs/spec/glossary/index.md",
                          "docs/spec/archive/index.md",
                          "tools/check_protocol.py",
                          ".agents/skills/documentation/SKILL.md"):
                with open(os.path.join(repo, fpath), "w") as f:
                    f.write("# placeholder\n")
            with open(os.path.join(repo, "AGENTS.md"), "w") as f:
                f.write("# AGENTS\n")
            # Staged dist/ copy (self-contained: ROOT_DIR derives from it)
            shutil.copytree(DIST, os.path.join(repo, "dist"),
                            ignore=shutil.ignore_patterns("out", "__pycache__"))

            # Vendoring prerequisites (sess-v4-dist-channel; DR-AC8): the
            # docassist wheel is built offline from the council-docs fixture
            # tag — no separate docassist repo.  A relock-generated
            # bundle.lock is created below (uncommitted — COUNCIL_ALLOW_DIRTY
            # below already covers it).
            fixtures = tempfile.mkdtemp()
            # Document-home fixture (VA1): shipped subset paths must exist.
            cd_repo = os.path.join(fixtures, "council-docs")
            for rel in (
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
                "docs/spec/documentation-rules/index.md",
                "docs/spec/documenter-service/index.md",
                "docs/spec/documenter-service/impl-guide.md",
                "CHANGELOGS/documentation-rules.changes.md",
                "CHANGELOGS/documenter-service.changes.md",
                "CHANGELOGS/documenter-service-impl-guide.changes.md",
            ):
                p = os.path.join(cd_repo, *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    f.write("# placeholder\n")
            # DR-AC8: the docassist package ships inside the council-docs
            # fixture — build.sh rebuilds the wheel from the cd tag offline.
            with open(os.path.join(cd_repo, "pyproject.toml"), "w",
                      encoding="utf-8", newline="\n") as f:
                f.write('[build-system]\nrequires = ["setuptools>=61"]\n'
                        'build-backend = "setuptools.build_meta"\n\n'
                        '[project]\nname = "docassist"\nversion = "0.0.1"\n\n'
                        '[tool.setuptools]\npackages = ["docassist"]\n')
            os.makedirs(os.path.join(cd_repo, "docassist"), exist_ok=True)
            with open(os.path.join(cd_repo, "docassist", "__init__.py"), "w",
                      encoding="utf-8", newline="\n") as f:
                f.write('__version__ = "0.0.1"\n')
            # Implementation-home fixture (VB): shipped subset paths + the
            # SKILL.md metadata.version pins the lock records.
            ci_repo = os.path.join(fixtures, "council-impl")
            for rel, body in (
                (".agents/skills/implementation/SKILL.md",
                 '---\nname: implementation\nmetadata:\n  version: "1.13.0"\n---\n# placeholder\n'),
                (".agents/skills/implementation/helpers/path-gate.sh",
                 "#!/usr/bin/env bash\n"),
                (".agents/skills/decomposition/SKILL.md",
                 '---\nname: decomposition\nmetadata:\n  version: "1.8.0"\n---\n# placeholder\n'),
                (".agents/skills/decomposition/helpers/boundary_check.py",
                 "# placeholder\n"),
            ):
                p = os.path.join(ci_repo, *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(body)
            git_id = ["-c", "user.name=Fix", "-c", "user.email=fix@example"]
            for r_path, tag in ((cd_repo, "v0.1.0"), (ci_repo, "v0.1.0")):
                subprocess.run(["git", "-C", r_path] + git_id + ["init", "-q"],
                               check=True)
                subprocess.run(["git", "-C", r_path] + git_id + ["add", "-A"],
                               check=True)
                subprocess.run(["git", "-C", r_path] + git_id +
                               ["commit", "-q", "-m", "fixture"], check=True)
                subprocess.run(["git", "-C", r_path] + git_id +
                               ["tag", tag], check=True)
            relock_env = os.environ.copy()
            relock_env["COUNCIL_DOCS_REPO"] = cd_repo
            relock_env["COUNCIL_IMPL_REPO"] = ci_repo
            relock = _run([BASH, "dist/build.sh", "--relock"],
                          env=relock_env, cwd=repo)
            self.assertEqual(relock.returncode, 0,
                             f"relock failed: {relock.stderr[:1000]}")

            env = os.environ.copy()
            env["COUNCIL_DOCS_REPO"] = cd_repo
            env["COUNCIL_IMPL_REPO"] = ci_repo
            env["COUNCIL_ALLOW_DIRTY"] = "1"
            result = _run([BASH, "dist/build.sh", "staging-test"],
                          env=env, cwd=repo)
            self.assertEqual(result.returncode, 0,
                             f"staging build failed: {result.stderr[:2000]}")
            archive = os.path.join(repo, "dist", "out",
                                   "council-dist-staging-test.tar.gz")
            self.assertTrue(os.path.isfile(archive), "staging archive not built")

            extract = tempfile.mkdtemp()
            try:
                with tarfile.open(archive, "r:gz") as tf:
                    tf.extractall(extract)
                with open(os.path.join(extract, "council-dist",
                                       "core-manifest.txt")) as f:
                    entries = [l.strip() for l in f if l.strip()]
                # Spec+Guide composition holds under a complete source tree
                self.assertTrue(
                    any(e == ".council/docs/spec/documentation-rules/index.md"
                        for e in entries),
                    "docs/spec corpus must ship")
                self.assertTrue(
                    any(e == ".council/docs/spec/archive/index.md" for e in entries),
                    "archive guard must ship")
                self.assertTrue(
                    any(e == ".council/fallback/index.md" for e in entries),
                    "fallback must ship when present in the source tree")
                self.assertFalse(any(".council/docs/en/" in e for e in entries),
                                 "no legacy docs/en entries")
                self.assertFalse(any("vendor/" in e for e in entries),
                                 "no vendor entries")
                self.assertFalse(any("translation.lock" in e for e in entries),
                                 "no translation.lock entries")
                self.assertFalse(any(".council/docs/guide/" in e for e in entries),
                                 "no guides (Option X)")
            finally:
                shutil.rmtree(extract, ignore_errors=True)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
            shutil.rmtree(fixtures, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 11: check_protocol.py passes on fresh host (regression test)
# ---------------------------------------------------------------------------
class TestCheckAllOnHost(unittest.TestCase):
    """On a freshly installed host, check_protocol.py must exit 0 on the host corpus.

    Per .council/ layout: invoke with --root . (host root) and --core-root .council
    so it audits only the host's project-concept (clean) instead of the core corpus
    (which has unrelated low §-refs).
    """

    @unittest.skipUnless(
        subprocess.run(
            ["python3", "-c", "import yaml"], capture_output=True
        ).returncode == 0,
        "PyYAML not available — skipping",
    )
    def test_check_all_clean(self):
        missing = _missing_source_dirs()
        if missing:
            self.skipTest(
                "dev workspace: no fallback/ (missing: %s)" % ", ".join(missing))
        # Build and install
        tmpdir = tempfile.mkdtemp()
        try:
            env = os.environ.copy()
            env["COUNCIL_ALLOW_DIRTY"] = "1"
            result = _run([BASH, BUILD_SH, "checkall-test"], env=env)
            archive = os.path.join(DIST, "out", "council-dist-checkall-test.tar.gz")

            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(tmpdir)

            host = os.path.join(tmpdir, "host")
            os.makedirs(host)
            dist_dir = os.path.join(tmpdir, "council-dist")
            _run(
                [BASH, "install.sh", "--target", host, "--mode", "init",
                 "--project-name", "testhost"],
                cwd=dist_dir,
            )

            # AC-4: the installer itself must have generated the host manifest at root
            self.assertTrue(
                os.path.isfile(os.path.join(host, "docs-manifest.yaml")),
                "install.sh must generate host docs-manifest.yaml at host root (AC-4)",
            )
            self.assertTrue(
                os.path.isfile(os.path.join(host, ".council", "docs-manifest.yaml")),
                "install.sh must generate core manifest at .council/docs-manifest.yaml (AC-4)",
            )

            # On a fresh install, host has no root-level docs-manifest.yaml yet.
            # Generate it (real-world first step) so check_all can audit cleanly.
            _run(
                ["python3", ".council/tools/gen_manifest.py", "--root", ".", "--write"],
                cwd=host,
            )

            # Audit HOST corpus (not core) with --core-root resolving core docs
            result = _run(
                ["python3", ".council/tools/check_protocol.py", "--root", ".",
                 "--core-root", ".council"],
                cwd=host,
            )
            self.assertEqual(
                result.returncode, 0,
                f"check_protocol.py failed on host corpus (exit {result.returncode}):\n"
                f"{result.stderr[:2000]}",
            )
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
