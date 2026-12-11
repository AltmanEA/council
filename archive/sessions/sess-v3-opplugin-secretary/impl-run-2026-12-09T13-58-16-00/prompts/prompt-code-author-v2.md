# Refined prompt — Code Author v2 (iteration 2)

Remove the harmful special-case introduced in v1. In
`tools/operator_dialog_core.py`, inside `classify_stop`, the Rule 4 block
currently reads:

```python
    if "budget_ms" in facts and budget_ms == 0:
        count_fired = False
        time_fired = False
    else:
        count_fired = autocontinue_count >= autocontinue_cap
        time_fired = budget_ms > 0 and elapsed_ms >= budget_ms
```

This is WRONG: it suppresses the COUNT clause (autocontinue cap) when
budget_ms==0, letting a cap-disabled turn fall through to АВТОПРОДОЛЖЕНИЕ.

Replace with the literal contract (only the time clause carries the
budget_ms>0 guard; the count clause is always literal):

```python
    count_fired = autocontinue_count >= autocontinue_cap
    time_fired = budget_ms > 0 and elapsed_ms >= budget_ms
```

Also fix the now-misleading comment above it: budget_ms==0 disables ONLY the
time clause (the `budget_ms > 0` guard); the count clause `autocontinue_count
>= autocontinue_cap` always applies (cap==0 with count 0 → autocontinue
disabled → rule 4 fires).

Do not change anything else. Do not touch tests. Then run:
`python3 -m unittest tests.test_operator_dialog_classify_stop -v` (expect 44 OK)
and `python3 -m unittest tests.test_operator_dialog_core -v` (expect 65 OK).
