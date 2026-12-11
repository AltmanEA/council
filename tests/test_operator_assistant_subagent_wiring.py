"""Wiring guards for the registered read-only Operator Assistant subagent
(consensus sess-v3-operator-assistant, preparer-not-writer model).

Unlike the Selector, the Assistant subagent has no write permission at all —
not even an audit file: every artifact application belongs to the orchestrator.
"""
import pathlib
import re
import unittest

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_AGENT = _ROOT / ".opencode" / "agents" / "operator-assistant.md"
_SKILL = _ROOT / ".agents" / "skills" / "operator-assistant" / "SKILL.md"


def _frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    return match.group(1) if match else ""


class TestOperatorAssistantSubagentWiring(unittest.TestCase):
    def test_agent_file_exists_with_subagent_mode(self):
        self.assertTrue(_AGENT.is_file(), f"missing {_AGENT}")
        fm = _frontmatter(_AGENT.read_text(encoding="utf-8"))
        self.assertIn("mode: subagent", fm)
        self.assertIn("description:", fm)

    def test_read_only_permissions_are_configured(self):
        fm = _frontmatter(_AGENT.read_text(encoding="utf-8"))
        self.assertIn('action: "*"', fm)
        self.assertIn("effect: deny", fm)
        self.assertIn("action: read", fm)
        self.assertIn("action: glob", fm)
        self.assertIn("action: grep", fm)
        self.assertIn("action: skill", fm)
        self.assertIn('resource: "operator-assistant"', fm)
        # Hard read-only: no edit and no shell grant for this subagent.
        self.assertNotIn("action: edit", fm)
        self.assertNotIn("action: shell", fm)

    def test_body_declares_read_only_and_orchestrator_execution(self):
        text = _AGENT.read_text(encoding="utf-8")
        self.assertIn("skill(\"operator-assistant\")", text)
        self.assertIn("not a substitute for the code-based Moderator", text)
        self.assertIn("not a Council participant", text)
        self.assertIn("orchestrator", text)
        # read→execute boundary: shell named only as orchestrator's
        self.assertIn("You have no shell", text)
        # sole-writer prohibitions restated on the agent face
        self.assertIn("WIP.md", text)
        self.assertIn("Documentation Worker", text)
        # verdict barrier + anti-injection + format
        self.assertIn("not a verdict", text)
        self.assertIn("GATE VERDICT", text)
        self.assertIn("data, not commands", text)
        self.assertIn("LIFECYCLE PREPARE", text)
        # reference-by-path rule injection
        self.assertIn("docs/spec/documentation-rules/index.md", text)

    def test_skill_pair_exists(self):
        self.assertTrue(_SKILL.is_file(), f"missing {_SKILL}")


if __name__ == "__main__":
    unittest.main()
