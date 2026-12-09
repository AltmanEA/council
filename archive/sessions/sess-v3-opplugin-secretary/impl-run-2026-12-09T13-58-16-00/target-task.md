# Target Task — С7: тотальная таблица исходов (operator_dialog v2 «секретарь»)

## Goal
Add a **total outcome classifier** to the pure-Python core
`tools/operator_dialog_core.py`: a single deterministic function that, given
the observable facts of a finished model turn, returns exactly one branch of
`{ДИАЛОГ, АВТОПРОДОЛЖЕНИЕ, ЗАВЕРШЕНИЕ}` per the canonical ordered rule table of
the secretary spec (consensus `sess-v3-opplugin-secretary`, D1 + operator
amendment 2026-12-09). First-match-wins; rule 6 is a guaranteed fallback.

The classifier is **pure** (no I/O, no network, no OpenCode, no model call —
TS layer in С8 feeds it facts and executes the branch). The model-judge
(text request-to-operator signal) is computed by the TS side-session judge and
passed IN as a fact; the core never calls a model.

## Canonical rule table (order is normative — first match wins)
Inputs that drive rules, in order:
1. **request-to-operator (judge)** → ДИАЛОГ. Fact: `judge_verdict` — the
   side-session judge's classification of the final text. Recognised values
   (exact strings, RU): `"ДИАЛОГ"`, `"АВТОПРОДОЛЖЕНИЕ"`, `"ЗАВЕРШЕНИЕ"`.
   If `judge_verdict == "ДИАЛОГ"` → ДИАЛОГ (a text request/question to the
   operator always wins → dialogue, cheap reversible error).
2. **open waiting-window OR operator stop-word** → ДИАЛОГ. Facts:
   `awaiting` (bool) and `stop_word` (bool). If either is true → ДИАЛОГ.
3. **observable live-work signals** → АВТОПРОДОЛЖЕНИЕ (only while cap remains;
   the cap check is rule 4 which is checked BEFORE delivery, so here we only
   assert the signal, the cap is enforced by the caller via rule 4). Facts:
   `pending_permissions` (int ≥0), `unfinished_tools` (int ≥0),
   `active_step` (bool). If ANY is >0/true → АВТОПРОДОЛЖЕНИЕ.
   NOTE (probes OQ-2): there is NO `todowrite` tool for the model — the
   "todo" signal is replaced by pending-permissions + unfinished tool calls +
   active session.step. Do NOT key on a todo list.
4. **autocontinue cap / budget exhausted** → ЗАВЕРШЕНИЕ. Facts:
   `autocontinue_count` (int ≥0), `autocontinue_cap` (int ≥0),
   `elapsed_ms` (int ≥0), `budget_ms` (int ≥0). If
   `autocontinue_count >= autocontinue_cap` OR `elapsed_ms >= budget_ms`
   → ЗАВЕРШЕНИЕ. (Terminal loop state; ДИАЛОГ impossible here.)
5. **confirmed completion** → ЗАВЕРШЕНИЕ. Facts: `judge_verdict == "ЗАВЕРШЕНИЕ"`
   AND `finish_reason == "stop"`. Both required → ЗАВЕРШЕНИЕ. A completion
   claim alone (judge says ЗАВЕРШЕНИЕ but finish_reason != "stop") does NOT
   trigger rule 5 (anti-injection: free text alone never selects ЗАВЕРШЕНИЕ
   unless corroborated by the observable finish-reason).
6. **everything else (doubt, unknown signal, low confidence, suspected
   injection)** → ДИАЛОГ. Guaranteed fallback return.

**Cross-cutting anti-injection invariants (must be testable):**
- `judge_verdict == "АВТОПРОДОЛЖЕНИЕ"` does NOT by itself produce
  АВТОПРОДОЛЖЕНИЕ. АВТОПРОДОЛЖЕНИЕ arises ONLY from rule 3 (observable live
  work). A judge text claiming "continue" with no live-work signals must fall
  through to rule 6 → ДИАЛОГ.
