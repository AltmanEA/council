# Consensus Document

MODE: operational/v2.0.0
- mode: operational
- worktree-path: /home/pn/projects/council
- engine: v2.0.0@0229e50
- arbiter: n/a (routine operational verification session, not a gate window)
- session: sess-switch-over-control (switch-over procedure step 7.4 control session)
- date: 2026-11-29

## Consolidation Progress
- Step 0 Inventory: ✓ expected 4 (brief roster: Core 3 + Operations Engineer), received 4
- Step 1 Normalize: ✓ 21 rows from 4 roles (matrix in Appendix A)
- Step 2 Dedup: ✓ 14 merged rows, 1 conflict (SUBJ-002 mirror mechanism) resolved in-round 3:1
- Step 3 Consensus: ✓ resolved (4/4 agree, no blocked, no opposing stances)
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: main body < 300 lines

## Decision

Adopt A-1 codification of the ADJUDICATION-1 bounded precedent as follows: canonical
precedent block in `arbiter-gate-rules.md` (§Precedents, five positive-MUST preconditions +
scope-boundary + one-line contrast warning, anchored to
`sessions/sess-gate-arbiter-1/consensus-doc.md` §ADJUDICATION-1); provenance-anchored mirror
in `rehearsal-plan.md` arbiter guidance (checklist rows incl. root-cause-evidence item);
register (do NOT apply) a dual-prefix rule-2 text-amendment candidate with review trigger;
housekeeping corrections of stale owner/anchor metadata in the same files; brief MODE-line
defect self-repaired in-session.

## Rationale

- **Convergent (4/4):** A-1 direction sound — converts uncodified arbiter discretion into
  bounded, mechanically applicable criteria; HCD's original critical (arbitrary-enforcement
  risk) closure confirmed valid provided codification lands with checklist ergonomics.
- **Convergent (3:1):** mirror mechanism = provenance-anchored copy + checklist in the plan
  (Architect/HCD/R&S Round 2; Ops maintained reference-only as recorded reservation — R&S
  shifted from reference-only to anchored-verbatim after Architect's anchor + HCD's utility
  contract, closing the drift concern).
- **Convergent (4/4):** positive MUST-invariants over negative carve-out (R&S), rendered as
  tick-box checklist (HCD), canonical prose preserved verbatim in the rules file (Architect);
  root-cause predicate requires a documented evidence artifact, not arbiter assertion (R&S).
- **Convergent (3:1):** precedent character = *retrospective application, prospective
  availability* (Architect formula; R&S "retrospective-only case-law"; Ops agreed on
  retrospective facts-binding, warned against mechanical invocation for materially different
  contexts — the five-conjunct bounds themselves prevent that).
- **Isolated but accepted (Ops):** rule-2 canonical MODE text is frozen-era
  (`dev-dogfood/...` only) — operational-mode sessions uncovered; folded into the registered
  amendment candidate (dual-prefix), status `pending-freeze`.

## Subjects with Outcomes

| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 arbiter-gate-rules.md rule-2 MODE-form treatment | Agreed | Canonical home = new §Precedents section; delimiter rule-text vs case-law; five positive-MUST preconditions + scope-boundary + contrast line; anchored to ADJUDICATION-1 |
| SUBJ-002 rehearsal-plan.md arbiter guidance | Conditionally Agreed | Mirror-now adopted (resolves sess-gate-arbiter-1 open question) as provenance-anchored checklist block; Ops reservation: prefers reference-only (recorded, not blocking) |
| SUBJ-003 rule-2 amendment candidate registration | Agreed | Registered not applied; scope broadened per Ops REC-2 to dual-prefix `dev-dogfood/*` ∪ `operational/v2.x.y@*`; sanction-scope question (MODE-form = remediable formatting) stated in candidate; review trigger added |

## Conflicts & Disagreements

- **SUBJ-002 mirror mechanism** (Round 1): Architect+HCD verbatim-mirror vs R&S
  reference-only. Resolved Round 2 by hybrid: single canonical block in
  `arbiter-gate-rules.md`; `rehearsal-plan.md` carries provenance-headered checklist block
  (keyword-mirrored, incl. root-cause-evidence row) with pointer to canonical — satisfies
  R&S single-authority-contract and HCD utility-contract; drift self-documented via anchors
  + git-diff review. **Ops dissent maintained** as `support`-stance reservation
  (lowest-cost alternative named: inline label + cross-reference only).
