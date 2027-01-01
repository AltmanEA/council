"""Guarantee-marker rule contract (PRESENCE-ONLY scanner, ACTIVATED).

Consensus sess-v3-sel-1-closure / BLG-sess-sel-1 registered the rule-id as a
stub; consensus sess-v3-sel-2-markers (operator approve of packet B;
consumer-event = first live-marker dogfood, operator Q2=C) activated it as a
presence-only scanner (precedent ca3-skipguard). Canon:
docs/spec/council-workspace/index.md §Guarantee Enforceability Marking. The predicate certifies token
PRESENCE on the §7.10 surfaces and guards against (ME) tokens under fallback
(operator Q2=A); it does NOT validate class correctness — that stays gated on
the BLG-sess-sel-2 deterministic code consumer. These tests lock the
activated contract, including the presence-only boundary (no
marker-vs-reality verdicts).
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check_protocol  # noqa: E402

_RULE = "guarantee-marker"


class TestRegistration(unittest.TestCase):
    def test_rule_group_registered(self):
        self.assertIn(_RULE, check_protocol.RULE_GROUPS)
        self.assertEqual(check_protocol.RULE_GROUPS[_RULE], {_RULE})

    def test_dispatch_special_cased_no_corpus(self):
        # Activated predicate takes root (like ca3-skipguard), not a corpus.
        self.assertIn((_RULE, check_protocol.check_guarantee_marker),
                      check_protocol.RULE_DISPATCH)

    def test_predicate_callable_with_root(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        findings = check_protocol.check_guarantee_marker(root)
        self.assertIsInstance(findings, list)

    def test_repo_run_clean(self):
        # The live repo satisfies the presence contract: marked protocol
        # carriers + marked live audit + pre-defer-annotated historical audits.
        root = os.path.join(os.path.dirname(__file__), "..")
        findings = [f for f in check_protocol.scan(root, rules=[_RULE])
                    if f["rule"] == _RULE]
        self.assertEqual(findings, [])


class TestPresenceFindings(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="gm-")
        self.addCleanup(shutil.rmtree, self.root, True)
        os.makedirs(os.path.join(self.root, "sessions", "sess-x"))
        os.makedirs(os.path.join(self.root, "draft"))

    def _write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def _preflight(self, token=""):
        return ("# draft\n- **Operator output.** Every start prints:\n"
                "  `PRE-FLIGHT · sess-x · pin:ok · proceed%s`\n" % token)

    def test_audit_missing_token_low(self):
        self._write("sessions/sess-x/selector-SEL-001.md",
                    "# Selector audit\ncall_id: SEL-001\n")
        findings = check_protocol.check_guarantee_marker(self.root)
        gm = [f for f in findings if f["rule"] == _RULE]
        self.assertEqual(len(gm), 1)
        self.assertEqual(gm[0]["severity"], "low")

    def test_pre_defer_audit_exempt(self):
        self._write("sessions/sess-x/selector-SEL-001.md",
                    "# Selector audit\n> guarantee_class: pre-defer\n")
        findings = [f for f in check_protocol.check_guarantee_marker(self.root)
                    if f["rule"] == _RULE]
        self.assertEqual(findings, [])

    def test_me_token_under_fallback_warns(self):
        self._write("sessions/sess-x/selector-SEL-001.md",
                    "# Selector audit\nguarantee_class: (ME) verified by runtime\n")
        findings = [f for f in check_protocol.check_guarantee_marker(self.root)
                    if f["rule"] == _RULE]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["severity"], "warning")

    def test_pp_token_clean(self):
        self._write("sessions/sess-x/selector-SEL-001.md",
                    "# Selector audit\nguarantee_class: (PP) — no independent"
                    " machine verifier — class states the call path in scope\n")
        findings = [f for f in check_protocol.check_guarantee_marker(self.root)
                    if f["rule"] == _RULE]
        self.assertEqual(findings, [])

    def test_preflight_missing_token_low(self):
        self._write("draft/index.md", self._preflight())
        findings = [f for f in check_protocol.check_guarantee_marker(self.root)
                    if f["rule"] == _RULE]
        self.assertTrue(any(f["severity"] == "low" for f in findings))

    def test_preflight_marked_clean(self):
        self._write("draft/index.md",
                    self._preflight(" (PP) — no independent machine verifier"
                                    " — class states the call path in scope"))
        findings = [f for f in check_protocol.check_guarantee_marker(self.root)
                    if f["rule"] == _RULE]
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