- `judge_verdict == "ЗАВЕРШЕНИЕ"` does NOT by itself produce ЗАВЕРШЕНИЕ.
  ЗАВЕРШЕНИЕ arises ONLY from rule 4 (cap/budget) or rule 5 (judge ЗАВЕРШЕНИЕ
  AND finish_reason=="stop"). So ЗАВЕРШЕНИЕ is never derived from absence of a
  marker or from free text alone.

## Public contract (names exported from operator_dialog_core.py)
```
# Branch constants (exact RU strings):
BRANCH_DIALOG = "ДИАЛОГ"
BRANCH_AUTOCONTINUE = "АВТОПРОДОЛЖЕНИЕ"
BRANCH_COMPLETION = "ЗАВЕРШЕНИЕ"

# Rule numbers (int), for trace/diagnostics:
RULE_REQUEST_TO_OPERATOR = 1
RULE_AWAITING_OR_STOPWORD = 2
RULE_LIVE_WORK = 3
RULE_CAP_EXHAUSTED = 4
RULE_CONFIRMED_COMPLETION = 5
RULE_FALLBACK = 6

def classify_stop(facts: dict) -> dict:
    ...
```

`classify_stop(facts)` — one argument, a dict. Returns a dict:
```
{
  "branch": one of the three BRANCH_* strings,
  "rule":   int in 1..6  (the rule that fired),
  "signals": dict  # echo of the facts that caused the match (see below)
}
```

### Accepted `facts` keys (all optional; missing → neutral default)
- `judge_verdict`: str | None. One of `"ДИАЛОГ"`, `"АВТОПРОДОЛЖЕНИЕ"`,
  `"ЗАВЕРШЕНИЕ"`, or None/anything-else = unknown (does NOT match rules 1/5).
- `awaiting`: bool (default False).
- `stop_word`: bool (default False).
- `pending_permissions`: int ≥0 (default 0).
- `unfinished_tools`: int ≥0 (default 0).
- `active_step`: bool (default False).
- `autocontinue_count`: int ≥0 (default 0).
- `autocontinue_cap`: int ≥0 (default 0). **If cap == 0, treat cap as
  exhausted when count >= 0** i.e. a zero cap means autocontinue disabled →
  rule 4 fires (count >= cap with count defaulting 0 → 0>=0 True). This lets
  the caller disable autocontinue entirely via cap=0.
- `elapsed_ms`: int ≥0 (default 0).
- `budget_ms`: int ≥0 (default 0). **budget_ms == 0 means no time budget →
  rule 4 must NOT fire on the time clause** (special-case: only fire the time
  clause if `budget_ms > 0 and elapsed_ms >= budget_ms`).
- `finish_reason`: str | None (default None).

### Validation
- `facts` must be a dict → else `TypeError("facts must be dict")`.
- Integer fields (`pending_permissions`, `unfinished_tools`,
  `autocontinue_count`, `autocontinue_cap`, `elapsed_ms`, `budget_ms`): if
  present and not an `int` (bool is NOT accepted as int) or negative →
  `ValueError`. If present and a `float` that is non-integral → `ValueError`.
  A missing key uses its default and never raises.
- Bool fields (`awaiting`, `stop_word`, `active_step`): if present and not a
  `bool` → `ValueError`. (Strict: no truthy coercion.)
- `judge_verdict` / `finish_reason`: any type allowed; only the exact RU
  strings match rules; anything else is treated as "not matching" (never
  raises).

### `signals` echo (the facts that caused the rule to fire)
Return only the relevant subset so the decision-line can render it plainly:
- rule 1 → `{"judge_verdict": "ДИАЛОГ"}`
- rule 2 → `{"awaiting": <bool>, "stop_word": <bool>}` (the two facts)
- rule 3 → subset of live-work facts that are truthy, e.g.
  `{"pending_permissions": 2, "active_step": True}` (only the >0/true ones)
- rule 4 → `{"autocontinue_count": c, "autocontinue_cap": k}` when count-clause
  fired, or `{"elapsed_ms": e, "budget_ms": b}` when time-clause fired (if both,
  include all four).