- No opposing stances on any subject; no blocked statuses; no escalation.

## Reservations

- **Operations Engineer (SUBJ-002):** reference-only mirroring is operationally cheaper
  under fallback (no include tooling); adopted hybrid accepted as consensus with higher
  maintenance cost consciously owned; if block grows, revisit.
- **Operations Engineer (framing):** future windows must re-examine facts; codified standing
  text must not be cited as binding outcome-authority for materially different contexts.
- **HCD (SUBJ-001):** interim dual-state gap (rule-2 lacks operational coverage until freeze
  applied) tracked at high severity; judged tolerable because the bounded precedent is
  already binding via the gate consensus-doc + registered dual-prefix candidate.

## Open Questions

- Next-freeze timing: does the dual-state gap remain tolerable until then? (R&S/HCD —
  operator-schedule question; escalation if a gate window opens before the freeze.)
- Repo-wide stale `/home/ea/` paths: bulk-clean deferred (beyond A-1 file scope; Ops).
- v3 code-Moderator feature request: include-directive / drift detector for mirrored blocks
  (Ops; BLG candidate).

## Material Questions (per role)

Round 2 answers absorbed in-session: HCD checklist/evidence MATERIAL closed by including
the evidence row in the checklist; Ops standing-vs-retrospective MATERIAL closed by the
"retrospective application, prospective availability" ruling; R&S handoff MATERIAL closed by
review-trigger in the candidate registration. Remaining union for the operator → Post-Council
Clarifications (below).

## Action Items

| # | Action | File(s) | Priority |
|---|--------|---------|----------|
| A1 | Add `## Precedents` section: ADJUDICATION-1 block — canonical bounded-precedent sentence (verbatim from gate consensus-doc) + five positive-MUST precondition lines + scope-boundary line + one-line contrast warning; provenance anchor; Owner-header correction (council/ master) | `arbiter-gate-rules.md` | high |
| A2 | Add arbiter-guidance subsection with provenance-headered checklist mirror (5 conditions + root-cause-evidence row + contrast note + canonical pointer); fix stale `/home/ea/` anchors | `rehearsal-plan.md` | high |
| A3 | Register rule-2 text-amendment candidate (status `pending-freeze`): dual-prefix canonical MODE + explicit sanction-scope statement; review trigger "next freeze or next council cycle, whichever first" | `rehearsal-plan.md` fix-plan area | high |
| A4 | Fix brief Provenance MODE line → `MODE: operational/v2.0.0` | `sessions/sess-switch-over-control/task-brief.md` | **done in-session** (self-repair, gate-3 A1 precedent) |
| A5 | Footer backlog mention + commit session artifacts atomically with A1–A3 edits | this doc + 2 files | — |

Project-scope items (operator APPROVE: 1 2 3 — promoted from Project-Wide Findings):

- Fallback sessions lack atomic multi-phase artifact creation (crash-resume gap) `scope: project · origin: sess-switch-over-control/reliability-security · review: review-reliability-security · subjects: SUBJ-001 · severity: medium · summary: Fallback sessions lack atomic multi-phase artifact creation (crash-resume gap) · impact: resume can mix stale interphase files with fresh consensus · hash: sha256:b6c0764a2fa0396ca76cb6d2a794f7fbdc85353e8b7fba59959d4a64706edb69`
- Engine-skeleton MODE/pin defect live: control session reproduced mode: bug `scope: project · origin: sess-switch-over-control/operations · review: review-operations · subjects: SUBJ-001 · severity: medium · summary: Engine-skeleton MODE/pin defect live: control session reproduced mode: bug · impact: every generated artifact re-incurs the adjudication tax · hash: sha256:b4a0cd17bd28487a241e9a87c0194e86fa6aa5abfed336b515e72c9fcd98a74f`
- Registered-not-enforced amendments carry dual-state transition risk class `scope: project · origin: sess-switch-over-control/reliability-security · review: review-reliability-security · subjects: SUBJ-003 · severity: medium · summary: Registered-not-enforced amendments carry dual-state transition risk class · impact: future amendments repeat today's registered-vs-enforced gap · hash: sha256:16731826c0591b161af3be667a53251facbb94b57983801baebdc3c7dc457636`

