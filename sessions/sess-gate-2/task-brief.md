# Session Task Brief — Gate Window G, Session #2 (sess-gate-2)

---

## Provenance (mandatory, copied to consensus-doc header)

- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@9662fb7d
- **pin:** draft-freeze-1
- **arbiter:** v0.6.1@3d29792
- **backlog_id:** omit

### Session Goal

Audit the role-selection mechanism of the v2 draft engine — the Pre-Phase 0 advisory analyzer contract, the session-complexity-threshold rubric (C1–C3), and the task-brief template contract — for internal consistency, executability in fallback mode, and coherence with the protocol-core role-activation rules, using the frozen v2 engine (`draft-freeze-1`).

### Focus Areas

1. **Analyzer contract completeness** — Is the Pre-Phase 0 analyzer contract in `draft/index.md` (input/output schema `review-analyzer.json`, `core_locked` invariant, justification format) fully specified and executable by a fallback operator without code-Moderator?
2. **Complexity rubric (C1–C3) operability** — Are the qualitative indicators for Simple/Moderate/Complex decidable without counting, as mandated by the line-count rejection (consensus `sess-fix-complexity-criteria`)? Do the worked examples correctly classify against the rubric?
3. **Task-brief template contract** — Do the Provenance fields, `analyzer_enabled` tri-state omission semantics, and `ca3_skipped`/`ca3_skip_reason` fields cohere with the analyzer and CA-3 contracts?
4. **Analyzer ↔ threshold ↔ brief coupling** — Is the chain "classification → analyzer activation → roster" (threshold.md → index.md → task-brief) free of circular references, gaps, or contradictory default rules?
5. **Fallback executability** — Can a human operator follow the analyzer + threshold + template documents end-to-end without referring back to specs, and without silent ambiguity in the "omitted field = classification-default" state?

### Questionnaire per Role

**Architect:**
- Q1: Does the `core_locked: true` invariant in the analyzer schema correctly prevent role-exclusion recommendations, and is it consistent with protocol-core §Role Activation Tiers?
- Q2: Is the analyzer an artifact-generator (per `sess-council-role-selection`) or a protocol phase? Does the draft text hold this boundary consistently?

**Reliability & Security Specialist:**
- Q1: Can a misclassified task (Complex treated as Simple) silently skip the analyzer and thereby skip Extended expertise without any signal? What verify-and-signal covers this?
- Q2: Is the `ca3_skip_reason` enum (`simple | meta | operator`) jointly exhaustive with the threshold's skip paths, or is there an uncovered skip class?

**Human-Centric Designer:**
- Q1: Can an operator determine the correct `analyzer_enabled` value from the brief template alone, or does it force cross-reading threshold.md and index.md?
- Q2: Are the worked examples in threshold.md sufficient anchors for a first-time operator to classify a novel task?

**Operations Engineer (if activated):**
- Q1: Is the analyzer's two-artifact output (`review-analyzer.json` + `review-analyzer.md`) cheap enough to produce by hand per session, or does it invite skip-without-consequence?
- Q2: Is there an audit trail distinguishing "analyzer ran and recommended nothing" from "analyzer never ran"?

### Output Limits

- Maximum findings per role: **7**
- Maximum recommendations per role: **5**
- Maximum open questions per role: **3**
- Total output: **~200 lines** — brevity encouraged.

### Expected Discussion Rounds

- **up to 2 rounds** + targeted resolution if needed (Complex classification).

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `true`
  - Classification: Complex (C1 = cross-document mechanism audit spanning template/rubric/analyzer contract; C2 = advisory/reversible; C3 = multiple divergent perspectives on classification decidability expected).

- **enable_clarification_pass:** `true`
  - Mandatory for Complex classification.

- **ca3_skipped:** `false`
  - The clarification pass is intended and will run.

### Task Complexity Assessment

**Classification:** Complex

Rationale: cross-document audit of the role-selection mechanism spanning the analyzer contract, threshold rubric, and brief template; branching perspectives on classification decidability; advisory-only (no irreversible decisions, collection-mode).

