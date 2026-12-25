"""Host A (council-dev) root rules file: structure, cap, pointer, drift guard.

Contract source: consensus `sess-imp7-host-a-coding-rules` D4/D5 (operator
disposition 2026-12-25, D2 = (b) — no Scratch containment line). Separate
from tests/test_host_rules_artifacts.py (dist artifacts have their own
lifecycle; consensus D4, Architect p3 — helpers are re-implemented minimally).
Stdlib-only, unittest.
"""
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOST_A = REPO / "HOST-CODING-RULES.md"
UNIVERSAL = REPO / "dist" / "host-rules" / "universal.md"
CONFIG = REPO / "council.local.yaml"
HELPERS = REPO / ".agents" / "skills" / "implementation" / "helpers" / "host_rules.py"
HEADERS = ["## For all", "## Code Author", "## Test Author", "## Reviewer"]
# Body lines kept as-is (blanks count, header excluded) — same counting
# convention as UNIV_N/DOC_N in tests/test_host_rules_artifacts.py; the core
# cap check strips trailing blanks separately (40/31/12/12, all <= cap 50).
HOST_A_N = {"## For all": 41, "## Code Author": 32, "## Test Author": 13, "## Reviewer": 12}
CAP = 50
MARKER = ("<!-- Council-seeded host coding rules: host-owned after seeding; "
          "Council never overwrites this file. -->")
POINTER_LINE = "host_rules: HOST-CODING-RULES.md"
# gate-registry lexicon (consensus D4 automatic grep; R&S R3(i))
GATE_LEXICON = re.compile(r"\b(commit|worktree|whitelist|MCP|artifact-write)\b", re.I)


def read(path):
    if not path.is_file():
        raise AssertionError(f"content artifact missing (red baseline): {path}")
    return path.read_text(encoding="utf-8")


def sections(text):
    """Split on the four allowed headers -> {header: body_lines}. Raises on
    any other '## ' header (mirrors the dist test helper, own lifecycle)."""
    result, current = {}, None
    for line in text.splitlines():
        if line in HEADERS:
            current, result[current] = line, []
        elif line.startswith("## "):
            raise AssertionError(f"unexpected '## ' header: {line!r}")
        elif current is not None:
            result[current].append(line)
    return result


def headers_of(path):
    return [l for l in read(path).splitlines() if l.startswith("## ")]


def addition_lines():
    """Host lines absent from universal.md verbatim (the only lines the
    gate-lexicon grep applies to; consensus D4)."""
    uni = set(l for l in read(UNIVERSAL).splitlines() if l.strip())
    return [l for l in read(HOST_A).splitlines() if l.strip() and l not in uni]


class TestHostARootFile(unittest.TestCase):
    """HOST-CODING-RULES.md: closed structure, pinned counts 40/31/12/12,
    cap 50, marker, English-only, no version/date provenance noise."""

    def test_file_exists(self):
        self.assertTrue(HOST_A.is_file(), f"missing artifact: {HOST_A}")

    def test_same_four_headers_in_order(self):
        self.assertEqual(headers_of(HOST_A), HEADERS,
                         f"exactly the four headers in order, got: {headers_of(HOST_A)}")

    def test_exact_section_line_counts(self):
        got = {h: len(b) for h, b in sections(read(HOST_A)).items()}
        self.assertEqual(got, HOST_A_N, f"counts must be {HOST_A_N}, got: {got}")

    def test_section_cap(self):
        for h, body in sections(read(HOST_A)).items():
            self.assertLessEqual(len(body), CAP, f"{h}: {len(body)} > cap {CAP}")

    def test_marker_is_first_line(self):
        lines = read(HOST_A).splitlines()
        self.assertTrue(lines, "HOST-CODING-RULES.md must not be empty")
        self.assertEqual(lines[0], MARKER, f"line 1 must be exactly: {MARKER}; "
                                           f"got: {lines[0]}")
        self.assertEqual(lines[1], "", "line 2 must be blank after the marker")

    def test_exactly_one_comment_marker_line(self):
        opens = [i for i, l in enumerate(read(HOST_A).splitlines(), 1)
                 if l.startswith("<!--")]
        self.assertEqual(opens, [1], f"exactly one '<!--' line (line 1), got: {opens}")

    def test_english_only_no_cyrillic(self):
        cyr = [i for i, l in enumerate(read(HOST_A).splitlines(), 1)
               if re.search(r"[Ѐ-ӿ]", l)]
        self.assertEqual(cyr, [], f"must be ASCII-English; Cyrillic: {cyr}")

    def test_no_version_or_date_tokens(self):
        bad = re.findall(r"v\d|20\d\d-\d\d", read(HOST_A))
        self.assertEqual(bad, [], f"no version/date tokens allowed, found: {bad}")




class TestHostAUniversalDrift(unittest.TestCase):
    """Verbatim universal assertion = upstream drift detector (consensus D6:
    test is a detector, not a driver; edits only by operator disposition)."""

    def test_every_universal_line_present_verbatim(self):
        host = read(HOST_A).splitlines()
        missing = [l for l in read(UNIVERSAL).splitlines()
                   if l.strip() and not l.startswith("## ") and l not in host]
        self.assertEqual(missing, [],
                         f"non-header universal lines missing verbatim "
                         f"(universal.md drifted? rebase by operator disposition): {missing}")


class TestHostAGateLexicon(unittest.TestCase):
    """Host additions must not echo the gate-layer registry lexicon
    (consensus D4; 6a D2.4 mechanical half — semantics stay a manual
    Reviewer item)."""

    def test_additions_do_not_carry_gate_lexicon(self):
        hits = [l for l in addition_lines() if GATE_LEXICON.search(l)]
        self.assertEqual(hits, [], f"addition lines carry gate lexicon: {hits}")


class TestHostAPointer(unittest.TestCase):
    """council.local.yaml carries the flat pointer, column-0, verbatim."""

    def test_pointer_line_present_verbatim(self):
        lines = read(CONFIG).splitlines()
        self.assertIn(POINTER_LINE, lines,
                      f"expected column-0 line {POINTER_LINE!r} in {CONFIG}")

    def test_core_agrees_ok_and_role_slices(self):
        if not HELPERS.is_file():
            self.skipTest("host_rules helper absent")
        base = [sys.executable, str(HELPERS), "--host-root", str(REPO)]
        proc = subprocess.run(base, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"core exit {proc.returncode}: {proc.stdout}{proc.stderr}")
        self.assertIn('"status": "ok"', proc.stdout, proc.stdout)
        for role in ("code-author", "test-author", "reviewer"):
            proc = subprocess.run(base + ["--role", role], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, f"{role}: {proc.stdout}{proc.stderr}")
            self.assertIn('"role_slice": "', proc.stdout,
                          f"{role} slice must be non-empty: {proc.stdout}")


if __name__ == "__main__":
    unittest.main()