## Task Findings

- [high] Erosion attack surface at *engine root cause* conjunct — arbiter assertion alone
  stretchable; requires documented evidence artifact (R&S) → closed by A1 evidence row +
  MUST clauses.
- [high] Five simultaneous conditions in prose = mental-search burden; structure as tick-box
  checklist (HCD) → closed by A1/A2 checklist format.
- [high] Interim dual-state: rule-2 text covers only `dev-dogfood/*`; registered-not-applied
  candidate leaves operational coverage absent until freeze (HCD/R&S) → mitigated: precedent
  binding via gate consensus-doc + A3 dual-prefix candidate + review trigger.
- [high] Two-file placement without anchor = second-source-of-truth hazard (Architect) →
  closed by shared provenance anchors + copy-paste convention + git-diff review.
- [medium] Rule/case-law boundary blur inside arbiter-gate-rules.md — needs section
  delimiter (Architect) → `## Precedents` section.
- [medium] Negative carve-out language weaker than positive invariants (R&S) → MUST clauses.
- [medium] Registered-candidate handoff lacks process; ages without review (R&S) → review
  trigger in A3.
- [medium] Stale `/home/ea/council` anchors + stale `Owner:` headers (Ops) → A2/A1 in-scope
  housekeeping.
- [low] Control-session brief reproduced lowercase `mode:` defect of ADJUDICATION-1
  (Ops/HCD) → fixed in-session (A4); confirms A-2 skeleton fix still live (see P2).
- [info] Engine materialized from tag, pins consistent, artifact layout per v2 (Ops);
  bounded-precedent language well-scoped, exclusion clause clean (Architect/R&S); operator
  flow lean, no cognitive-load defect (HCD).

## Project-Wide Findings

- [ ] P1 · [medium] Fallback-mode sessions lack atomic multi-phase artifact creation —
  crash mid-phase leaves stale interphase files · why: any live session can resume into
  inconsistent state; audit flags, never resolves · approve/dismiss/defer? (R&S)
- [ ] P2 · [medium] Engine-skeleton MODE/pin defect still live: control session reproduced
  lowercase `mode:` unaided — A-2 skeleton snippet remains urgent · why: every generated
  artifact re-incurs the adjudication tax · approve/dismiss/defer? (Ops)
- [ ] P3 · [medium] Deferred regulatory changes (registered-not-enforced) carry dual-state
  transition risk generally; needs visible "registered-but-not-enforced" marker · why:
  future amendments repeat today's ambiguity · approve/dismiss/defer? (R&S)
- Cap ≤3 severity-first applied at capture review: 5 marks received (incl. 2 low: Architect
  two-file drift convention — resolved for this pair; R&S root-cause verification for any
  adaptive-rule extension); 3 retained above, 2 dismissed-excess (footer-logged).
- Operator gate verbs (2026-11-29): `APPROVE: 1 2 3` — all three retained marks promoted to
  `scope: project` Action Items (see §Action Items provenance runs).

## Post-Council Clarifications

- [ ] Q1 (R&S): Formal handoff process for `pending-freeze` amendment candidates — named
  trigger owner and escalation if stagnant beyond one council cycle? · why: prevents
  indefinite dual-state (today's SUBJ-003 ages silently) · Options: [A: WIP.md task + cycle
  check · B: BLG entry · C: none, rely on freeze ritual]
- [ ] Q2 (HCD): Should the contrast warning also be echoed verbatim in rehearsal-plan.md
  (beyond the checklist note) for discoverability, or canonical-home-only? · why: hurried
  arbiter may never open the rules file · Options: [A: echo one line · B: canonical-only,
  stay lean]
- [ ] Q3 (Ops): Are the A1–A3 edits within the operator-approved A-1 scope as scoped at Step
  2, or does the standing-framing sentence need a separately named approve? · why: approve
  grammar requires naming semantic objects · Options: [A: in-scope, named approve of
  changeset covers · B: separate approve for framing sentence]

## Escalation References

