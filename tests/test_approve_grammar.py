"""Table-driven unit tests for check_approve — closed answer grammar contract.

Table-driven unittest over check_approve cases for the single closed answer
grammar owned by boundary:operator-communication §Operator Communication (VA3: the
canonical approval answer token is "одобрено"; the legacy "approve" wording is
re-asked during the dual-lexicon transition, never treated as consent).

Tests each (reply, classification, expected) tuple independently.

Grammar:
  classification mechanical: bare "одобрено" → True; "одобрено: anything" → True.
  classification semantic: bare "одобрено" → False;
                           "одобрено: <non-empty noun phrase>" → True;
                           "одобрено:" / "одобрено:   " (empty object) → False.
  case-insensitive token match; surrounding whitespace tolerated;
  anything not starting with the token → False (including legacy "approve").
"""
import unittest

from tests.card_contract import check_approve


# Table of (reply, classification, expected_result) test cases
APPROVE_CASES = [
    # --- mechanical classification ---
    # Bare одобрено accepted for mechanical
    ("одобрено", "mechanical", True),
    ("  одобрено  ", "mechanical", True),  # surrounding whitespace tolerated
    ("ОДОБРЕНО", "mechanical", True),  # case-insensitive
    ("Одобрено", "mechanical", True),  # mixed case
    ("  ОДОБРЕНО  ", "mechanical", True),  # case-insensitive + whitespace

    # одобрено: anything accepted for mechanical
    ("одобрено: да", "mechanical", True),
    ("одобрено: подтверждено", "mechanical", True),
    ("одобрено: anything at all", "mechanical", True),
    ("ОДОБРЕНО: ДА", "mechanical", True),  # case-insensitive
    ("  одобрено:  details  ", "mechanical", True),  # whitespace around colon value

    # одобрено: with empty object also accepted for mechanical
    ("одобрено:", "mechanical", True),
    ("одобрено:   ", "mechanical", True),

    # --- semantic classification ---
    # Bare одобрено rejected for semantic
    ("одобрено", "semantic", False),
    ("  одобрено  ", "semantic", False),  # whitespace around token still bare
    ("ОДОБРЕНО", "semantic", False),  # case-insensitive still bare

    # одобрено: <non-empty noun phrase> accepted for semantic
    ("одобрено: переписывание раздела Safety", "semantic", True),
    ("одобрено: обновление спецификации", "semantic", True),
    ("одобрено: добавить термин в глоссарий", "semantic", True),
    ("одобрено: safety rewrite", "semantic", True),
    ("  одобрено: rewrite  ", "semantic", True),  # whitespace around value

    # одобрено: with empty object rejected for semantic
    ("одобрено:", "semantic", False),
    ("одобрено:   ", "semantic", False),
    ("одобрено:  ", "semantic", False),

    # --- legacy lexicon is NOT consent (dual-lexicon transition) ---
    ("approve", "mechanical", False),
    ("approve", "semantic", False),
    ("approve: rewrite of the Safety section", "semantic", False),
    ("approve: yes", "mechanical", False),
    ("APPROVE", "mechanical", False),

    # --- other closed-list answers are not approvals ---
    ("вариант 1", "mechanical", False),
    ("вариант N", "semantic", False),
    ("defer", "mechanical", False),
    ("не знаю", "semantic", False),
    ("непонятно", "mechanical", False),
    ("одобряю", "mechanical", False),  # simple phrase: §6.1 condition, not token
    ("да", "mechanical", False),

    # --- case-insensitive matching / non-token replies ---
    ("одобрен", "mechanical", False),  # prefix match, not exact token
    ("одобрение", "mechanical", False),
    ("одобрено-да", "mechanical", False),
    ("неодобрено", "mechanical", False),
    ("yes", "mechanical", False),
    ("одобрено", "unknown-classification", False),  # unknown classification → False

    # --- reply not starting with the approval token ---
    ("no", "mechanical", False),
    ("ok", "mechanical", False),
    ("одобрено: да нет", "mechanical", True),  # first token is одобрено → mechanical True
    ("", "mechanical", False),  # empty string
    ("   ", "mechanical", False),  # whitespace only

    # --- semantic edge cases ---
    ("одобрено: x", "semantic", True),  # single-char object accepted
    ("одобрено: a very long noun phrase with many words", "semantic", True),
]


