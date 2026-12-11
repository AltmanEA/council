"""Tests for moderator.guards.precheck: check_ca2_locked_core and OverrideState."""

import unittest

from moderator.guards import PreCheckResult, check_ca2_locked_core, OverrideState


class TestPreCheckPassed(unittest.TestCase):
    """All 3 core roles present, no unauthorized — must pass."""

    def test_all_cores_present_passes(self):
        result = check_ca2_locked_core(["architect", "security", "designer"])
        self.assertTrue(result.passed)
        self.assertEqual(result.code, None)
        self.assertEqual(result.events, ["precheck.passed"])
        self.assertFalse(result.fallback_core)

    def test_extra_registered_roles_still_passes(self):
        result = check_ca2_locked_core(
            ["architect", "security", "designer", "operations"]
        )
        self.assertTrue(result.passed)
        self.assertEqual(result.events, ["precheck.passed"])
        self.assertFalse(result.fallback_core)


class TestMissingCoreRole(unittest.TestCase):
    """One or more core roles absent — must fail PROT.GATE.001, fallback=True."""

    def test_missing_one_core_role(self):
        result = check_ca2_locked_core(["architect", "security"])
        self.assertFalse(result.passed)
        self.assertEqual(result.code, "PROT.GATE.001")
        self.assertTrue(result.fallback_core)
        self.assertEqual(result.events, ["precheck.failed"])
        self.assertIn("designer", result.summary.lower())

    def test_missing_multiple_core_roles(self):
        result = check_ca2_locked_core(["security"])
        self.assertFalse(result.passed)
        self.assertTrue(result.fallback_core)
        self.assertEqual(result.code, "PROT.GATE.001")
        summary_lower = result.summary.lower()
        # Must name at least one of the missing cores (architect, designer)
        self.assertTrue(
            "architect" in summary_lower or "designer" in summary_lower,
            f"summary should name missing core, got: {result.summary}",
        )


class TestUnauthorizedRole(unittest.TestCase):
    """A role not in ALL_REGISTRY is present in locked set — must fail."""

    def test_unauthorized_role_fails(self):
        result = check_ca2_locked_core(
            ["architect", "security", "designer", "phantom-role"]
        )
        self.assertFalse(result.passed)
        self.assertEqual(result.code, "PROT.GATE.001")
        self.assertTrue(result.fallback_core)


class TestNoneInput(unittest.TestCase):
    """core_locked=None means missing/None → fail PROT.GATE.001, fallback=True."""

    def test_none_core_locked(self):
        result = check_ca2_locked_core(None)
        self.assertFalse(result.passed)
        self.assertEqual(result.code, "PROT.GATE.001")
        self.assertTrue(result.fallback_core)


class TestEmptyList(unittest.TestCase):
    """core_locked=[] is present but empty → all cores missing → fail."""

    def test_empty_list(self):
        result = check_ca2_locked_core([])
        self.assertFalse(result.passed)
        self.assertEqual(result.code, "PROT.GATE.001")
        self.assertTrue(result.fallback_core)
        self.assertFalse(result.fallback_core is False)   # guard against truthy falsy confusion

    def test_empty_set(self):
        result = check_ca2_locked_core(set())
        self.assertFalse(result.passed)
        self.assertEqual(result.code, "PROT.GATE.001")
        self.assertTrue(result.fallback_core)


class TestBadType(unittest.TestCase):
    """core_locked is a non-iterable type like int — predicate fault -> PROT.008."""

    def test_int_core_locked(self):
        result = check_ca2_locked_core(42)
        self.assertFalse(result.passed)
        self.assertEqual(result.code, "PROT.008")
        self.assertFalse(result.fallback_core)
        self.assertEqual(result.events, [])

    def test_str_core_locked(self):
        result = check_ca2_locked_core("architect")
        self.assertFalse(result.passed)
        self.assertEqual(result.code, "PROT.008")
        self.assertFalse(result.fallback_core)


class TestOverrideStateBasic(unittest.TestCase):

    def test_first_override_succeeds_with_cap_1(self):
        ostate = OverrideState(max_overrides_per_session=1)
        result = ostate.try_override(reason="urgent fix", operator_id="op-1")
        self.assertTrue(result)
        self.assertEqual(ostate.overrides, 1)
        self.assertIsNotNone(ostate.last_override)
        self.assertEqual(ostate.last_override["reason"], "urgent fix")
        self.assertEqual(ostate.last_override["operator_id"], "op-1")
        self.assertEqual(ostate.last_override["override_count"], 1)

    def test_second_override_denied_with_cap_1(self):
        ostate = OverrideState(max_overrides_per_session=1)
        ostate.try_override(reason="first", operator_id="op-1")
        result2 = ostate.try_override(reason="second", operator_id="op-2")
        self.assertFalse(result2)
        self.assertEqual(ostate.overrides, 1)  # still 1

    def test_override_count_attribute(self):
        ostate = OverrideState(max_overrides_per_session=1)
        self.assertEqual(ostate.override_count, 0)
        ostate.try_override(reason="x", operator_id="y")
        self.assertEqual(ostate.override_count, 1)


class TestPreCheckOverriddenEvent(unittest.TestCase):
    """When an override succeeds on a failing precheck, events include overridden."""

    def test_precheck_failed_then_override(self):
        ostate = OverrideState(max_overrides_per_session=1)
        result_fail = check_ca2_locked_core(["architect", "security"])  # missing designer
        self.assertFalse(result_fail.passed)
        self.assertEqual(result_fail.code, "PROT.GATE.001")
        self.assertTrue(result_fail.fallback_core)
        self.assertEqual(result_fail.events, ["precheck.failed"])

        # Now apply override
        applied = ostate.try_override(reason="missing designer in preview", operator_id="op-sre")
        self.assertTrue(applied)

        # The overridden event payload shape:
        self.assertEqual(ostate.last_override["reason"], "missing designer in preview")
        self.assertIn("operator_id", ostate.last_override)
        self.assertEqual(ostate.last_override["override_count"], 1)


class TestOverrideCapHigher(unittest.TestCase):
    """Override cap > 1 allows multiple overrides up to max."""

    def test_two_overrides_with_cap_2(self):
        ostate = OverrideState(max_overrides_per_session=2)
        self.assertTrue(ostate.try_override(reason="1", operator_id="a"))
        self.assertTrue(ostate.try_override(reason="2", operator_id="b"))
        self.assertFalse(ostate.try_override(reason="3", operator_id="c"))


class TestRecordPass(unittest.TestCase):
    def test_record_pass_increments_counter(self):
        ostate = OverrideState()
        self.assertEqual(ostate.passes, 0)
        ostate.record_precheck_pass()
        self.assertEqual(ostate.passes, 1)
        ostate.record_precheck_pass()
        self.assertEqual(ostate.passes, 2)


class TestPreCheckResultSlots(unittest.TestCase):
    """PreCheckResult uses __slots__ — verify it exists."""

    def test_has_slots(self):
        r = PreCheckResult(passed=False, code=None, events=[], summary="", fallback_core=False)
        with self.assertRaises(AttributeError):
            r.extra_field = "nope"   # slots disallow arbitrary attributes


if __name__ == "__main__":
    unittest.main()
