"""Integration guard tests for Cycle 6 — Selector wrapper link switch.

These tests verify that the wrapper files (.agents/skills/selector/SKILL.md,
.roles/selector.md, .roles/selector_layer2.md) carry the correct canonical
CLI references, version bumps, honesty invariants, and that the kernel/tool
files are untouched by this cycle.

Acceptance criteria covered:
  AC-link     — every wrapper mentions tools/selector_query.py (and where
                applicable tools/selector_verify.py) — positive link presence.
  AC-context  — in SKILL.md the layer2_adapter mention in Invocation-mode
                bullet co-occurs with selector_query on the same bullet/paragraph.
  AC-version  — metadata version bumped: SKILL.md 1.3.0, roles 1.2.1.
  AC-honesty  — guarantee vocabulary ([MACHINE ENFORCED], [PROSE POLICY],
                [LLM SELF-MONITORED]) and «did not dispatch» / «never claim»
                disciplines preserved.
  AC-kernel   — kernel/tool files contain no reference to this integration
                cycle and still parse as valid Python.
  AC-smoke    — CLI --help exits 0 for both tools.
  AC-fail     — CLI with missing manifest yields manifest_missing in output.

Framework: unittest (stdlib only). Command:
  python3 -m unittest tests.test_selector_integration_cycle6 -v
"""

import ast
import os
import re
import subprocess
import sys
import unittest

# ---------------------------------------------------------------------------
# Path resolution relative to this file (tests/)
# ---------------------------------------------------------------------------

_WORKTREE_TESTS = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_WORKTREE_TESTS)

_SKILL_MD = os.path.join(
    _REPO_ROOT, ".agents", "skills", "selector", "SKILL.md"
)
_ROLE_SELECTOR_MD = os.path.join(
    _REPO_ROOT, ".agents", "skills", "selector", "roles", "selector.md"
)
_ROLE_LAYER2_MD = os.path.join(
    _REPO_ROOT, ".agents", "skills", "selector", "roles", "selector_layer2.md"
)

_KERN_1_PY = os.path.join(
    _REPO_ROOT, ".agents", "skills", "selector", "runtime", "selector_runtime.py"
)
_KERN_2_PY = os.path.join(
    _REPO_ROOT, ".agents", "skills", "selector", "runtime", "layer2_adapter.py"
)
_TOOL_QUERY = os.path.join(_REPO_ROOT, "tools", "selector_query.py")
_TOOL_VERIFY = os.path.join(_REPO_ROOT, "tools", "selector_verify.py")

WRAPPER_FILES_ORDERED = [
    ("SKILL.md", _SKILL_MD),
    ("roles/selector.md", _ROLE_SELECTOR_MD),
    ("roles/selector_layer2.md", _ROLE_LAYER2_MD),
]


def _read(path):
    """Read a file as UTF-8 text."""
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


# ── Helpers — YAML frontmatter version extraction ────────────────────────

_VERSION_RE = re.compile(
    r"""^---\s*\n.*?metadata:\s*\n\s*version:\s*['"](\d+\.\d+\.\d+)['"]""",
    re.DOTALL,
)


def _extract_version(text):
    """Return the version string from YAML frontmatter ``metadata.version``.

    Uses a regex on the first ``---`` block only; no pyyaml dependency.
    Falls back to a second-pass search inside the block when the YAML has
    extra blank lines or indentation quirks.
    """
    m = _VERSION_RE.search(text)
    if m:
        return m.group(1)
    # Fallback: look anywhere in the first --- ... --- block.
    block = re.match(r"^---\s*\n(.*?)^---", text, re.DOTALL)
    if block:
        m2 = re.search(
            r"version:\s*['\"](\d+\.\d+\.\d+)['\"]", block.group(1)
        )
        if m2:
            return m2.group(1)
    return None


# ── Helpers — co-occurrence window check (±400 chars around each match)

def _find_co_occurrences(text, anchor_term, must_contain_term):
    """Return list of re.Match objects whose ±400-char window also contains
    ``must_contain_term``."""
    results = []
    for m in re.finditer(re.escape(anchor_term), text):
        start = max(0, m.start() - 400)
        end = min(len(text), m.end() + 400)
        window = text[start:end]
        if must_contain_term in window:
            results.append(m)
    return results


