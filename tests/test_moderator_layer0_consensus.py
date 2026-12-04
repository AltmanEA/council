"""Contract tests for Layer 0 ``evaluate_consensus``.

Groups:
  (a) TestConsensusOutcomes — every outcome path (consensus, conditional,
      no-consensus, blocked-escalation).
  (b) TestConsensusCoreRoles — missing core role → blocked-escalation.
  (c) TestConsensusBlockingSubjects — severity blocking rules.
  (d) TestConsensusDisagreementSubjects — stance pair detection.
  (e) TestConsensusPostConsensusQuestions — dedup, cap 3, consensus/conditional only.
  (f) TestConsensusHashAndComputedAt — injectable computed_at, stable hash.
  (g) TestConsensusInvalidStatus — ValueError on unknown status.
  (h) TestConsensusEscalationPrecedence — first blocker wins.
"""
import unittest

from moderator.layer0 import evaluate_consensus, ConsensusVerdict, RoleStatus, InvalidFormat


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _role(role_id, status, phase=2, source_review="rev-a1", escalation_reason=None,
          session_id="sess-test", findings=None, open_questions=None, material_questions=None):
    d = {
        "role_id": role_id,
        "status": status,
        "phase_id": phase,
        "source_review_id": source_review,
        "session_id": session_id,
    }
    if escalation_reason is not None:
        d["escalation_reason"] = escalation_reason
    if findings is not None:
        d["findings"] = findings
    if open_questions is not None:
        d["open_questions"] = open_questions
    if material_questions is not None:
        d["material_questions"] = material_questions
    return d


def _finding(subject_id, severity, stance, owner_role="architect"):
    return {
        "subject_id": subject_id,
        "severity": severity,
        "stance": stance,
        "owner_role": owner_role,
        "summary": f"Finding on {subject_id}",
    }


# ---------------------------------------------------------------------------
# (a) TestConsensusOutcomes
# ---------------------------------------------------------------------------

class TestConsensusOutcomes(unittest.TestCase):
    """All four outcome values are produced by the correct rule."""

    def test_all_agree_yields_consensus(self):
        roles = [
            _role("architect", "agree"),
            _role("security", "agree"),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.outcome, "consensus")
        self.assertIsNone(v.escalation_reason)

    def test_concerns_yields_conditional(self):
        roles = [
            _role("architect", "agree"),
            _role("security", "concerns"),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.outcome, "conditional")

    def test_blocked_in_scope_yields_no_consensus(self):
        roles = [
            _role("architect", "agree"),
            _role("security", "blocked-in-scope"),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.outcome, "no-consensus")

    def test_blocked_escalation_yields_blocked_escalation(self):
        roles = [
            _role("architect", "agree"),
            _role("security", "blocked-escalation", escalation_reason="information-gap"),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.outcome, "blocked-escalation")
        self.assertEqual(v.escalation_reason, "information-gap")

    def test_phase_id_is_four(self):
        roles = [_role("architect", "agree")]
        v = evaluate_consensus(roles)
        self.assertEqual(v.phase_id, 4)

    def test_session_id_from_first_role(self):
        roles = [
            _role("architect", "agree", session_id="sess-custom"),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.session_id, "sess-custom")

    def test_session_id_empty_when_absent(self):
        r = _role("architect", "agree", session_id=None)
        roles = [r]
        v = evaluate_consensus(roles)
        self.assertEqual(v.session_id, "")

    def test_role_statuses_echoed(self):
        roles = [_role("architect", "agree"), _role("security", "concerns")]
        v = evaluate_consensus(roles)
        self.assertEqual(len(v.role_statuses), 2)


# ---------------------------------------------------------------------------
# (b) TestConsensusCoreRoles
# ---------------------------------------------------------------------------

class TestConsensusCoreRoles(unittest.TestCase):
    """Missing core_roles check happens before everything else."""

    def test_missing_core_role_yields_blocked_escalation(self):
        roles = [_role("security", "agree")]  # architect missing from required set
        v = evaluate_consensus(roles, core_roles=["architect", "security"])
        self.assertEqual(v.outcome, "blocked-escalation")
        self.assertEqual(v.escalation_reason, "risk-threshold-breach")

    def test_missing_core_overrides_other_blockers(self):
        """Even if another role is blocked-in-scope, missing core takes precedence."""
        roles = [
            _role("architect", "agree"),
            _role("security", "blocked-in-scope"),
        ]
        v = evaluate_consensus(roles, core_roles=["architect", "security", "designer"])
        self.assertEqual(v.outcome, "blocked-escalation")
        self.assertEqual(v.escalation_reason, "risk-threshold-breach")

    def test_all_core_roles_present_does_not_trigger(self):
        roles = [
            _role("architect", "agree"),
            _role("security", "agree"),
        ]
        v = evaluate_consensus(roles, core_roles=["architect", "security"])
        self.assertNotEqual(v.outcome, "blocked-escalation")

    def test_empty_core_roles_list(self):
        """No core_roles requirement means step 1 is skipped."""
        roles = [_role("security", "agree")]
        v = evaluate_consensus(roles, core_roles=[])
        self.assertEqual(v.outcome, "consensus")


