"""Guarantee-marker rule registration contract (REGISTERED STUB).

Consensus sess-v3-sel-1-closure / BLG-sess-sel-1, canon
docs/spec/documentation-rules/index.md §7.10. The rule-id is registered with an
empty predicate; activation is gated on the BLG-sess-sel-2 code consumer. These
tests lock the *registration* contract so activation later is a fill-in, not a
redesign:

1. the group token is accepted by --rule (present in RULE_GROUPS/RULE_DISPATCH);
2. the predicate returns no findings (stub honesty — no fake audit coverage);
3. scan() runs the group without building a corpus and yields zero findings.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check_all  # noqa: E402

_RULE = "guarantee-marker"


class TestRegistration(unittest.TestCase):
    def test_rule_group_registered(self):
        self.assertIn(_RULE, check_all.RULE_GROUPS)
        self.assertEqual(check_all.RULE_GROUPS[_RULE], {_RULE})

    def test_dispatch_registered_with_predicate(self):
        self.assertIn((_RULE, check_all.check_guarantee_marker),
                      check_all.RULE_DISPATCH)

    def test_stub_predicate_returns_no_findings(self):
        # Stub honesty: empty body — never fake audit coverage (sel-1 class).
        self.assertEqual(check_all.check_guarantee_marker(None), [])

    def test_scan_accepts_group_token_no_corpus_no_findings(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        findings = check_all.scan(root, rules=[_RULE])
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
