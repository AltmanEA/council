"""Contract tests for Layer 0 ``extract_role_status``.

Groups:
  (a) TestExtractHappyPath — well-formed review texts for every status value.
  (b) TestExtractEnvelopePrecedence — role_id/session_id from arguments
      override or conflict with marker lines.
  (c) TestExtractInvalidFormat — every InvalidFormat branch.
  (d) TestExtractNoDefaulting — unparsable input must NOT produce RoleStatus.
"""
import hashlib
import unittest

from moderator.layer0 import extract_role_status, RoleStatus, InvalidFormat


def _make_review(status, phase=2, role="architect", session="sess-test-session",
                 review="rev-a1b2c3d4", escalation=None):
    """Build a structured review text string for testing."""
    lines = [
        f"**Status:** {status}",
        f"**Phase:** {phase}",
        f"**Review:** {review}",
    ]
    if role is not None:
        lines.append(f"**Role:** {role}")
    if session is not None:
        lines.append(f"**Session:** {session}")
    if escalation is not None:
        lines.append(f"**Escalation reason:** {escalation}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# (a) TestExtractHappyPath
# ---------------------------------------------------------------------------

class TestExtractHappyPath(unittest.TestCase):
    """Well-formed reviews return a RoleStatus with extraction='parsed'."""

    def _ok(self, text, expected_status, role_id="architect", session_id="sess-test-session",
            phase=2, review="rev-a1b2c3d4"):
        result = extract_role_status(text)
        self.assertIsInstance(result, RoleStatus,
                              f"Expected RoleStatus for valid review, got {type(result).__name__}")
        self.assertEqual(result.status, expected_status)
        self.assertEqual(result.role_id, role_id)
        self.assertEqual(result.session_id, session_id)
        self.assertEqual(result.phase_id, phase)
        self.assertEqual(result.source_review_id, review)
        self.assertEqual(result.extraction, "parsed")
        if expected_status != "blocked-escalation":
            self.assertIsNone(result.escalation_reason)
        return result

    def test_all_statuses_agree(self):
        r = self._ok(_make_review("agree"), "agree")
        self.assertIsNone(r.escalation_reason)

    def test_all_statuses_concerns(self):
        r = self._ok(_make_review("concerns"), "concerns")
        self.assertIsNone(r.escalation_reason)

    def test_all_statuses_blocked_in_scope(self):
        r = self._ok(_make_review("blocked-in-scope"), "blocked-in-scope")
        self.assertIsNone(r.escalation_reason)

    def test_all_statuses_blocked_escalation(self):
        for reason in ("information-gap", "irresolvable-conflict",
                       "risk-threshold-breach", "invalid-scenario-preview"):
            r = self._ok(
                _make_review("blocked-escalation", escalation=reason),
                "blocked-escalation",
            )
            self.assertEqual(r.escalation_reason, reason)

    def test_phase_two(self):
        r = self._ok(_make_review("agree", phase=2), "agree", phase=2)
        self.assertEqual(r.phase_id, 2)

    def test_phase_three(self):
        r = self._ok(_make_review("agree", phase=3), "agree", phase=3)
        self.assertEqual(r.phase_id, 3)

    def test_no_role_marker_defaults_to_none(self):
        # No **Role:** line
        text = "**Status:** agree\n**Phase:** 2\n**Review:** rev-a1b2c3d4e\n**Session:** sess-ok-test"
        r = extract_role_status(text)
        self.assertIsInstance(r, RoleStatus)
        self.assertIsNone(r.role_id)

    def test_whitespace_around_markers(self):
        """Extra whitespace around markers is tolerated."""
        text = "**Status:** agree  \n**Phase:** 2  \n**Review:** rev-a1b2c3d4e  \n"


# ---------------------------------------------------------------------------
# (b) TestExtractEnvelopePrecedence
# ---------------------------------------------------------------------------

class TestExtractEnvelopePrecedence(unittest.TestCase):
    """Envelope role_id/session_id take precedence over marker lines."""

    def test_envelope_role_overrides_marker(self):
        text = _make_review("agree", role="envelope-role")
        r = extract_role_status(text, role_id="envelope-role")
        self.assertIsInstance(r, RoleStatus)
        self.assertEqual(r.role_id, "envelope-role")

    def test_envelope_session_overrides_marker(self):
        text = _make_review("agree", session="sess-envelope")
        r = extract_role_status(text, session_id="sess-envelope")
        self.assertIsInstance(r, RoleStatus)
        self.assertEqual(r.session_id, "sess-envelope")

    def test_envelope_preferred_when_no_marker(self):
        text = "**Status:** agree\n**Phase:** 2\n**Review:** rev-abc12345"
        r = extract_role_status(text, role_id="env-role", session_id="sess-env")
        self.assertIsInstance(r, RoleStatus)
        self.assertEqual(r.role_id, "env-role")
        self.assertEqual(r.session_id, "sess-env")

    def test_conflict_between_marker_and_envelope_invalid_format(self):
        text = _make_review("agree", role="architect")
        r = extract_role_status(text, role_id="other-role")
        self.assertIsInstance(r, InvalidFormat)
        self.assertEqual(r.error_code, "invalid-format")
        self.assertTrue(r.parse_attempted)

    def test_session_conflict_invalid_format(self):
        text = _make_review("agree", session="sess-marker")
        r = extract_role_status(text, session_id="sess-diff")
        self.assertIsInstance(r, InvalidFormat)
        self.assertEqual(r.error_code, "invalid-format")

    def test_raw_text_hash_is_sha256_utf8(self):
        text = _make_review("agree")
        r = extract_role_status(text)
        expected_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.assertEqual(r.raw_text_hash, expected_hash)


# ---------------------------------------------------------------------------
# (c) TestExtractInvalidFormat
# ---------------------------------------------------------------------------

class TestExtractInvalidFormat(unittest.TestCase):
    """Every InvalidFormat branch produces an InvalidFormat result."""

    def test_no_status_line(self):
        text = "**Phase:** 2\n**Review:** rev-a1b2c3d4"
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)
        self.assertEqual(r.error_code, "invalid-format")

    def test_empty_text(self):
        r = extract_role_status("")
        self.assertIsInstance(r, InvalidFormat)

    def test_duplicate_status_lines(self):
        text = (
            "**Status:** agree\n**Status:** concerns\n"
            "**Phase:** 2\n**Review:** rev-a1b2c3d4\n"
        )
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_duplicate_phase_lines(self):
        text = (
            "**Status:** agree\n**Phase:** 2\n**Phase:** 3\n"
            "**Review:** rev-a1b2c3d4\n"
        )
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_duplicate_review_lines(self):
        text = (
            "**Status:** agree\n**Phase:** 2\n"
            "**Review:** rev-a1b2c3d4\n**Review:** rev-x9x9x9x9\n"
        )
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_invalid_status_value(self):
        text = ("**Status:** unknown-status\n**Phase:** 2\n**Review:** rev-a1b2c3d4")
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_invalid_phase_value(self):
        text = ("**Status:** agree\n**Phase:** 99\n**Review:** rev-a1b2c3d4")
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_invalid_review_id_format(self):
        r = extract_role_status(
            "**Status:** agree\n**Phase:** 2\n**Review:** bad-review-id"
        )
        self.assertIsInstance(r, InvalidFormat)

    def test_blocked_escalation_without_escalation_reason(self):
        text = _make_review("blocked-escalation")
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_non_blocked_with_escalation_reason(self):
        text = _make_review("agree", escalation="information-gap")
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_invalid_escalation_reason_infrastructure_error(self):
        text = _make_review("blocked-escalation", escalation="infrastructure-error")
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_malformed_role_id_numeric(self):
        text = (
            "**Status:** agree\n**Phase:** 2\n**Review:** rev-a1b2c3d4\n"
            "**Role:** 123bad"
        )
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_malformed_role_id_starts_uppercase(self):
        text = (
            "**Status:** agree\n**Phase:** 2\n**Review:** rev-a1b2c3d4\n"
            "**Role:** BadStart"
        )
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_malformed_session_id_underscores(self):
        text = (
            "**Status:** agree\n**Phase:** 2\n**Review:** rev-a1b2c3d4\n"
            "**Session:** sess_bad_id"
        )
        r = extract_role_status(text)
        self.assertIsInstance(r, InvalidFormat)

    def test_missing_required_marker_prefix(self):
        r = extract_role_status("Status: agree\nPhase: 2\nReview: rev-a1b2c3d4")
        self.assertIsInstance(r, InvalidFormat)


if __name__ == "__main__":
    unittest.main()