# ===========================================================================
# AC-link — Every wrapper mentions tools/selector_query.py
# ===========================================================================

class TestACLinkPresence(unittest.TestCase):
    """Acceptance п.1 — every wrapper file above mentions
    ``tools/selector_query.py`` (and, where applicable,
    ``tools/selector_verify.py``)."""

    def test_skill_mentions_selector_query(self):
        """SKILL.md must mention tools/selector_query.py."""
        text = _read(_SKILL_MD)
        self.assertIn(
            "tools/selector_query.py",
            text,
            "SKILL.md does not mention tools/selector_query.py",
        )

    def test_skill_mentions_selector_verify(self):
        """SKILL.md must mention tools/selector_verify.py."""
        text = _read(_SKILL_MD)
        self.assertIn(
            "tools/selector_verify.py",
            text,
            "SKILL.md does not mention tools/selector_verify.py",
        )

    def test_role_selector_mentions_query(self):
        """roles/selector.md must mention tools/selector_query.py."""
        text = _read(_ROLE_SELECTOR_MD)
        self.assertIn(
            "tools/selector_query.py",
            text,
            "roles/selector.md does not mention tools/selector_query.py",
        )

    def test_role_layer2_mentions_query(self):
        """roles/selector_layer2.md must mention tools/selector_query.py."""
        text = _read(_ROLE_LAYER2_MD)
        self.assertIn(
            "tools/selector_query.py",
            text,
            "roles/selector_layer2.md does not mention tools/selector_query.py",
        )

    # ── Negative: bare runtime path without CLI framing ──────────────

    def test_bare_layer2_adapter_in_roles_has_cli_framing(self):
        """Every mention of ``layer2_adapter.py`` in role files must be
        accompanied by ``selector_query`` or developer/test framing."""
        for name, path in [("selector.md", _ROLE_SELECTOR_MD),
                           ("selector_layer2.md", _ROLE_LAYER2_MD)]:
            text = _read(path)
            for lm in re.finditer(r"layer2_adapter\.py", text):
                lo = max(0, lm.start() - 300)
                hi = min(len(text), lm.end() + 300)
                window = text[lo:hi].lower()
                has_cli = any(
                    tok in window
                    for tok in [
                        "selector_query",
                        "canonical cli",
                        "developer/test entry point",
                    ]
                )
                self.assertTrue(
                    has_cli,
                    f"{name}: bare layer2_adapter.py at pos {lm.start()} "
                    f"lacks selector_query or developer/test framing.",
                )


# ===========================================================================
# AC-context — Co-occurrence of layer2_adapter and selector_query in SKILL.md
# ===========================================================================

class TestACContextCoOccurrence(unittest.TestCase):
    """Acceptance п.3 — в SKILL.md Invocation-mode bullet упоминание
    ``layer2_adapter`` идёт вместе с ``selector_query``."""

    def test_layer2_adapter_cooccurs_with_selector_query(self):
        """Every ±400-char window around ``layer2_adapter`` in SKILL.md
        must contain ``selector_query`` OR explicit developer/test/integration
        framing."""
        text = _read(_SKILL_MD)
        all_matches = list(re.finditer(r"layer2_adapter", text))
        self.assertGreaterEqual(
            len(all_matches),
            1,
            "Expected at least one layer2_adapter mention in SKILL.md",
        )
        for m in all_matches:
            lo = max(0, m.start() - 400)
            hi = min(len(text), m.end() + 400)
            window = text[lo:hi]
            has_query = "selector_query" in window
            has_framing = any(
                tok in window.lower()
                for tok in ["developer/test entry", "integration"]
            )
            self.assertTrue(
                has_query or has_framing,
                f"At pos {m.start()}, window lacks selector_query and "
                f"developer/test/integration framing. Window: ...\n"
                f"{window[:200]}...",
            )


# ===========================================================================
# AC-version — Version bumps
# ===========================================================================

