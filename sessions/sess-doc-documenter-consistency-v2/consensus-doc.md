# Consensus Document — Documenter Documentation Consistency & Completeness (v2)

## Provenance
- worktree-path: /home/pn/projects/council-dev
- mode: dev-dogfood
- engine: draft@808d5bb (tag draft-rehearsal-1)
- session-id: sess-doc-documenter-consistency-v2
- status: resolved (clarification round 1 complete; operator Q1=A Q2=A Q3=A)
- supersedes: sess-doc-documenter-consistency (invalid — CA-3/analyzer skip)
- roster: Core 4 + Extended 2 (operator-accepted analyzer recommendation)
- brief: v2 (CA-3 pass complete: 12 signals → 5 questions, 4 answers merged, Q5 unanswered)

## Decision
The Documenter documentation contour is principled-coherent but carries confirmed
defect clusters, all residues of the 2026-11-19 concept revision and 2026-11-27
Spec+Guide migration, adjudicated under the operator's CA-3 answers (contour
includes implementation files; dual-marker historical rule; prose-vs-prose depth;
full operational inventory rule). Remediation is two-track: **Track D** (docs via
Documentation Worker post-approve) and **Track T** (implementation files, ordinary
commits), each logical update one atomic commit.

## Rationale
- Convergent ×6: vendor-patch chain (`record_vendor_patch.py` hardcoded dead lock
  path → exit 2 always; `check_vendor_integrity()` early-return **silent-clean**,
  RULE_DISPATCH L1712 live; README presents both operational) — documented machinery
  that cannot execute; latent hazard if lock file is ever restored (R&S).
- Convergent ×6 (high): tooling listings make three incompatible claims — 14
  operational on disk vs §1.7 6–7 vs impl-guide 5; README marks `tests/` "removed"
  while 40+ active test files exist (verified by R&S + Compliance). Agent onboarding
  is a safety-critical surface (R&S).
- Convergent ×5: Approval Card identity split across three docs — SKILL.md 8-field
  template bound to `card_contract.py.CARD_FIELDS`; impl-guide code block omits
  `Archive:` while its bullets omit both `Archive:` and `State:`; concept spec never
  renders the template; `test_card_contract` validates shape-when-rendered only, no
  never-render assertion (Terminology verified) → test-gap.
- Convergent ×5: `docs/en/`/`docs/ru/` residue presented prescriptively — archive
  guard L17/L22 (authority-path misdirection, Compliance), SKILL.md L61, ru-legacy
  index (no Q2 markers, broken `../en/` links), `has_translation:` residue in
  archived frontmatter.
- Convergent: warn-only pre-commit claim **verified accurate** (block = opt-in flag;
  exit semantics match docs) — not a defect; one qualifier line agreed.
- Convergent: single-commit invariant claim "audit warns heuristically" (index.md
  L74) has no implementation → correct the claim, do not build a gating check
  (would violate audit-never-gates).

## Subjects with Outcomes
| Subject | Status | Outcome |
|---|---|---|
| SUBJ-001 spec↔guide↔skill consistency | Conditionally agreed | phantom claim fixed; §7.7 OP-1 fix; card canonical home → Q1 |
| SUBJ-002 retired-machinery dangling refs | Agreed | clusters fixed w/ Q2 dual markers; vendor disposition → Q2 |
| SUBJ-003 tooling inventory exactness | Conditionally agreed | mechanism (pointer vs census, subset ruling) → Q3 |
| SUBJ-004 contract-anchor resolvability | Agreed | docmeta re-anchor/dual-mark; tests/ claim fixed; state .gitkeep |
| SUBJ-005 operator guide faithfulness | Agreed | RU term compliance, Archive:-line note, approve-example gloss |
| SUBJ-006 archive dual-layer convention | Agreed | guard rewritten (kept), changelog-path, ru-legacy marked |
| SUBJ-007 SKILL.md alignment | Agreed | card unified, `# retired` annotations, L61 paths fixed |