— None —

## Footer

Backlog: raised this session — BLG-sess-swi-1 (open), BLG-sess-swi-2 (open),
BLG-sess-swi-3 (open); BLG-sess-doc-* / BLG-sess-fix-* unchanged; resolved since previous
session: none. Gate marks: 5 marks received, 3 retained.

## Downgraded Critical Findings

— None this session (HCD's gate-window critical was closed in sess-gate-arbiter-1, not
downgraded; no new critical raised — HCD's interim-risk finding held at high).

## Clarification Supplement Log

Round 1 of 2 (`questionnaire_version: 1`; operator reply verbatim:
`APPROVE: 1 2 3 q1 c q2 b q3 a`; see `answers.md`).

- Answered: Q1 → C (R&S), Q2 → B (HCD), Q3 → A (Ops). Dismissed: none. Unresolved-archived: none.
- Project-Wide gate: P1/P2/P3 **APPROVED** (retained marks become `scope: project` action
  items via `tools/extract_project_findings.py`). Gate log: 5 marks received, 3 retained.

| Role | Subject | Pre | Post | Delta |
|---|---|---|---|---|
| Reliability & Security | SUBJ-003 | support-with-conditions | support / agree | unchanged — C consistent with retrospective-only case-law; A3 trigger sentence works as drafted; no new handoff needed |
| Human-Centric Designer | SUBJ-002 | support | support / agree | unchanged — B thins discoverability slightly; Примечание note suffices as lean pointer; residual hurried-reader risk acceptable under fallback |
| Operations Engineer | SUBJ-002/003 | support (2 reservations) | support / agree | unchanged — A resolves scope; reference-only + standing-invocation dissents persist as recorded |
| Architect | — | support | (not re-reviewed: no material question remained) | — |

No `VAL.amendment_contradiction` flags → no learning round 2. **Resolved (clarifications
exhausted)**, `supplement_rounds_used: 1`, `learning_complete: true`.

---

## Appendix A: Normalization Matrix (Step 1, 21 rows)

| Subject | Severity | Stance | Key Finding | Role |
|---|---|---|---|---|
| SUBJ-001 | medium | support | Rules file = canonical home; needs Precedents delimiter | Architect |
| SUBJ-001 | high | support | Root-cause conjunct stretchable without evidence requirement | R&S |
| SUBJ-001 | high | support | 5 conditions in prose = mental-search burden → checklist | HCD |
| SUBJ-001 | high | support | Two-file placement = 2SOT hazard without anchors | Architect |
| SUBJ-001 | medium | support | Negative carve-out weaker than MUST invariants | R&S |
| SUBJ-001 | low | support | Brief lowercase mode: self-replication of ADJUDICATION-1 disease | Ops |
| SUBJ-001 | medium | support | Rule-2 text knows only dev-dogfood prefix (frozen-era) | Ops |
| SUBJ-001 | low | support | Contrast warning line prevents misapplication creep | HCD |
| SUBJ-002 | medium | support | Mirror into plan (discoverability) + copy-paste identity | Architect |
| SUBJ-002 | medium | support | Reference-only to avoid second authoritative locus | R&S |
| SUBJ-002 | medium | support | Concrete checklist template with example row | HCD |
| SUBJ-002 | medium | support | Reference-only lowest ops cost (reservation) | Ops |
| SUBJ-002 | medium | support | Stale /home/ea anchors + Owner headers | Ops |
| SUBJ-003 | low | support | Register-not-apply correct; arbiter must not legislate twice | Architect |
| SUBJ-003 | high | support | Registered-not-applied dual-state needs marker/handoff | R&S |
| SUBJ-003 | low | support | Review trigger for aging candidate | R&S |
| SUBJ-003 | medium | support | Broaden candidate to dual-prefix MODE | Ops |
| [NO-SUBJ] | info | support | Engine/pins/layout verified correct end-to-end | Ops |
| [NO-SUBJ] | medium | support | Fallback crash-resume non-determinism (P1) | R&S |
| [NO-SUBJ] | info | support | Operator flow lean; transparency of adjudication matrix | HCD |
| SUBJ-001 | info | support | Bounded conjuncts tight; exclusion clause clean | Arch/R&S |
