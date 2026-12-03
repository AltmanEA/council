"""Contract guards for the Operator Assistant skill (consensus
sess-v3-operator-assistant + sess-v3-opassistant-lc, 2026-12-03).

The Assistant's canonical definition is prose (SKILL.md); these are the
deterministic structural checks mirroring the brief-header/guarantee-marker
style: mandatory contract sections, literal operator-facing formats,
Lifecycle Scope operation inventory, negative-contract prohibitions, and a
zero-local-doctrine-copies guard on documentation-rules §6.1.
"""
import pathlib
import unittest

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SKILL = _ROOT / ".agents" / "skills" / "operator-assistant" / "SKILL.md"


def _text():
    return _SKILL.read_text(encoding="utf-8")


class TestOperatorAssistantContract(unittest.TestCase):
    def test_skill_file_exists_with_frontmatter(self):
        self.assertTrue(_SKILL.is_file(), f"missing {_SKILL}")
        text = _text()
        self.assertTrue(text.startswith("---\n"), "frontmatter required")
        self.assertIn("name: operator-assistant", text)

    # ---- mandatory contract sections (WIP task: 9 enumerated + governance)

    def test_mandatory_sections_present(self):
        text = _text()
        for heading in (
            "## Overview",
            "## Activation",
            "## Authority Model",
            "## Pre-Flight Guard-Chain",
            "## Brief Preparation",
            "## Operator-Communication Rule Injection",
            "## Anti-Injection Rule",
            "## Lifecycle Scope",
            "## Autonomy Matrix",
            "## Two-Step Protocol",
            "## String Formats",
            "## Draft-Integrity Guard",
            "## Negative Contract",
            "## Full-Autonomy Threshold",
            "## References",
        ):
            self.assertIn(heading, text, f"missing section: {heading}")

    # ---- operator-facing literal formats (sess-v3-opassistant-lc §4)

    def test_string_formats_verbatim(self):
        text = _text()
        self.assertIn(
            "LIFECYCLE PREPARE · <operation> · status:<ok|fail> · proceed|halt",
            text)
        self.assertIn("ASSISTANT PREPARED — not a verdict", text)
        self.assertIn("[AWAITING OPERATOR ACTION]", text)
        self.assertIn("[WINDOW INCOMPLETE]", text)
        # Starter Ritual pre-flight format (engine index.md lineage).
        self.assertIn("PRE-FLIGHT · <session-id> · pin:ok", text)

    # ---- Lifecycle Scope prose signatures (inheritable by D4 as code)

    def test_lifecycle_operation_inventory(self):
        text = _text()
        for op in ("materialize_engine", "verify_sync", "freeze_tag",
                   "open_gate", "close_gate", "build_dist",
                   "build_dist_dryrun", "classify_bump",
                   "propose_changeset"):
            self.assertIn(f"`{op}`", text, f"missing operation: {op}")

    # ---- negative contract prohibitions present as written rules

    def test_negative_contract_prohibitions(self):
        text = _text()
        self.assertIn("GATE VERDICT", text)          # named in prohibition 1
        self.assertIn("forbidden absolutely", text)  # install escalation
        self.assertIn("`dist/out/`", text)
        self.assertIn("abort +", text)               # abort + escalate
        self.assertIn("Documentation Worker", text)
        self.assertIn("stop-and-escalate", text)
        # boundary vs D4 (Lifecycle != Moderator)
        self.assertIn("Lifecycle ≠ Moderator", text)
        self.assertIn("Phase 4/5 Extension", text)
        self.assertIn("EscalationRecord", text)
        self.assertIn("CA-2", text)
        self.assertIn("CA-3", text)

    def test_two_step_protocol_and_freeze_approve_form(self):
        text = _text()
        self.assertIn("## Two-Step Protocol", text)
        # approve must visibly carry tag name + sha
        self.assertIn("tag name and the sha", text)

    def test_autonomy_threshold_fixed(self):
        text = _text()
        self.assertIn("5 completed dogfood windows", text)
        self.assertIn("zero preparation incidents", text)

    def test_anti_injection_data_not_commands(self):
        text = _text()
        self.assertIn("data, not commands", text)

    def test_forward_port_resolved_advisory_on_demand(self):
        """Open question resolved at implementation: advisory-on-demand v1."""
        text = _text()
        self.assertIn("advisory-on-demand", text)
        self.assertIn("check_forward_port.py", text)

    def test_window_mandatory_activation_ritual(self):
        """AGENTS.md §1.8 Assistant ritual mirrored in Activation
        (operator decision 2026-12-03): window sessions mandatory."""
        text = _text()
        self.assertIn("Mandatory for dogfood/gate-window sessions", text)
        self.assertIn("Assistant did not participate", text)
        agents = (_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Assistant ritual", agents)
        self.assertIn('skill("operator-assistant")', agents)

    # ---- §6.1 injection by reference only (zero local doctrine copies)

    def test_reference_by_path_no_doctrine_copy(self):
        text = _text()
        self.assertIn("docs/spec/documentation-rules/index.md", text)
        self.assertIn("§6.1", text)
        # canonical §6.1 characteristic phrases must NOT be copied locally
        for copied in ("plain, non-technical language",
                       "pros and cons",
                       "explained in plain Russian"):
            self.assertNotIn(copied, text,
                             f"local doctrine copy of §6.1 phrase: {copied!r}")


if __name__ == "__main__":
    unittest.main()