## Conflicts & Disagreements
1. **Card canonical home** — camp A impl-guide-canonical + fill bullets (Ops, R&S,
   Compliance; §2.7 tier4); camp B SKILL.md-canonical rendering, impl-guide delegates
   (Terminology; presentation layer, matches CARD_FIELDS); camp C unified identical
   8-line template both docs + precedence sentence (Architect). → Operator Q1.
2. **Vendor disposition** — delete (R&S) / archive-move to defaults/archive + docs/spec/archive
   (Architect, Ops) / annotate-in-place `[archived]` keep artifacts (Compliance). → Operator Q2.
3. **Inventory mechanism** — curated pointer + loop-criterion boundary (Architect,
   Ops, Compliance-OptionA) vs literal full census in every listing (Q4 plain
   reading); impl-guide table census-vs-subset ruling folded in. → Operator Q3.
4. Minor, resolved in-round: warn-only (no defect); has_translation (annotate,
   respect archive immutability — Terminology's immutability argument accepted over
   frontmatter-edit proposal); `translation` enum (keep w/ `# retired` comment —
   HCD/Compliance accepted over Terminology's pure-retention, mid-ground).

## Reservations
- **Architect:** landing must respect §1.6 boundary (two tracks); precedence
  sentence for card must be codified wherever Q1 lands.
- **R&S:** accepts conditional resolution contingent on Q2 answer closing the
  silent-clean hazard; wants _ARCHIVE_PREFIXES intent annotated (keep values).
- **HCD:** P0 = card template + vendor (fresh-operator traps at the approval step);
  RU-guide Archive:-line note must ship with Track D.
- **Ops:** any listing chosen must carry a freshness marker on its pointer to avoid
  stale-pointer rot.
- **Terminology Lead:** archived content must not be semantically edited —
  annotation-only for has_translation residue; §7.7 universal pending operator
  codification.
- **Compliance Analyst:** impl-guide table treated as census until author scopes it;
  boundary bullet required under §1.7.

## Open Questions
1. §7.7 binding force inside `Status: archive` doc bodies (R&S explicit ask;
   Terminology universal vs current path-exemption reading) — codify in rules.
2. Approve-grammar edge cases (multi-category, borderline mechanical/semantic,
   override semantics) — deferred by all roles; candidate dedicated session.
3. Should a never-render negative test be added for card Translations/translation?
   (test-gap; owner: tools maintainer)

## Material Questions (per role)
- Architect: Q1, Q2, Q3 material. R&S: Q1, Q2 material (+OQ1). HCD: Q1 material.
  Ops: Q2, Q3 material. Terminology: Q1 material. Compliance: Q1, Q2, Q3 material.
  (CA-3 Q5 — active-operator-workflows — remains unanswered, carried here.)

## Action Items
| # | Action | Track/Owner | Prio |
|---|---|---|---|
| A-1 | Vendor chain disposition per Q2 verdict; README row → retired/archived; RULE_DISPATCH entry + function disposition per verdict; patches dir per verdict | T + D | P0 |
| A-2 | Approval Card: unify per Q1 verdict (identical 8-field content incl. conditional `Archive:`; bullets cover all fields; `# retired` comments on Translations/State/`translation` in BOTH docs); consider never-render negative test | D (+T tests) | P0 |
| A-3 | index.md L74 "audit warns heuristically" → "operator reviews commit history manually"; invariant restated procedural | D | P1 |
| A-4 | Inventory per Q3 verdict (incl. dev-workspace boundary bullet, `hooks/pre-commit` + block-mode qualifier, tests/ README correction, `tools/state/.gitkeep`) | D (+T) | P1 |
| A-5 | Archive guard rewrite (L17 docs/spec, L22 current layout, OP-1 expansion, changelog-path own id) | D | P1 |
| A-6 | SKILL.md L61 stale paths removed/annotated; AGENTS.md L53 `documenter-service/` → `documenter/` | D | P1 |
| A-7 | ru-legacy/index.md dual-mark (Status: archive + dated consensus note; broken links → manifest pointer or mark expected-broken) | D | P2 |
| A-8 | has_translation residue: single inline historical note (no semantic edit) | D | P2 |
| A-9 | docmeta.py contract anchor → live (documentation-rules §7.2) or dual-marked historical | D | P2 |
| A-10 | Guide contour: RU guide Archive:-line note, "Анализатор задач" glossary form, approve-example language gloss; glossary Write-Gate → Historical block | D | P2 |
| A-11 | Operator answers Q1–Q3 → re-issue affected action items with verdicts | operator | — |

**Answered (2026-11-27): Q1=A, Q2=A, Q3=A.** A-2 → impl-guide canonical (fill bullets,
conditional `Archive:`; SKILL.md delegates via one cross-ref sentence; CARD_FIELDS stays
machine contract). A-1 → DELETE vendor chain (tool, rule from RULE_DISPATCH + function
body, `vendor/techdoc-translator/`, patches dir); recovery path = git history only —
recorded as deliberate design boundary; co-delete `check_all.py` docstring rule-group
inventory mention (Compliance: surviving prose claim). A-4 → `tools/README.md` canonical
+ pointers + loop-criterion scope bullet (boundary embedded in A composite) + freshness
marker.

(operator-approved, gate 2026-11-27)

- [ ] BLG-sess-do-1 · Protocol gap: CA-3 skip-guard trusts orchestrator classification — add pre-Phase-1 brief-field validation `scope: project · origin: sess-doc-documenter-consistency-v2/reliability-security · review: review-rs · subjects: SUBJ-001 · severity: high · summary: CA-3 skip-guard trusts orchestrator classification; no pre-Phase-1 validation · impact: mandatory clarification pass can be silently skipped · hash: sha256:34c2a47e5a838bb3a71052c3d597238d67d0cb44939b3c4e6c7a4c0a90aaf25d`
- [ ] BLG-sess-do-2 · Protocol gap: Role Analyzer contract unenforced (artifacts + operator decision) `scope: project · origin: sess-doc-documenter-consistency-v2/architect · review: review-architect · subjects: SUBJ-001 · severity: medium · summary: Role Analyzer contract unenforced: artifacts, operator decision unchecked · impact: analyzer silently skippable; audit trail broken · hash: sha256:4fdfb9ab4e4e19baa94757c23dba5efa4f69393f2a1fb3ccf60772fa8509aa9d`
- [ ] BLG-sess-do-3 · Tooling gap: no mechanical claim-vs-truth check for listings/anchors `scope: project · origin: sess-doc-documenter-consistency-v2/operations-engineer · review: review-ops · subjects: SUBJ-003 · severity: medium · summary: No mechanical claim-vs-truth check for tool listings and contract anchors · impact: inventories and anchors rot silently (tests/removed lie) · hash: sha256:ad880eaa7ea520d24763a2bc919f23b36e2e4404b885b50fc1c0631e79d42706`


## Task Findings
- [high] Vendor chain documented-live/inert-in-code (silent-clean rule; exit-2 tool) — ×6 converged. A-1.
- [high] Inventory three-way incompatibility (14 vs 7 vs 5) + README "tests removed" falsity — onboarding surface. A-4.
- [high] Approval Card triple-source divergence + bullet gap; test-gap (no never-render assertion). A-2, Q1.
- [medium] Archive guard prescriptive stale authority-paths; SKILL.md L61; ru-legacy markers; has_translation residue (annotate-only). A-5/6/7/8.
- [medium] AGENTS.md L53 ghost `documenter-service/`; docmeta archive-anchor; state-artifact claim. A-9/6.
- [medium] index.md L74 phantom heuristic claim. A-3.
- [low] §7.7 OP-1 acronyms in live bodies; glossary Write-Gate placement; RU guide term/approve-example drift; card_contract provenance undocumented. A-10, OQ1/3.

## Project-Wide Findings
- [ ] BLG-sess-do · [high] · CA-3 skip-guard trusts orchestrator meta-classification unchecked; no pre-Phase-1 brief-field validation · why: Complex task ran without mandatory pass; roles never see the gate · approve/dismiss/defer?
- [ ] BLG-sess-do · [medium] · Role Analyzer contract has no enforcement: artifact existence + operator-decision record unverified by any step · why: analyzer silently skippable, audit trail broken · approve/dismiss/defer?
- [ ] BLG-sess-do · [medium] · No mechanical claim-vs-truth check for tool listings/contract anchors (14-vs-6, tests-removed, archive anchors rotted silently this session) · why: prose-contract sync (§1.7) is prose-enforced only · approve/dismiss/defer?
- [ ] BLG-sess-do · [medium] · Documenter-core vs project/dev tooling boundary undefined — inventories unanchorable until governance states the rule · why: Q3 verdict needs a written criterion to survive future tool additions · approve/dismiss/defer?
- [ ] BLG-sess-do · [medium] · §7.7 scope (live bodies incl. Status:archive docs) not codified · why: citation-rule enforcement currently interpretive · approve/dismiss/defer?

## Post-Council Clarifications
Status: answered 2026-11-27 (round 1 closed) — see Clarification Supplement Log.
- [x] Q1 (Architect+HCD+Ops+RS+Term+Comp): Canonical home of the Approval Card — ANSWER: A (impl-guide canonical + fill bullets)
- [x] Q2 (RS+Architect+Ops+Comp): Vendor-chain disposition — ANSWER: A (delete)
- [x] Q3 (Architect+Ops+Comp): Inventory mechanism — ANSWER: A (README canonical + pointers + scope bullet + freshness marker)

## Escalation References
— None —

## Clarification Supplement Log (post-council round 1, closed)

- Answered: Q1=A (impl-guide canonical), Q2=A (delete), Q3=A (README canonical +
  pointers). Dismissed: none. Unresolved-archived: none.
- Learning round 1: all six roles, position deltas recorded in
  `discussion-round-1-transcripts.md` + `answers.md`; **no
  `VAL.amendment_contradiction` flags** (all deltas: none/accept; Architect &
  Compliance narrowed own proposals — option selection, not conflict).
- Reopened subjects ⊆ named in answers: SUBJ-001 (card), SUBJ-002/004 (vendor),
  SUBJ-003 (inventory) — all closed at resolved.
- Operator directive recorded (authoritative): **all operator-facing questionnaires
  (scenario preview, CA-3, Post-Council) must be delivered in Russian with the
  essence explained** — applies to this and all subsequent sessions (operator answer
  2026-11-27; propagated to protocol candidates via BLG marks).
- Gate: 6 marks received, 3 retained (cap ≤3, severity-first): retained — mark 1
  (high), marks 2–3 (medium, submission order); dropped — marks 4 (superseded:
  boundary embedded in Q3=A composite), 5 (§7.7 scope — deferred, candidate
  dedicated session), 6 (operator directive — recorded as authoritative instruction,
  not a backlog item).
- `supplement_rounds_used: 1/2`, `learning_complete: true`,
  `questionnaire_version: v1`.

## Footer
Backlog patch: BLG-sess-do-1..3 (see Project Scope items). No previously-active IDs
resolved (contour first session). Note: forward-port check not runnable in this dev
workspace (v1-stable absent — `../council`-only check; baseline condition).

## Downgraded Critical Findings
- v1-era vendor-chain criticals carried as high (blast radius bounded: zero external
  invokers, verified by Ops grep + R&S re-verification) — no criticals stand.
- R&S "vendor rule exits 2" self-corrected in-round to silent-clean exit 0 —
  severity retained (silent suppression is worse than noisy failure, R&S).
