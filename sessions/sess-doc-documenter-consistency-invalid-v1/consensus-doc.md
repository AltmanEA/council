# Consensus Document — Documenter Documentation Consistency & Completeness

## Provenance
- worktree-path: /home/pn/projects/council-dev
- mode: dev-dogfood
- engine: draft@808d5bb (tag draft-rehearsal-1)
- session-id: sess-doc-documenter-consistency
- status: invalid (superseded by sess-doc-documenter-consistency-v2; operator decision 2026-11-27)
- invalid-reason: orchestrator skipped mandatory Pre-Phase 0 (Role Analyzer, no artifacts) and
  CA-3 Clarification Pass on a Complex task via misclassification as "meta-task"; skip guards do
  not apply (not Simple, not a procedure-analysis meta task). Brief fields were never validated
  before Phase 1.

## Procedural Findings (about the protocol itself — dogfood product of this session)
- [high] CA-3 skip-guard trusts the orchestrator's meta-classification unchecked: a single wrong
  brief field disables the mandatory pre-council clarification pass and no role/arbiter catches it
  (roles receive the already-final brief). Project-Wide: no pre-Phase-1 validation of brief fields
  (complexity vs enable_clarification_pass vs analyzer_enabled consistency).
- [medium] Role Analyzer contract has no enforcement step: nothing in the fallback flow verifies
  review-analyzer.json / review-analyzer.md exist when analyzer_enabled ≠ false, and no artifact
  records the operator's accept/reject decision when the orchestrator self-authorizes the roster.

## Decision
The Documenter documentation contour is internally coherent at the principle level
but carries **26 confirmed defect instances in six clusters**, all residues of the
2026-11-19 concept revision and 2026-11-27 Spec+Guide migration. The fix set is a
two-track remediation: **Track D** (documentation, via Documentation Worker after
operator approve) and **Track T** (implementation files: check_all.py, archived
tools — outside Documenter scope, ordinary commits). No single atomic changeset can
span both (AGENTS.md §1.6 boundary); the single-commit invariant applies per logical
update, not per track.

## Rationale
- Convergent (all 4 roles): the vendor-patch subgraph (`record_vendor_patch.py`,
  `vendor-integrity` rule, `defaults/translation.lock` refs,
  `documenter/artifacts/translation/patches/`) is dead-in-code but live-in-prose —
  a coherent silent-failure chain (R&S critical, confirmed by Architect + Ops grep:
  zero external invokers).
- Convergent (3+ roles): `docs/en/`+`docs/ru/` residue is systemic — archive guard,
  check_all.py constants, SKILL.md L61, ru-legacy index — presenting retired paths
  as live convention.
- Convergent (4 roles): four surviving-tooling inventories disagree (AGENTS.md §1.7
  lists 6 vs ~13 operational); recurrence proven by git history → canonicalize.
- Convergent (3 roles): Approval Card template duplicated with drift (8 vs 7 fields;
  retired `translation` still a live Category value).
- Convergent (3 roles): "single-commit invariant" over-claimed — index.md L74 asserts
  a heuristic that does not exist.

## Subjects with Outcomes
| Subject | Status | Outcome |
|---|---|---|
| SUBJ-001 principles/loop/contract consistency | Conditionally agreed | phantom-claim fix (single-commit) + tier-4 kept provisionally |
| SUBJ-002 retired-machinery dangling refs | Agreed | Clusters 1+2 remediated as below |
| SUBJ-003 tooling inventory completeness | Agreed | Option B: tools/README.md canonical, others pointer |
| SUBJ-004 contract-anchor resolvability | Agreed | docmeta re-anchor §7.2; card_contract documented; vendor anchors removed with Track T |
| SUBJ-005 operator guide faithfulness | Conditionally agreed | add Archive:-line note; RU-glossary note; missing guide-archive guard deferred |
| SUBJ-006 archive dual-layer convention | Agreed | guard REWRITTEN (not deleted); changelog-path fixed; single layout source |
| SUBJ-007 SKILL.md alignment | Agreed | card canonical form + `translation` enum removed + stale paths fixed |

