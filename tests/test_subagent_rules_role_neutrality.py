"""Host-neutrality tests for implementation role cards (slice S3, cycle IMP-3)."""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROLES = REPO / ".agents" / "skills" / "implementation" / "roles"
CARDS = ["analyst.md", "code-author.md", "option-planner.md", "reviewer.md",
         "test-author.md", "test-runner.md"]
WRITERS = ["test-author.md", "code-author.md", "option-planner.md", "reviewer.md"]
HOST_WORDS = (r"documenter_service|fallback|AGENTS\.md|documenter_policy|"
              r"Operator Ingress|Operator Surface|ADR-01[13]|council|\.opencode|unittest")


def read(name):
    path = ROLES / name
    if not path.is_file():
        raise AssertionError(f"role card missing: {path}")
    return path.read_text(encoding="utf-8")


class TestCardNeutrality(unittest.TestCase):
    """Acceptance 4: host-specific vocabulary (paths, deny-list, ADR, framework) absent."""

    def test_no_host_specific_words(self):
        for name in CARDS:
            hits = re.findall(HOST_WORDS, read(name), re.IGNORECASE)
            self.assertEqual(hits, [],
                             f"{name}: host-specific vocabulary found: {hits}")

    def test_no_council_local_yaml(self):
        for name in CARDS:
            self.assertNotIn("council.local.yaml", read(name),
                             f"{name}: council.local.yaml must not appear in a card")


class TestBoundarySingleOwner(unittest.TestCase):
    """Acceptance 3: «Pre-launch decomposition» is the single owner of line bounds."""

    def test_every_100_line_names_owner(self):
        bad = []
        for name in CARDS:
            for i, line in enumerate(read(name).splitlines(), 1):
                if "100" in line and "Pre-launch decomposition" not in line:
                    bad.append(f"{name}:{i}: {line.strip()}")
        self.assertEqual(bad, [], f"lines with '100' outside the single owner: {bad}")


class TestWriterWhitelist(unittest.TestCase):
    """Acceptance 4: writer cards delegate writes to the task whitelist."""

    def test_writer_cards_mention_whitelist(self):
        for name in WRITERS:
            self.assertIn("whitelist", read(name).lower(),
                          f"{name}: writer card must reference the whitelist")


class TestCardStructure(unittest.TestCase):
    """Role invariant preserved: Outputs JSON contract + intact card structure."""

    def test_outputs_section_present(self):
        for name in CARDS:
            self.assertIn("## Outputs", read(name),
                          f"{name}: '## Outputs' section missing")

    def test_at_least_three_headers(self):
        for name in CARDS:
            headers = [l for l in read(name).splitlines() if l.startswith("## ")]
            self.assertGreaterEqual(len(headers), 3,
                                    f"{name}: card structure broken, headers: {headers}")


if __name__ == "__main__":
    unittest.main()