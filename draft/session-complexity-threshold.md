# Task Complexity Threshold

Version: 0.9.1-draft
Status: draft
Origin: consensus `sess-council-role-selection` (2026-11-23), action items №2–3; criterion redesign per consensus `sess-fix-complexity-criteria` (2026-11-29, fix-list L32, operator mandate: complexity must not derive from line count); activation-notation unification per consensus `sess-fix-analyzer-auto` (2026-11-29, fix-list L33: `auto` value removed, field-absence = classification-default trigger)
Abstraction: operational
changelog-path: CHANGELOGS/fallback-mode.changes.md

> `MODE: dev-dogfood/v6@<pin>` — ЧЕРНОВИК v6, объект обсуждения, НЕ регламент. Ссылочная конвенция файлов движка: `docs/spec/council-workspace/index.md` §Engine Artifact Link Conventions.

Determines when to launch the advisory Role Analyzer (§Pre-Phase 0 in `index.md`) versus proceeding directly with Core-only roles. This criterion prevents unnecessary overhead for simple tasks while ensuring complex ones get extended expertise.

---

## Complexity Dimensions

A task's complexity is assessed across three independent dimensions.
Evaluate each by the **presence of qualitative indicators**, not counting.

| # | Dimension | Simple | Moderate | Complex |
|---|-----------|--------|----------|---------|
| C1 | Scope Type — nature of artifacts changed | Prose or fix within one document / module | Crosses boundaries: spec ↔ tooling ↔ docs; cross-worktree forward-port (revertible) | Alters protocol semantics, role definitions, or canonical rules |
| C2 | Decision Irreversibility — can the outcome be undone? | Fully reversible (add-only, rename, reword; revert of a forward-port) | Partially irreversible (delete/move of content with cross-references) | Irreversible (remove roles, alter consensus rules, modify canonical artifacts) |
| C3 | Branching Complexity — divergent perspectives to reconcile | Single decision path; no SUBJ-items needed | 1–2 divergent perspectives requiring reconciliation | 3+ divergent perspectives, or unresolved conflicts between perspectives |

**Classification rule:**

- All three Simple → class **Simple**. No analyzer needed. Skip to Phase 1.
- Any Complex → class **Complex**. Mandatory analyzer with Extended roles.
- Otherwise (any Moderate, none Complex) → class **Moderate**.
  Auto-launch advisory analyzer; operator may disable via flag.

**No aggregation overrides:** a single Moderate stays Moderate — complexity
means *depth*, not *breadth* (empirical resolution of sess-g-2 F5: the former
«2+ Moderate → Complex» produced a false Complex for a medium task).
Escalation beyond the rule is the operator's call (OP-1), not a formula.

**Simple-task predicate (the economy gateway):** a task qualifies for session
economy when it is classified Simple under this criterion. Consumers refer to
it as **Simple (per §Complexity Dimensions)** — the predicate is defined by
the classification result, never by checking individual dimensions, so future
redesigns of this table do not ripple into consumers.

### Worked Examples (from real sessions)

- **Simple** — `sess-rehearsal-2`: one procedural question, same pin, Core-only.
- **Moderate** — `sess-g-2`: validating a criterion against historical sessions,
  cross-references between draft and session artifacts.
- **Complex** — `sess-doc-council-conduct-audit`: audit of 5+ spec documents,
  6 roles, protocol-conformance questions.
- **Complex** — `sess-branch-version-strategy`: two version branches,
  switch-over semantics, multi-worktree strategy rules.

## Implementation: Tool Support

No tool computes the classification; the assessment is qualitative by design.
The following may inform the operator's view of scope (advisory, not blocking):

- `tools/check_forward_port.py` — indirectly indicates scope cross-worktree involvement.

Tool output is advisory only. Operator overrides always take precedence.

## Fallback Mode Classification

In fallback mode (no Moderator, no tool automation), the operator performs classification manually using the rubric above. The assessment must appear at the top of every session workspace before any subagents are launched.

### Manual Assessment Template

```markdown
## Task Complexity Assessment

**Classification:** Simple / Moderate / Complex — per §Complexity Dimensions (C1–C3)

Rationale: [one phrase, e.g. "single-file prose fix" / "cross-spec audit" / "meta-procedure"]

analyzer_enabled: true/false (optional — omitted invokes the Default Decision Rule; explicit value overrides classification)
Operator note: ...
```

## Meta-task Exemption

Per Operations Engineer position in `sess-council-role-selection`:

Meta-tasks (analyzing the procedure itself, dogfood gate sessions, process improvement reviews) should **NOT** trigger the role analyzer for Extended-roles unless explicitly required. Reasoning: recursive dependency — analyzing an analysis framework risks infinite regression in meta-evaluation loops.

Indicators of a meta-task (illustrative, not an exhaustive list): a dogfood
gate or rehearsal window session; a review of the protocol/procedure itself;
a documentation-only consistency audit. A task that changes concrete
protocol-level artifacts is NOT a meta-task.

Operator shall set `analyzer_enabled: false` for all meta-task sessions unless they concern concrete protocol-level changes (not procedural critique).

## Default Decision Rule

When the task brief omits `analyzer_enabled` (the classification-default state),
the rule below resolves it; an explicit `true` or `false` always overrides:

- **Simple** → `analyzer_enabled: false` (default)
- **Moderate** → `analyzer_enabled: true` (default, operator may reject)
- **Complex** → `analyzer_enabled: true` (mandatory unless operator explicitly disables with documented reason)

## Calibration

The former D4 axis (active role count) is kept as an empirical correlate only:
role count is an *output* of classification, never an input.

After 20–30 operational sessions, empirical calibration of the rubric is recommended:

1. Collect actual role activation patterns (correlate with C1–C3 classes).
2. Measure correlation between classifier predictions and post-session effectiveness (did extended roles help?).
3. Adjust the rubric indicators if false-positive rate > 20% or false-negative rate > 30%.

Report calibration results in a dedicated session (e.g., `sess-complexity-calibration-N`).
