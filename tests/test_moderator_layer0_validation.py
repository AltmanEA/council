"""Contract tests for Layer 0 ``validate_subject_references`` and ``check_justification_format``.

Groups:
  (a) TestValidateSubjectReferences — VALID/INVALID branches, dedup, empty text.
  (b) TestCheckJustificationFormat — VAL.010, VAL.011, valid paths.
"""
import unittest

from moderator.layer0 import validate_subject_references, check_justification_format
from moderator.layer0.types import ValidationResult, FormatValid, FormatInvalid


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _subjects(ids):
    return [{"subject_id": sid} for sid in ids]


def _finding(severity="medium", justification=None, subject_id="SUBJ-001"):
    f = {"severity": severity, "subject_id": subject_id, "stance": "oppose"}
    if justification is not None:
        f["justification"] = justification
    return f


# ---------------------------------------------------------------------------
# (a) TestValidateSubjectReferences
# ---------------------------------------------------------------------------

class TestValidateSubjectReferences(unittest.TestCase):
    """Reference validation: existing tokens pass, missing tokens fail."""

    def test_existing_token_valid(self):
        subjects = _subjects(["SUBJ-001", "SUBJ-002"])
        results = validate_subject_references(subjects, "See SUBJ-001 here")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].subject_id, "SUBJ-001")
        self.assertTrue(results[0].valid)
        self.assertEqual(results[0].code, "VAL.000")
        self.assertIsNone(results[0].severity)

    def test_missing_token_invalid(self):
        subjects = _subjects(["SUBJ-001"])
        results = validate_subject_references(subjects, "Refer to SUBJ-099")
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].valid)
        self.assertEqual(results[0].code, "VAL.001")

    def test_multiple_distinct_tokens(self):
        subjects = _subjects(["SUBJ-001", "SUBJ-003"])
        text = "Mention SUBJ-001 and SUBJ-002 and SUBJ-003"
        results = validate_subject_references(subjects, text)
        ids = [r.subject_id for r in results]
        self.assertEqual(sorted(ids), ["SUBJ-001", "SUBJ-002", "SUBJ-003"])
        self.assertTrue(results[0].valid)   # SUBJ-001 exists
        self.assertFalse(results[1].valid)  # SUBJ-002 missing
        self.assertTrue(results[2].valid)   # SUBJ-003 exists

    def test_duplicates_collapsed(self):
        subjects = _subjects(["SUBJ-001"])
        text = "SUBJ-001 appears again SUBJ-001"
        results = validate_subject_references(subjects, text)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].subject_id, "SUBJ-001")

    def test_no_tokens_returns_empty(self):
        subjects = _subjects(["SUBJ-001"])
        results = validate_subject_references(subjects, "no references at all")
        self.assertEqual(results, [])

    def test_empty_text(self):
        subjects = _subjects(["SUBJ-001"])
        results = validate_subject_references(subjects, "")
        self.assertEqual(results, [])

    def test_odd_text_no_raise(self):
        subjects = _subjects(["SUBJ-001"])
        results = validate_subject_references(subjects, "<<<garbage>>> SUBJ-abc <<<garbage>>>")
        self.assertIsInstance(results, list)
        self.assertEqual(results, [])  # no valid SUBJ-\d{3} pattern

    def test_result_check_field(self):
        subjects = _subjects(["SUBJ-001"])
        results = validate_subject_references(subjects, "see SUBJ-001")
        self.assertEqual(results[0].check, "subject-reference")

    def test_result_message_present(self):
        subjects = _subjects(["SUBJ-001"])
        r = validate_subject_references(subjects, "see SUBJ-001")[0]
        self.assertIsInstance(r.message, str)
        self.assertGreater(len(r.message), 0)

    def test_order_preserved(self):
        subjects = _subjects(["SUBJ-003"])
        text = "See SUBJ-002 then SUBJ-001 then SUBJ-003"
        results = validate_subject_references(subjects, text)
        self.assertEqual(len(results), 3)
        self.assertEqual([r.subject_id for r in results],
                         ["SUBJ-002", "SUBJ-001", "SUBJ-003"])


# ---------------------------------------------------------------------------
# (b) TestCheckJustificationFormat
# ---------------------------------------------------------------------------

class TestCheckJustificationFormat(unittest.TestCase):
    """Justification format: critical requires non-empty justification mentioning subject_id."""

    def test_non_critical_always_valid(self):
        f = _finding(severity="low", justification="irrelevant")
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatValid)
        self.assertTrue(r.valid)

    def test_critical_no_justification_invalid(self):
        f = _finding(severity="critical", justification=None)
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatInvalid)
        self.assertFalse(r.valid)
        self.assertEqual(r.code, "VAL.010")

    def test_critical_empty_string_justification_invalid(self):
        f = _finding(severity="critical", justification="")
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatInvalid)
        self.assertEqual(r.code, "VAL.010")

    def test_critical_whitespace_only_invalid(self):
        f = _finding(severity="critical", justification="   ")
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatInvalid)
        self.assertEqual(r.code, "VAL.010")

    def test_critical_justification_missing_key_invalid(self):
        f = _finding(severity="critical")  # no justification key
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatInvalid)
        self.assertEqual(r.code, "VAL.010")

    def test_critical_with_valid_justification_valid(self):
        f = _finding(severity="critical", justification="Failure mode: injection into SUBJ-001")
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatValid)
        self.assertTrue(r.valid)

    def test_critical_without_subject_id_reference_invalid(self):
        f = _finding(severity="critical", justification="Some risky thing")
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatInvalid)
        self.assertEqual(r.code, "VAL.011")

    def test_critical_subject_id_in_justification_valid(self):
        f = _finding(severity="critical", justification="SUBJ-001 is vulnerable to attack",
                     subject_id="SUBJ-001")
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatValid)

    def test_medium_severity_optional_justification(self):
        f = _finding(severity="medium")  # no justification
        r = check_justification_format(f)
        self.assertIsInstance(r, FormatValid)
        self.assertTrue(r.valid)

    def test_validation_result_carry_fields(self):
        f = _finding(severity="critical", justification=None)
        r = check_justification_format(f)
        self.assertEqual(r.check, "justification-format")
        self.assertIsNotNone(r.code)
        self.assertIsInstance(r.message, str)


if __name__ == "__main__":
    unittest.main()
