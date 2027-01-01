"""Prose contract for the approval protocol — Council-side (documentation) part.

The implementation/decomposition part of this contract lives in the
implementation home (`council-impl`, `tests/test_approval_protocol_prose.py`):
the skills and their prose tests live in one home (VB, 2026-12-31).  This
file keeps only the Council-side documentation-skill check after the norm
moved to boundary:operator-communication §Operator Communication: the documentation skill
keeps one-line links to §6.1 and the message instances of the documentation
path, without restating the norm (link-not-restatement).
Stdlib-only; phrase checks run on whitespace-flattened text.
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STD_LINK = "boundary:operator-communication"
STD_ANCHOR = "§Operator Communication"
DOC_SKILL = REPO / ".agents" / "skills" / "documentation" / "SKILL.md"


def section(lines, prefix):
    rank = len(prefix) - len(prefix.lstrip("#"))
    start = next(i for i, l in enumerate(lines) if l.startswith(prefix))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("#") and len(lines[i]) - len(lines[i].lstrip("#")) <= rank),
               len(lines))
    return "\n".join(lines[start:end])


class TestDocumentationSkillClosedGrammar(unittest.TestCase):
    """VA3: the documentation skill speaks the single closed answer grammar.

    The grammar itself is owned by boundary:operator-communication §Operator Communication;
    the documentation skill carries the documentation-path instance and links
    the owner. The legacy approve wording may appear only as the documented
    dual-lexicon transition note (it is removed from skill prose after the
    pilot).
    """

    @classmethod
    def setUpClass(cls):
        full = DOC_SKILL.read_text(encoding="utf-8")
        start = full.find("### Step-(5) Approve")
        assert start >= 0, "documentation SKILL.md must keep Step-(5) Approve"
        after = full[start:]
        nxt = after.find("\n### ", 1)
        cls.section = " ".join((after[:nxt] if nxt >= 0 else after).split())

    def test_links_closed_answer_grammar_owner(self):
        self.assertIn(STD_LINK + "` " + STD_ANCHOR, self.section)

    def test_names_all_closed_grammar_tokens(self):
        for token in ("`одобрено`", "`одобрено: <noun phrase>`", "`вариант N`",
                      "`defer`", "`непонятно`"):
            with self.subTest(token=token):
                self.assertIn(token, self.section)

    def test_no_hashes_or_paths_in_operator_answer(self):
        self.assertIn("no hashes or paths in the operator", self.section)

    def test_legacy_approve_wording_removed_after_pilot(self):
        """VA3 post-pilot: the legacy approve wording is removed from skill prose."""
        low = self.section.lower()
        self.assertNotIn("dual-lexicon transition", low)
        self.assertNotIn("legacy `approve`", self.section)
        self.assertNotIn("`approve: <object>`", self.section)

    def test_old_normative_wording_removed(self):
        self.assertNotIn("A bare `approve` approves", self.section)
        self.assertNotIn("requires `approve: <noun phrase>`", self.section)
        self.assertNotIn("without an `approve` reply", self.section)


if __name__ == "__main__":
    unittest.main()