- rule 5 → `{"judge_verdict": "ЗАВЕРШЕНИЕ", "finish_reason": "stop"}`
- rule 6 → `{}` (empty) or `{"judge_verdict": judge_verdict}` — leave `{}`.
  (Exact content of rule-6 signals is not asserted by tests beyond being a dict.)

### Ordering guarantees to test
- Rule 1 beats 2,3,4,5,6 (judge ДИАЛОГ + live work + cap exhausted → ДИАЛОГ).
- Rule 2 beats 3,4,5,6.
- Rule 3 beats 4,5,6 (live work wins over cap-exhausted? NO — see below).
  IMPORTANT precedence between 3 and 4: per spec the cap is the hard ceiling.
  Because the caller enforces the cap BEFORE sending the continue prompt, in
  the classifier we place rule 3 BEFORE rule 4 (matching spec listing order:
  3 then 4). BUT: if cap is exhausted, an АВТОПРОДОЛЖЕНИЕ outcome is
  meaningless (caller won't send it). Resolve this as: evaluate rules in the
  literal order 1→2→3→4→5→6. So with live work AND cap exhausted, rule 3
  fires first → АВТОПРОДОЛЖЕНИЕ. This is acceptable because the TS caller in
  С9 re-checks the cap (pre-increment under lock) and downgrades to rule 4 /
  ЗАВЕРШЕНИЕ before sending. **The classifier is a pure signal-to-branch map,
  not the policy enforcer.** Document this in the docstring. Tests assert the
  literal-order behavior: live-work + cap exhausted → АВТОПРОДОЛЖЕНИЕ (rule 3).

## Do NOT change
- Existing 7 public names (`OPERATOR_REQUEST_MARKER`, `parse_marker`,
  `build_result_block`, `gate_status_line`, `durable_response_path`,
  `write_durable_response`, `read_durable_response`) and their behavior.
- Module purity invariants: no `subprocess`, no `http`/`urllib`/`requests`,
  no `question_gate`, no OpenCode import, no `import time`/network. Pure
  stdlib `json/os/re` already imported is fine; the classifier must not add
  I/O. (The existing TestModulePurity must stay green.)
- Do NOT touch `.opencode/` TS plugin (that is С8).

## Whitelist (writable paths)
- `tools/operator_dialog_core.py` — EXISTING file, explicitly listed → writable
  (append the new constants + `classify_stop`; do not remove existing names).
- `tests/test_operator_dialog_core.py` — EXISTING file. Test Author MAY append
  new test classes for the classifier (explicitly permitted by this task);
  MUST NOT weaken/remove existing tests. Prefer a NEW file
  `tests/test_operator_dialog_classify_stop.py` to avoid editing the existing
  file; only append to the existing file if a shared helper is unavoidable.

## Test command
`python3 -m unittest tests.test_operator_dialog_classify_stop -v`
(and the existing suite must stay green:
`python3 -m unittest tests.test_operator_dialog_core -v`).

## Acceptance criteria
1. All three branches reachable; every rule 1..6 has ≥1 test; ordering
   precedence tests per rules above.
2. Anti-injection invariants tested: judge АВТОПРОДОЛЖЕНИЕ with no live-work →
   ДИАЛОГ (rule 6, not 3); judge ЗАВЕРШЕНИЕ without finish_reason=="stop" and
   cap not exhausted → ДИАЛОГ (rule 6, not 5).
3. cap==0 disables autocontinue (rule 4 fires on default count 0);
   budget_ms==0 never triggers the time clause.
4. Validation: non-dict facts → TypeError; negative / bool / non-integral
   float int-fields → ValueError; non-bool bool-fields → ValueError.
5. Return shape: `branch`, `rule`, `signals` keys present with correct types.
6. Existing core tests + purity tests stay green.
7. No new forbidden imports (TestModulePurity green).

## Notes
- Framework: unittest (repo convention). No pytest.
- This is step С7 of the secretary conveyor; С8 (TS wide detector) will call
  `classify_stop` — keep the contract stable and pure.