class TestACVersionBumps(unittest.TestCase):
    """Acceptance п.2 — metadata version bumped: SKILL.md 1.3.0,
    both roles 1.2.1."""

    def test_skill_version_is_130(self):
        """SKILL.md metadata.version must be '1.3.0'."""
        text = _read(_SKILL_MD)
        ver = _extract_version(text)
        self.assertIsNotNone(ver,
                             "SKILL.md: cannot extract version from YAML "
                             "frontmatter")
        self.assertEqual(
            ver,
            "1.3.0",
            f"SKILL.md version {ver!r}, expected '1.3.0'",
        )

    def test_role_selector_version_is_121(self):
        """roles/selector.md metadata.version must be '1.2.1'."""
        text = _read(_ROLE_SELECTOR_MD)
        ver = _extract_version(text)
        self.assertIsNotNone(ver,
                             "roles/selector.md: cannot extract version")
        self.assertEqual(
            ver,
            "1.2.1",
            f"roles/selector.md version {ver!r}, expected '1.2.1'",
        )

    def test_role_layer2_version_is_121(self):
        """roles/selector_layer2.md metadata.version must be '1.2.1'."""
        text = _read(_ROLE_LAYER2_MD)
        ver = _extract_version(text)
        self.assertIsNotNone(ver,
                             "roles/selector_layer2.md: cannot extract version")
        self.assertEqual(
            ver,
            "1.2.1",
            f"roles/selector_layer2.md version {ver!r}, expected '1.2.1'",
        )


# ===========================================================================
# AC-honesty — Guarantee vocabulary and discipline phrases
# ===========================================================================

class TestACHonestyInvariant(unittest.TestCase):
    """Acceptance п.4 — SKILL.md и оба роля сохраняют гарантию-class
    лексику и дисциплину честности."""

    def test_skill_has_honesty_tokens(self):
        """SKILL.md must contain [MACHINE ENFORCED], [PROSE POLICY],
        [LLM SELF-MONITORED]."""
        text = _read(_SKILL_MD)
        for tok in ["[MACHINE ENFORCED]", "[PROSE POLICY]",
                     "[LLM SELF-MONITORED]"]:
            self.assertIn(tok, text,
                          f"SKILL.md missing token {tok!r}")

    def test_skill_dispatch_discipline(self):
        """SKILL.md must have the 'did not dispatch' discipline phrase."""
        text = _read(_SKILL_MD)
        self.assertTrue(
            "did not dispatch" in text.lower()
            or "never claim" in text.lower(),
            "SKILL.md must contain 'did not dispatch' or "
            "'Never claim' discipline phrase",
        )

    def test_skill_hash_fabrication_guard(self):
        """SKILL.md must contain the Hash-fabrication guard."""
        text = _read(_SKILL_MD)
        self.assertIn(
            "Hash-fabrication",
            text,
            "SKILL.md missing Hash-fabrication guard",
        )

    def test_skill_citation_verification_guard(self):
        """SKILL.md must contain the Citation-verification guard."""
        text = _read(_SKILL_MD)
        self.assertIn(
            "Citation-verification",
            text,
            "SKILL.md missing Citation-verification guard",
        )

    def test_role_selector_never_claim(self):
        """roles/selector.md must contain 'never claim' discipline."""
        text = _read(_ROLE_SELECTOR_MD)
        self.assertIn("never claim", text.lower(),
                      "roles/selector.md missing 'never claim' discipline")
        self.assertIn("MACHINE ENFORCED", text,
                      "roles/selector.md missing MACHINE ENFORCED token")

    def test_role_layer2_never_claim(self):
        """roles/selector_layer2.md must contain 'never claim' discipline."""
        text = _read(_ROLE_LAYER2_MD)
        self.assertIn("never claim", text.lower(),
                      "roles/selector_layer2.md missing 'never claim' "
                      "discipline")
        self.assertIn("MACHINE ENFORCED", text,
                      "roles/selector_layer2.md missing MACHINE ENFORCED token")


# ===========================================================================
# AC-kernel — Kernel/tool files untouched by this cycle
# ===========================================================================