## Conflicts & Disagreements
1. **Approval Card canonical home** — Architect: concept spec `index.md` owns the
   template; HCD: SKILL.md step-(5) owns it (operator-visible artifact; usability
   argument); R&S neutral. Not resolvable by §2.7 (no tier covers it). **→ Operator
   decision Q1.**
2. **`docs/en/` constants in check_all.py** — R&S: strip (no host ships legacy
   layout); Ops: annotate only (conditionally dead; host dist may carry legacy tree
   — unconfirmed). **→ Operator decision Q2.**
3. Minor: vendor-cluster severity (R&S/Architect critical vs. converged high after
   Ops's "no external invokers" evidence bounds the blast radius) — resolved as HIGH
   with critical-level urgency for Track T ordering.
4. Minor: single-commit gap (Architect: "medium completeness gap, risk #2 partly
   covers" vs R&S: "phantom claim must be corrected") — compatible, merged into C-3.

## Reservations
- **Architect:** concerns until landing plan respects the §1.6 write-rule boundary
  (docs vs tools tracks); resolved by the two-track decision above.
- **R&S:** agrees once C-1…C-6 land (explicit pre-commitment in round 1).
- **HCD:** RU guide must gain the `Archive:`-line concept before the next guide-facing
  release (workflow gap for RU-first operator).
- **Ops:** pointer-to-canonical must carry a freshness marker to avoid stale-pointer
  rot; dist/RUNBOOK host-compat question open (see Q2).

## Open Questions
1. Does any deployed host still ship a `docs/en/` legacy tree (dist migration
   status)? Gates the Q2 ruling's safety.
2. Should a `docs/guide/archive/` guard file exist to mirror
   `docs/spec/archive/index.md` (HCD; none exists today)?
3. Is the §2.7 tier-4 clause ("tool mechanics only") retained after the Card is
   canonized (Architect: yes, provisionally)?

## Material Questions (per role)
- Architect round-1 OQ1/OQ2 answered in-session (guard rewrite; vendor retire) —
  none material remaining.
- R&S: all three material OQs answered — none material remaining.
- HCD: OQ3 (glossary entry for Approval Card) self-resolved as deferred; Q1 remains.
- Ops: host-compat OQ remains (Q2).
→ Union for questionnaire: 2 questions (below).

## Action Items
| # | Action | Owner | Priority |
|---|---|---|---|
| A-1 | **Track T:** remove `vendor-integrity` from check_all.py RULE_DISPATCH + rule body + tools/README row; move `record_vendor_patch.py` → `tools/archive/`; clear `documenter/artifacts/translation/patches/` (git rm, history suffices) | tools maintainer (operator-approved commit) | P1 |
| A-2 | **Track T:** strip or annotate `docs/en/`/`docs/ru/` constants in check_all.py per Q2 ruling | tools maintainer | P2 |
| A-3 | **Track D:** rewrite `docs/spec/archive/index.md` (§5 layout → `docs/spec/archive/<id>/` + `docs/guide/archive/<id>/`; retire `docs/en/` citations; changelog-path → own id) | Documentation Worker | P1 |
| A-4 | **Track D:** SKILL.md — card canonical form (per Q1), remove `translation` from Category, fix L61 stale paths | Documentation Worker | P1 |
| A-5 | **Track D:** canonicalize inventories — tools/README.md = canonical; AGENTS.md §1.7 / index.md §Surviving tooling / impl-guide §Component inventory → pointer + Documenter-specific highlights; §1.7 archived tools cited at `tools/archive/` paths | Documentation Worker (AGENTS.md per §2 exemption: orchestrator) | P2 |
| A-6 | **Track D:** fix phantom claim — index.md §Recovery L74 "audit warns heuristically" → "operator reviews commit history manually"; restate single-commit invariant as procedural discipline | Documentation Worker | P1 |
| A-7 | **Track D:** re-anchor `docmeta.py` contract to `documentation-rules` §7.2; document `tests/card_contract.py` provenance (README row or impl-guide Phase-2 note) | Documentation Worker | P2 |
| A-8 | **Track D:** guide contour — add one-line `Archive:`-line explanation to `docs/guide/operator-workflow`; strip stale EN→RU mapping table from `docs/archive/ru-legacy/index.md`; AGENTS.md §1.5 "(Documenter v0.x component)" gloss on Operator Ingress | Documentation Worker / orchestrator | P2 |
| A-9 | Operator decisions Q1 (card home), Q2 (docs/en/ strip-vs-annotate); then re-check guide spec_refs | operator | — |

## Task Findings
- [high] Vendor-patch subgraph dead-in-code/live-in-prose: tool exits 2 always
  (record_vendor_patch.py L37), rule silently no-ops (check_all.py ~L1301), README
  documents both as operational — all 4 roles converged. A-1.
- [high] `docs/en/`+`docs/ru/` residue in archive guard L17–22, check_all.py
  constants L131/135, SKILL.md L61, ru-legacy index — retired layout presented as
  convention. A-2/A-3/A-4.
- [high] Approval Card duplication with drift: SKILL 8 fields vs impl-guide 7;
  `translation` still enumerated with agent-hallucination failure mode. A-4, Q1.
- [med] AGENTS.md §1.7 6-vs-13 tool undercount; archived tools cited at old paths;
  index.md §Surviving tooling omits dogfood toolbox. A-5.
- [med] Single-commit invariant phantom enforcement claim (index.md L74). A-6.
- [med] docmeta.py contract anchored to archived translation-project spec
  (archive-as-authority); card_contract test undocumented. A-7.
- [med] §1.5 "Operator Ingress service" deletion-list vs live Layer-2 name collision
  (latent routing confusion). A-8.
- [low] §2.7 tier-4 impl-guide>SKILL "tool mechanics" inversion — provisionally kept.
- [low] Glossary `Operator Surface` deprecation readability; RU guide "Operator
  Ingress" missing RU gloss on first mention. A-8 (gloss only).
- [low] ru-legacy index stale EN→RU mapping table. A-8.

## Project-Wide Findings
- [ ] BLG-sess-do · [medium] · Prose-contract sync rule has no mechanical check that a tool's `Contract` column anchor is live · why: SUBJ-004 anchors rotted silently this very session · approve/dismiss/defer?
- [ ] BLG-sess-do · [medium] · Fallback index: no guard convention for `docs/guide/archive/` (mirrors spec-archive only) · why: archive invariant asymmetry will bite next guide archiving · approve/dismiss/defer?

## Post-Council Clarifications
- [ ] Q1 (Architect+HCD): Canonical home of the Approval Card template — concept spec index.md (Architect) or SKILL.md step-(5) (HCD)? · why: every future card edit must touch the one owner; wrong choice re-fragments the contract · Options: [A=index.md, B=SKILL.md]
- [ ] Q2 (Ops+R&S): Strip `docs/en/`/`docs/ru/` roots from check_all.py or annotate as legacy? · why: Ops has not confirmed whether any dist host still ships the legacy tree; strip without that confirmation risks silent host breakage · Options: [A=strip now, B=annotate+strip at dist migration]

## Escalation References
— None — (no role blocked; all statuses concerns → conditional resolution).

## Footer
— No cross-session findings resolved since previous session. Two project-wide marks
raised above (awaiting operator gate reply). Note: forward-port check
(`check_forward_port.py --base v1-stable …`) is not runnable in this dev workspace
(`v1-stable` exists only in `../council/`); baseline condition, not a finding.

## Downgraded Critical Findings
- R&S criticals (vendor chain ×3) retained as HIGH cluster (not demoted for invalid
  justification): blast radius bounded by Ops's grep evidence (zero external
  invokers) — the roles' convergence applied the Conflict Aggregation rule 1
  (highest severity recorded: critical-level urgency inside Track T, cluster rated
  high overall). No other criticals raised.

## Backlog Governance Note
BLG lines above use placeholder IDs; real `BLG-<sid8>-<n>` assignment happens via
`tools/extract_project_findings.py` after the operator's verb-block gate.