### Analyzer Artifacts

To be produced by the Pre-Phase 0 analyzer:

- **review-analyzer.json** — `core_locked`, `self_assessed_complexity`, `extended_roles[]`, `timestamp`, `session_id`
- **review-analyzer.md** — justification per recommended Extended role (max 7 lines/role)

### Extended Role List (from analyzer or manual)

_To be filled after Pre-Phase 0 analyzer output._

---

## Subject List

- **SUBJ-001** `draft/index.md` §Pre-Phase 0 — Role Analyzer — analyzer contract, `core_locked` invariant, `review-analyzer.json` schema, §Base Roles / §Extended Roles tables
- **SUBJ-002** `draft/session-complexity-threshold.md` — C1–C3 rubric, classification rule, worked examples, Meta-task Exemption, Default Decision Rule
- **SUBJ-003** `draft/session-task-brief-template.md` — Provenance block, `analyzer_enabled` tri-state, `ca3_skipped`/`ca3_skip_reason` fields, Output Limits, Analyzer Settings section
- **SUBJ-004** `docs/spec/protocol-core/index.md` §Role Activation Tiers / §Role Activation Rules — canonical role-activation rules the draft mechanism must not contradict

## Additional Context / Constraints

- **No edits to `draft/` or `docs/` during this session.** Gate window G operates on a frozen engine; any defect found is recorded as a finding for a future fix session.
- **No doc/tools/backlog-manual edits** — collection mode only.
- **Pin immutability:** The engine pin `draft@9662fb7` / `draft-freeze-1` must not change between Phase 1 and consensus-doc. If `draft/` is edited, the session becomes `invalid` (arbiter-gate-rules rule 4).
- **Prior gate context:** gate #1 (`sess-gate-1`) audited the CA-3 / Clarification Round / Out-of-Scope extensions against protocol-core (completed, conditionally resolved, 0 gate-blocking). This session complements it by auditing the role-selection mechanism; avoid re-litigating gate-#1 findings except where the analyzer/CA-3 skip-guard boundary is directly in scope.
- **Expected verdict:** regular Consensus Verdict (no `purpose: rehearsal` marker); findings feed the post-series fix plan.

---

## Operator Answers (CA-3, brief v2 — authoritative amendments)

Pre-Phase 0 roster decision: Operations Engineer Extended role **ACCEPTED** (roster: Core 3 + Ops = 4). CA-3 pass ran 2026-11-29 (8 signals, 5 synthesized questions, 5 answers, 0 dismissed). Answers are authoritative at brief level:

- **Q1 (Architect) = A:** canonical specs (`docs/spec/protocol-core/index.md`) are the source of truth; divergence between frozen engine copy and specs is recorded as a finding (with boundary «template contract vs §Role Activation Tiers canon» and analyzer status artifact-generator vs phase judged against specs).
- **Q2 (R&S, Ops) = A:** a meaningful `review-analyzer.json` + `review-analyzer.md` pair (substantive justification, operator decision recorded) is sufficient audit-trail evidence that the analyzer ran; mechanical verification of «ran vs copied» is deferred to the code-Moderator era (future BLG candidate). Silent-skip detectability remains an audit question for the roles.
- **Q3 (HCD) = B:** baseline for rubric/template comprehensibility judgments is an **experienced** operator; the orchestrator-pre-filled state of this brief counts as legitimate context, not an audit defect.
- **Q4 (R&S) = B:** tri-state semantics of `ca3_skipped` (omitted ≠ explicit false) is **out of scope** — gate-#1 territory. Audit limited to analyzer contract / threshold rubric / brief template coupling; CA-3 fields touched only at the analyzer activation boundary where directly named.
- **Q5 (Ops) = A:** findings channel = this session's Task Findings / consensus-doc (gate-#1 precedent), transferred to the fix plan after the window; Project-Wide promotion not actively pursued (marks allowed only per Phase 5 rules, no cap pressure).