class TestApproveGrammar(unittest.TestCase):
    """Table-driven tests over check_approve(reply, classification) cases."""

    def test_all_table_cases(self):
        """Every (reply, classification, expected) tuple in the table is verified."""
        for reply, classification, expected in APPROVE_CASES:
            result = check_approve(reply, classification)
            self.assertEqual(
                result,
                expected,
                (
                    f"check_approve({reply!r}, {classification!r}) = {result}, "
                    f"expected {expected}"
                ),
            )

    def test_mechanical_bare_approve_cases(self):
        """All bare-одобрено cases for mechanical classification return True."""
        for reply, _cls, expected in APPROVE_CASES:
            if _cls == "mechanical" and reply.strip().lower() == "одобрено":
                self.assertTrue(
                    check_approve(reply, "mechanical"),
                    f"Bare одобрено should be accepted for mechanical: {reply!r}",
                )

    def test_mechanical_approve_with_colon_cases(self):
        """All 'одобрено: ...' cases for mechanical classification return True."""
        for reply, _cls, expected in APPROVE_CASES:
            if (_cls == "mechanical"
                    and reply.strip().lower().startswith("одобрено:")
                    and expected):
                self.assertTrue(
                    check_approve(reply, "mechanical"),
                    f"одобрено: <anything> should be accepted for mechanical: {reply!r}",
                )

    def test_semantic_bare_approve_rejected(self):
        """All bare-одобрено cases for semantic classification return False."""
        for reply, _cls, expected in APPROVE_CASES:
            if _cls == "semantic" and reply.strip().lower() == "одобрено":
                self.assertFalse(
                    check_approve(reply, "semantic"),
                    f"Bare одобрено should be rejected for semantic: {reply!r}",
                )

    def test_semantic_approve_with_object_accepted(self):
        """All 'одобрено: <non-empty>' cases for semantic classification return True."""
        for reply, _cls, expected in APPROVE_CASES:
            if _cls == "semantic" and reply.strip().lower().startswith("одобрено:"):
                stripped_obj = reply.strip().split(":", 1)[1].strip()
                if stripped_obj:
                    self.assertTrue(
                        check_approve(reply, "semantic"),
                        f"одобрено: <object> should be accepted for semantic: {reply!r}",
                    )

    def test_semantic_approve_empty_object_rejected(self):
        """одобрено: with empty/whitespace-only object for semantic returns False."""
        for empty_reply in ["одобрено:", "одобрено:  ", "одобрено:   "]:
            self.assertFalse(
                check_approve(empty_reply, "semantic"),
                f"Empty object should be rejected for semantic: {empty_reply!r}",
            )

    def test_legacy_approve_is_not_consent(self):
        """Dual-lexicon transition: a legacy 'approve' reply is re-asked, not consent."""
        for legacy in ("approve", "approve: rewrite of the Safety section",
                       "approve: yes", "APPROVE"):
            for cls in ("mechanical", "semantic"):
                self.assertFalse(
                    check_approve(legacy, cls),
                    f"Legacy reply must not be consent: {legacy!r} ({cls})",
                )

    def test_non_approve_token_rejected(self):
        """Anything not starting with the 'одобрено' token returns False."""
        for reply, _cls, expected in APPROVE_CASES:
            if expected is False and reply.strip():
                if not reply.strip().lower().startswith("одобрено"):
                    self.assertFalse(
                        check_approve(reply, _cls),
                        f"Non-одобрено token should be rejected: {reply!r} ({_cls})",
                    )


if __name__ == "__main__":
    unittest.main()
