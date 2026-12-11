# Refined prompt — Test Author v2 (iteration 2)

Defect found by orchestrator diff-review: Code Author introduced a harmful
special-case (budget_ms==0 suppresses the COUNT clause too), because the test
`test_budget_ms_zero_never_triggers_time_clause` was malformed — it set
`budget_ms: 0` WITHOUT a working cap, so the default `cap=0` made the count
clause true and the suite forced a hack.

Both contract invariants MUST hold and are only jointly satisfiable when the
time-clause test also carries a non-exhausted cap:
- (I1) cap==0 with count==0 (autocontinue disabled) → rule 4 ЗАВЕРШЕНИЕ.
- (I2) budget_ms==0 must never fire the TIME clause.

Fixes to tests/test_operator_dialog_classify_stop.py ONLY (no impl changes):
1. Fix `test_budget_ms_zero_never_triggers_time_clause`: change its facts to
   include `"autocontinue_cap": 9` (count defaults 0 → count-clause False),
   so it isolates the time clause: `{"elapsed_ms": 10**9, "budget_ms": 0,
   "autocontinue_cap": 9}` → expect rule 6 ДИАЛОГ (not rule 4).
2. ADD a regression test (e.g. in TestRuleFourCapExhausted)
   `test_budget_ms_zero_does_not_suppress_count_clause`:
   facts `{"autocontinue_count": 0, "autocontinue_cap": 0, "budget_ms": 0}`
   → expect branch ЗАВЕРШЕНИЕ, rule 4. This pins I1 and forbids the hack.

Do NOT weaken any other test. Re-run
`python3 -m unittest tests.test_operator_dialog_classify_stop -v`.
Report which tests now fail against the CURRENT implementation (expect the new
regression test to fail because of the hack — that is the desired red signal).
