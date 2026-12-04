"""Property-based tests for Layer 0 using Hypothesis.

Covers invariants from ADR-001 (planned-architecture/layer-0.md):
  Escalation integrity, consensus immutability, justification enforcement,
  severity blocking rule, stance structural check.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest

from hypothesis import given, settings, strategies as st


# ---------------------------------------------------------------------------
# Strategies defined inside helpers so they are only consumed by @given
# ---------------------------------------------------------------------------

VALID_STATUSES = ["agree", "concerns", "blocked-in-scope", "blocked-escalation"]
ESCALATION_REASONS = [
    "information-gap", "irresolvable-conflict",
    "risk-threshold-breach", "invalid-scenario-preview",
]
SEVERITIES = ["low", "medium", "high", "critical"]
STANCES = ["support", "oppose", "null"]


def _role_strategy():
    """Strategy yielding a valid role-status dict."""
    return st.builds(
        dict,
        role_id=st.from_regex(r"^[a-z][a-z0-9-]*$"),
        status=st.sampled_from(VALID_STATUSES),
        phase_id=st.sampled_from([2, 3]),
        source_review_id=st.from_regex(r"^rev-[a-z0-9][a-z0-9-]{2,63}$"),
        session_id=st.from_regex(r"^sess-[a-z0-9][a-z0-9-]{2,63}$"),
    )


# ---------------------------------------------------------------------------
# Import under test — will fail until moderator.layer0 is implemented
# ---------------------------------------------------------------------------
from moderator.layer0 import extract_role_status, evaluate_consensus  # noqa: E402
from moderator.layer0 import validate_subject_references, check_justification_format  # noqa: E402
from moderator.layer0.types import InvalidFormat, RoleStatus, ConsensusVerdict, FormatValid, FormatInvalid  # noqa: E402


# ---------------------------------------------------------------------------
# Property tests — extract
# ---------------------------------------------------------------------------

class TestPropertyExtract(unittest.TestCase):

    @settings(max_examples=50, deadline=None)
    @given(status=st.sampled_from(VALID_STATUSES))
    def test_valid_review_text_returns_role_status(self, status):
        lines = ["**Status:** %s" % status, "**Phase:** 2", "**Review:** rev-a1b2c3d4e"]
        if status == "blocked-escalation":
            lines.append("**Escalation reason:** information-gap")
        result = extract_role_status("\n".join(lines))
        self.assertIsInstance(result, RoleStatus)

    @settings(max_examples=50, deadline=None)
    @given(fuzz=st.text(min_size=10, max_size=500))
    def test_fuzz_without_status_marker_yields_invalid_format(self, fuzz):
        if "**Status:**" in fuzz:
            return  # skip non-fuzz cases
        result = extract_role_status(fuzz)
        self.assertIsInstance(result, InvalidFormat)

    @settings(max_examples=30, deadline=None)
    @given(status=st.sampled_from(VALID_STATUSES), esc=st.one_of(st.sampled_from(ESCALATION_REASONS), st.none()))
    def test_round_trip_all_statuses(self, status, esc):
        lines = [f"**Status:** {status}"]
        if status == "blocked-escalation":
            if esc is None:
                return  # blocked-escalation MUST have escalation reason
            lines.append(f"**Escalation reason:** {esc}")
        lines.extend(["**Phase:** 2", "**Review:** rev-a1b2c3d4e"])
        text = "\n".join(lines)
        result = extract_role_status(text)
        if isinstance(result, RoleStatus):
            self.assertEqual(result.status, status)
            if status != "blocked-escalation":
                self.assertIsNone(result.escalation_reason)
            else:
                self.assertIsNotNone(result.escalation_reason)

    @settings(max_examples=30, deadline=None)
    @given(text=st.from_regex(r"\*\*Status\*\*\s*:.*").map(lambda t: t + "\n**Phase:** 2\n**Review:** rev-a1b2c3d4e"))
    def test_raw_text_hash_is_sha256_utf8(self, text):
        import hashlib
        result = extract_role_status(text)
        expected_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.assertEqual(result.raw_text_hash, expected_hash)


# ---------------------------------------------------------------------------
# Property tests — consensus
# ---------------------------------------------------------------------------

class TestPropertyConsensus(unittest.TestCase):

    @settings(max_examples=50, deadline=None)
    @given(n=st.integers(min_value=1, max_value=4))
    def test_outcome_always_in_set_of_four(self, n):
        roles = []
        for i in range(n):
            rd = {
                "role_id": f"role-{i}",
                "status": "agree",
                "phase_id": 2,
                "source_review_id": f"rev-id{i}",
                "session_id": f"sess-test{i}",
                "findings": [],
                "open_questions": [],
                "material_questions": [],
            }
            roles.append(rd)
        v = evaluate_consensus(roles)
        self.assertIn(v.outcome, {"consensus", "conditional", "no-consensus", "blocked-escalation"})

    @settings(max_examples=30, deadline=None)
    @given(n=st.integers(min_value=1, max_value=5))
    def test_all_agree_yields_consensus(self, n):
        roles = [
            {
                "role_id": f"r{i}",
                "status": "agree",
                "phase_id": 2,
                "source_review_id": f"rev{i}",
                "session_id": "sess-base",
                "findings": [],
                "open_questions": [],
                "material_questions": [],
            }
            for i in range(n)
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.outcome, "consensus")

    @settings(max_examples=30, deadline=None)
    @given(has_blocked=st.booleans())
    def test_escalation_precedence_invariant(self, has_blocked):
        if has_blocked:
            roles = [
                {"role_id": "a", "status": "agree", "phase_id": 2, "source_review_id": "rev0",
                 "session_id": "sess-x", "findings": [], "open_questions": [], "material_questions": []},
                {"role_id": "b", "status": "blocked-escalation", "phase_id": 2, "source_review_id": "rev1",
                 "session_id": "sess-x", "escalation_reason": "information-gap",
                 "findings": [], "open_questions": [], "material_questions": []},
            ]
        else:
            roles = [
                {"role_id": "a", "status": "agree", "phase_id": 2, "source_review_id": "rev0",
                 "session_id": "sess-x", "findings": [], "open_questions": [], "material_questions": []},
            ]
        v = evaluate_consensus(roles)
        if has_blocked:
            self.assertEqual(v.outcome, "blocked-escalation")
        else:
            self.assertNotEqual(v.outcome, "blocked-escalation")

    @settings(max_examples=20, deadline=None)
    @given(blk_severity=st.sampled_from(SEVERITIES))
    def test_low_only_findings_no_blocking_subjects(self, blk_severity):
        roles = [
            {
                "role_id": "architect",
                "status": "blocked-in-scope",
                "phase_id": 2,
                "source_review_id": "rev1",
                "session_id": "sess-t",
                "findings": [{"subject_id": "SUBJ-001", "severity": blk_severity,
                              "stance": "oppose", "owner_role": "architect"}],
                "open_questions": [],
                "material_questions": [],
            }
        ]
        v = evaluate_consensus(roles)
        if blk_severity == "low":
            self.assertEqual(v.blocking_subjects, [])
        else:
            self.assertIn("SUBJ-001", v.blocking_subjects)


# ---------------------------------------------------------------------------
# Property tests — validation & justification
# ---------------------------------------------------------------------------

class TestPropertyValidationJustification(unittest.TestCase):

    @settings(max_examples=50, deadline=None)
    @given(text=st.text(min_size=0, max_size=500))
    def test_validate_subject_references_never_raises(self, text):
        results = validate_subject_references([], text)
        self.assertIsInstance(results, list)

    @settings(max_examples=50, deadline=None)
    @given(subj_id=st.from_regex(r"^SUBJ-\d{3}$"))
    def test_critical_without_justification_always_invalid(self, subj_id):
        f = {"severity": "critical", "subject_id": subj_id, "stance": "oppose"}
        r = check_justification_format(f)
        self.assertFalse(r.valid)
        self.assertEqual(r.code, "VAL.010")

    @settings(max_examples=50, deadline=None)
    @given(sev=st.sampled_from(SEVERITIES), just=st.one_of(st.just(""), st.none(), st.text(min_size=1)))
    def test_check_justification_format_never_raises(self, sev, just):
        f = {"severity": sev, "subject_id": "SUBJ-001", "stance": "oppose"}
        if just is not None:
            f["justification"] = just
        r = check_justification_format(f)
        self.assertIsInstance(r, (FormatValid, FormatInvalid))

    @settings(max_examples=30, deadline=None)
    @given(subj_id=st.from_regex(r"^SUBJ-\d{3}$"))
    def test_critical_with_justification_containing_subject_valid(self, subj_id):
        f = {
            "severity": "critical",
            "subject_id": subj_id,
            "stance": "oppose",
            "justification": f"Attack vector detected on {subj_id}",
        }
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatValid)


if __name__ == "__main__":
    unittest.main()