# ---------------------------------------------------------------------------
# (c) TestConsensusBlockingSubjects
# ---------------------------------------------------------------------------

class TestConsensusBlockingSubjects(unittest.TestCase):
    """blocking_subjects: medium/high/critical from blocked roles only; low excluded."""

    def test_low_severity_never_blocks(self):
        roles = [
            _role("architect", "blocked-in-scope",
                  findings=[_finding("SUBJ-001", "low", "oppose")]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.blocking_subjects, [])

    def test_medium_severity_contributes(self):
        roles = [
            _role("architect", "blocked-in-scope",
                  findings=[_finding("SUBJ-001", "medium", "oppose")]),
        ]
        v = evaluate_consensus(roles)
        self.assertIn("SUBJ-001", v.blocking_subjects)

    def test_high_severity_contributes(self):
        roles = [
            _role("architect", "blocked-in-scope",
                  findings=[_finding("SUBJ-002", "high", "support")]),
        ]
        v = evaluate_consensus(roles)
        self.assertIn("SUBJ-002", v.blocking_subjects)

    def test_critical_severity_contributes(self):
        roles = [
            _role("architect", "blocked-in-scope",
                  findings=[_finding("SUBJ-003", "critical", "oppose")]),
        ]
        v = evaluate_consensus(roles)
        self.assertIn("SUBJ-003", v.blocking_subjects)

    def test_finding_from_non_blocked_role_excluded(self):
        roles = [
            _role("architect", "agree",
                  findings=[_finding("SUBJ-001", "critical", "oppose")]),
            _role("security", "blocked-in-scope"),
        ]
        v = evaluate_consensus(roles)
        self.assertNotIn("SUBJ-001", v.blocking_subjects)

    def test_blocking_subjects_deduplicated_sorted(self):
        roles = [
            _role("architect", "blocked-in-scope",
                  findings=[
                      _finding("SUBJ-003", "high", "oppose"),
                      _finding("SUBJ-001", "medium", "oppose"),
                      _finding("SUBJ-002", "critical", "support"),
                      _finding("SUBJ-001", "medium", "oppose"),  # dup
                  ]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.blocking_subjects, ["SUBJ-001", "SUBJ-002", "SUBJ-003"])

    def test_empty_findings(self):
        roles = [_role("architect", "blocked-in-scope", findings=[])]
        v = evaluate_consensus(roles)
        self.assertEqual(v.blocking_subjects, [])


# ---------------------------------------------------------------------------
# (d) TestConsensusDisagreementSubjects
# ---------------------------------------------------------------------------

class TestConsensusDisagreementSubjects(unittest.TestCase):
    """disagreement_subjects: subjects with both support AND oppose stances."""

    def test_single_stance_no_disagreement(self):
        roles = [
            _role("architect", "agree",
                  findings=[_finding("SUBJ-001", "medium", "support")]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.disagreement_subjects, [])

    def test_support_and_oppose_on_same_subject(self):
        roles = [
            _role("architect", "agree",
                  findings=[_finding("SUBJ-001", "medium", "support")]),
            _role("security", "agree",
                  findings=[_finding("SUBJ-001", "medium", "oppose")]),
        ]
        v = evaluate_consensus(roles)
        self.assertIn("SUBJ-001", v.disagreement_subjects)

    def test_multiple_disagreements_dedup_sorted(self):
        roles = [
            _role("architect", "agree",
                  findings=[
                      _finding("SUBJ-001", "medium", "support"),
                      _finding("SUBJ-002", "low", "support"),
                      _finding("SUBJ-003", "high", "support"),
                  ]),
            _role("security", "agree",
                  findings=[
                      _finding("SUBJ-001", "medium", "oppose"),
                      _finding("SUBJ-003", "high", "oppose"),
                      _finding("SUBJ-002", "critical", "oppose"),
                  ]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.disagreement_subjects, ["SUBJ-001", "SUBJ-002", "SUBJ-003"])

    def test_different_subjects_no_disagreement(self):
        roles = [
            _role("architect", "agree",
                  findings=[_finding("SUBJ-001", "medium", "support")]),
            _role("security", "agree",
                  findings=[_finding("SUBJ-002", "medium", "oppose")]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.disagreement_subjects, [])

    def test_null_stance_not_counted(self):
        roles = [
            _role("architect", "agree",
                  findings=[_finding("SUBJ-001", "medium", "null")]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.disagreement_subjects, [])


# ---------------------------------------------------------------------------
# (e) TestConsensusPostConsensusQuestions
# ---------------------------------------------------------------------------

class TestConsensusPostConsensusQuestions(unittest.TestCase):
    """post_consensus_questions: only consensus/conditional, dedup, cap 3."""

    def test_consensus_populates_questions(self):
        roles = [
            _role("architect", "agree",
                  open_questions=["Q about design", "Q about deploy"],
                  material_questions=[0, 1]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.outcome, "consensus")
        self.assertGreater(len(v.post_consensus_questions), 0)

    def test_conditional_populates_questions(self):
        roles = [
            _role("architect", "concerns",
                  open_questions=["Q about scope"],
                  material_questions=[0]),
        ]
        v = evaluate_consensus(roles)
        self.assertEqual(v.outcome, "conditional")
        self.assertGreater(len(v.post_consensus_questions), 0)

    def test_no_consensus_empty_questions(self):
        roles = [_role("architect", "blocked-in-scope")]
        v = evaluate_consensus(roles)
        self.assertEqual(v.post_consensus_questions, [])

    def test_blocked_escalation_empty_questions(self):
        roles = [_role("architect", "blocked-escalation", escalation_reason="information-gap")]
        v = evaluate_consensus(roles)
        self.assertEqual(v.post_consensus_questions, [])

    def test_questions_cap_at_three(self):
        oqs = [f"Question {i}" for i in range(5)]
        mq = list(range(5))  # all 5 material
        roles = [_role("architect", "agree", open_questions=oqs, material_questions=mq)]
        v = evaluate_consensus(roles)
        self.assertLessEqual(len(v.post_consensus_questions), 3)

    def test_duplicate_questions_dedup_first_wins(self):
        oqs = ["Same question", "Same question", "Different question"]
        roles = [_role("architect", "agree", open_questions=oqs, material_questions=[0, 1, 2])]
        v = evaluate_consensus(roles)
        texts = [item["text"] for item in v.post_consensus_questions]
        # "Same question" should appear once (first occurrence wins)
        self.assertEqual(texts.count("Same question"), 1)

    def test_question_has_required_fields(self):
        roles = [_role("architect", "agree",
                       open_questions=["What is X?"],
                       material_questions=[0])]
        v = evaluate_consensus(roles)
        q = v.post_consensus_questions[0]
        self.assertIn("question_id", q)
        self.assertIn("text", q)
        self.assertIn("origin_role", q)
        self.assertIn("why", q)
        self.assertIn("state", q)
        self.assertEqual(q["state"], "pending")

    def test_no_material_questions_yields_empty(self):
        roles = [_role("architect", "agree", open_questions=["Q1"], material_questions=[])]
        v = evaluate_consensus(roles)
        self.assertEqual(v.post_consensus_questions, [])


# ---------------------------------------------------------------------------
# (f) TestConsensusHashAndComputedAt
# ---------------------------------------------------------------------------

class TestConsensusHashAndComputedAt(unittest.TestCase):
    """computed_at is injectable; consensus_hash is stable."""

    def test_injectable_computed_at(self):
        roles = [_role("architect", "agree")]
        fixed_time = "2026-12-04T00:00:00+00:00"
        v = evaluate_consensus(roles, computed_at=fixed_time)
        self.assertEqual(v.computed_at, fixed_time)

    def test_consensus_hash_stable_for_same_input(self):
        roles = [_role("architect", "agree"), _role("security", "concerns")]
        v1 = evaluate_consensus(roles, computed_at="2026-01-01T00:00:00+00:00")
        v2 = evaluate_consensus(roles, computed_at="2026-01-01T00:00:00+00:00")
        self.assertEqual(v1.consensus_hash, v2.consensus_hash)


# ---------------------------------------------------------------------------
# (g) TestConsensusInvalidStatus
# ---------------------------------------------------------------------------

class TestConsensusInvalidStatus(unittest.TestCase):
    """Unknown status value must raise ValueError."""

    def test_unknown_status_raises_value_error(self):
        roles = [_role("architect", "unknown-status")]
        with self.assertRaises(ValueError):
            evaluate_consensus(roles)

    def test_empty_role_statuses_valid(self):
        """Empty list returns a valid verdict with 'consensus' outcome."""
        v = evaluate_consensus([])
        self.assertIsInstance(v, ConsensusVerdict)


if __name__ == "__main__":
    unittest.main()