class TestACKernelUntouched(unittest.TestCase):
    """Acceptance п.5 — файлы ядра/CLI не содержат упоминаний этой
    интеграции и остаются валидным Python."""

    _KERNEL = [
        (_KERN_1_PY, "runtime/selector_runtime.py"),
        (_KERN_2_PY, "runtime/layer2_adapter.py"),
        (_TOOL_QUERY, "tools/selector_query.py"),
        (_TOOL_VERIFY, "tools/selector_verify.py"),
    ]

    def test_no_cycle6_reference(self):
        """Kernel/tool files must not contain 'integration cycle 6' or
        'cycle 6' (any label)."""
        for path, label in self._KERNEL:
            text = _read(path)
            self.assertNotIn(
                "integration cycle 6",
                text.lower(),
                f"{label}: contains 'integration cycle 6'",
            )
            self.assertNotIn(
                "cycle 6",
                text.lower(),
                f"{label}: contains 'cycle 6'",
            )

    def test_kernel_files_parse_python(self):
        """Kernel/tool files must parse as valid Python (ast.parse)."""
        for path, label in self._KERNEL:
            source = _read(path)
            try:
                ast.parse(source)
            except SyntaxError as exc:
                self.fail(
                    f"{label}: syntax error at line {exc.lineno}: "
                    f"{exc.text!r}"
                )


# ===========================================================================
# AC-smoke — CLI --help exits 0
# ===========================================================================

class TestACSmokeHelp(unittest.TestCase):
    """Acceptance п.4(ch) — CLI smoke:
    ``python3 tools/<tool>.py --help`` exit 0."""

    def test_selector_query_help(self):
        """selector_query.py --help must exit 0."""
        result = subprocess.run(
            [sys.executable, "tools/selector_query.py", "--help"],
            capture_output=True,
            text=True,
            cwd=_REPO_ROOT,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"selector_query.py --help exited {result.returncode}; "
            f"stderr: {result.stderr[:200]}",
        )

    def test_selector_verify_help(self):
        """selector_verify.py --help must exit 0."""
        result = subprocess.run(
            [sys.executable, "tools/selector_verify.py", "--help"],
            capture_output=True,
            text=True,
            cwd=_REPO_ROOT,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"selector_verify.py --help exited {result.returncode}; "
            f"stderr: {result.stderr[:200]}",
        )


# ===========================================================================
# AC-fail-closed — Missing manifest yields manifest_missing
# ===========================================================================

class TestACFailClosedSmoke(unittest.TestCase):
    """Acceptance п.5(ch) — CLI с несуществующим манифестом возвращает
    вывод, содержащий ``manifest_missing``."""

    def test_selector_query_missing_manifest(self):
        """``--manifest /nonexistent/path.yaml`` → stdout содержит
        ``manifest_missing``."""
        result = subprocess.run(
            [
                sys.executable,
                "tools/selector_query.py",
                "--manifest",
                "/nonexistent/path.yaml",
                "test query",
            ],
            capture_output=True,
            text=True,
            cwd=_REPO_ROOT,
        )
        self.assertIn(
            "manifest_missing",
            result.stdout.lower() or "",
            (
                "--manifest /nonexistent/path did not yield "
                "'manifest_missing' in stdout; got: "
                f"{result.stdout[:300]!r}"
            ),
        )

    def test_selector_verify_missing_envelope(self):
        """``--envelope /nonexistent`` → ошибка (не exit 0 или сообщение об
        отсутствии)."""
        result = subprocess.run(
            [
                sys.executable,
                "tools/selector_verify.py",
                "--envelope",
                "/nonexistent/path.json",
            ],
            capture_output=True,
            text=True,
            cwd=_REPO_ROOT,
        )
        combined = (result.stdout + result.stderr).lower()
        self.assertTrue(
            "missing" in combined
            or "not found" in combined
            or "gap" in combined
            or result.returncode != 0,
            (
                f"Expected failure for --envelope /nonexistent, "
                f"exit={result.returncode}, "
                f"stdout={result.stdout[:200]!r}"
            ),
        )


if __name__ == "__main__":
    unittest.main()
