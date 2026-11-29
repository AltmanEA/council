# Consensus Document

> **purpose:** test run — collection mode, no fixes (operator decision 2026-11-27,
> multi-run series on one engine draft@808d5bb). Findings are collected only; fix
> plan deferred until after the series. Status label: **Resolved (conditional)**.

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-dogfood
- **engine:** draft@808d5bb (`.engine/draft-rehearsal-1`, tag `draft-rehearsal-1`)
- **session_id:** sess-doc-retrieval-efficiency
- **brief_version:** 2 (CA-3: 5 answers merged, 0 dismissed)
- analyzer: accepted, extended 3 (operator cut 4→1: Accessibility & Usability
  Designer removed); roster 6; discussion rounds: 2 (R1 full, R2 targeted ×2)

## Decision
The council conditionally resolves the documentation-structure audit: the current
retrieval contour forces 5–6 mandatory opens per task via an unfilterable manifest
and an obligate AGENTS.md→manifest→glossary prefix; the consensus improvement
direction converged during Phase 3 on (a) minimal mechanically-derived manifest
selection metadata, (b) verify-and-signal (never gating) integrity detection,
(c) task-type router inside AGENTS.md instead of a new artifact, (d) paired
doctrine consolidation, (e) fragmentation behind a measurement gate. No fixes
applied — collection mode; findings land here + backlog via extract tool.

## Rationale
- Convergent (6 roles): manifest is a path-resolver, not a retrieval index — no
  semantic selection field exists; every realistic query pays ≥1 body-open to
  confirm relevance (IRE critical, DM critical, Arch high, HCD high, SA low,
  R&S corroborates via drift class).
- Convergent (4 roles, traced): mandatory prefix tax measured — 5–6 opens
  (spec-edit), 5 (council session), 5 (tooling); ~816-line eager-read prefix
  AGENTS.md+manifest+glossary (IRE/Arch/HCD/SA).
- Convergent (4 roles): silent routing failure class is real (CA-3 Q3=B) —
  ghost `fallback/index.md` refs (SA verified 10 files, 5 live specs), no
  per-entry source hash, §Name refs decay unchecked (~50 advisory findings).
- Convergence during Phase 3: enrichment depth collapsed from three-way split
  (DM package / HCD abstract+consumers / IRE purpose-only) to **minimal set:
  one `summary` field + mechanically-derived `content_hash` + auto-computed
  reverse `guide_ref`**; `task_types` deferred pending operational evidence
  (R1/R2 joint notes). Gating proposals (R&S rc-gating, IRE reject-on-mismatch)
  withdrawn unanimously in favor of verify-and-signal — consistent with the
  operator principle commit-audit-as-error-control.
- Unique kept findings: SA 4-way doctrine duplication (~1,200 line-copies, 4
  files, verified grep counts) + manifest graph cycle (orchestrator independently
  verified `operator-ingress ↔ execution-runtime` 2-cycle).

## Subjects with Outcomes
| Subject | Status | Notes |
|---------|--------|-------|
| SUBJ-001 router/manifest selection sufficiency | Agreed (defect) | prefix tax high; router-in-AGENTS.md converged fix direction |
| SUBJ-002 monolithic-spec granularity | Conditionally agreed | fragmentation net-positive for writes, deferred for multi-topic reads pending measurement (HCD gate) |
| SUBJ-003 manifest schema as retrieval index | Agreed (defect) | summary+content_hash+guide_ref minimal package converged; naming/cap residual (gate Q1) |
| SUBJ-004 Selector contour | Agreed | Layer 1 index-only claim unverifiable without summary (speculation defect); dual-contract divergence risk medium; scope_summary mechanical derivation accepted |
| SUBJ-005 dual-tree routing | Agreed | unidirectional spec_refs confirmed; reverse guide_ref auto-derivation accepted; guide cascade medium |
| SUBJ-006 glossary & cross-ref graph | Agreed | eager-read tax agreed; shallow term-index partial mitigation (IRE: partial ≠ elimination); manifest cycle (SA, verified) tied here |
| SUBJ-007 task-type→read-set mapping | Conditionally agreed | task_types fields deferred on evidence; router block in AGENTS.md converged; prose-contract verification unaddressed (R&S medium kept) |
| SUBJ-008 constraint compatibility | Agreed | all accepted directions are additive/detection-only; enum validation advisory; never-gating respected |

## Role Reservations (concerns)
- **IRE:** holds `purpose:` ≤80 vs `summary:` ≤200 naming/cap; considers
  `manifest_schema_version` premature until Moderator adoption confirmed.
- **DM:** insists on `manifest_schema_version` (schema-evolution parity with
  Selector contract_version); treats content_hash/summary tiering as settled.
- **HCD:** fragmentation recommendation deferred pending quantitative evidence;
  EN-agent guide-skip signal remains high.
- **R&S:** silent-routing concern stays HIGH independent of severity adjustments
  — detection via agent diligence alone is insufficient.
- **Architect:** onboarding artifact only as post-consolidation cross-ref bundle.
- **SA:** doctrine severity stays HIGH; paired (not wholesale) consolidation only.

## Task Findings
- IRE: traced read-costs 5–6/5/5 opens for the three CA-3 Q1 trace tasks; Layer 1
  ranking = speculation (rationale requires body knowledge).
- R&S: manifest-stale failure mode (version drift unnoticed); §Name ambiguity
  (58 check_all advisories, ~20 ambiguous ~30 unresolved); Selector SHA-256
  policy-not-machine-enforced in subagent form; AGENTS.md hardcoded non-manifest
  paths with zero drift detection; prose-contract sync unverified by tooling.
- HCD: ~816-line obligate prefix; archive-bloat in manifest scans (13 entries);
  manifest-stale claim self-downgraded critical→medium on verification (archive
  paths genuine, shared changelog-path = logical grouping).
- IRE/DM: glossary cross-entry §-anchors non-resolvable → linear hop compounding.
- Arch: constraints (Spec+Guide, sole-writer, Maximum simplicity) unenforced
  (low); non-index-path entries interaction with enrichment unclear.
- DM: abstraction vocabulary prose-only, no enum validation in docmeta (high);
  `references` vs `spec_refs` schema inconsistency (low).

## Project-Wide Findings
(orchestrator-assigned capture from role `Project-Wide:` markings and
critical/high convergent findings; operator gate: single reply
`APPROVE: … · DISMISS: … · DEFER: …`, cap ≤3, severity-first)

- [x] F1 · [critical] · Silent routing failure class undetected: no manifest hash check, no stale signal · why: agents act on stale manifest entries and ghost refs unaware · **APPROVE** (operator 2026-11-28)
- [x] F2 · [high] · Four-way verbatim doctrine duplication forces 4-file read on every doc-write · why: line-copies across AGENTS.md, spec, rules, skill files · **APPROVE** (operator 2026-11-28)
- [x] F3 · [high] · Manifest lacks semantic selection fields; docs unselectable without opens · why: Layer 1 index-only ranking is speculation, forces re-open · **DEFER** (operator 2026-11-28)
- [ ] F4 · [medium] · Monolithic specs exceed 200-line limit; section tasks pay full-body reads · why: protocol-core 291/6 topics; fragment behind measurement gate · **cut by cap** (operator selected 4; severity-first drop of the medium)
- [ ] F5 · [high] · Glossary eager-read mandate forces 254-line prefix; cross-entry anchors fail · why: term lookup cannot stay lazy; cross-entry refs compound hops · **no verb — treated DISMISS** (per orchestrator rec, overlaps F3 class)

Gate adjudicated (operator reply 2026-11-28): `APPROVE 1 2 4 · DEFER 3` — cap
≤3 severity-first applied: F4 (medium) dropped from the selection; F5 no verb →
dismiss. 5 marks received, 3 retained (F1, F2 approved; F3 deferred).

## Critical-Finding Downgrades (transparency)
- HCD manifest-stale entry `documenter-service-mvp-contract`: critical→medium by
  author on Phase-3 verification (paths genuine; not drift). Not a justification
  downgrade; self-correction recorded.
- No findings were auto-downgraded by the protocol for missing justification.

## Action Items
- [ ] Task-scope (collection mode, deferred to post-series fix plan): manifest
      enrichment wave (`summary` + `content_hash` + auto `guide_ref`, additive),
      verify-and-signal integrity check in gen_manifest/check_all (advisory),
      router block in AGENTS.md, paired doctrine consolidation
      (documenter-service §Principles canonical home), shallow glossary term-index,
      cycle advisory in gen_manifest, abstraction enum validation (advisory),
      ghost-ref annotation `[archival-mode-only]` (refs only, frozen fallback
      untouched), fragmentation behind measurement gate, Selector dual-contract
      divergence check. (all roles)
- [ ] `scope: project · origin: sess-doc-retrieval-efficiency/reliability-security-specialist · review: review-rs · subjects: SUBJ-001,SUBJ-003 · severity: critical · summary: Silent routing failure class undetected: no manifest hash check, no stale signal · impact: agents act on stale manifest entries and ghost refs unaware · hash: sha256:ee11831bbb17141c4f98b74b34347222621a44cb6e8d9026a9854ef65835355a`
- [ ] `scope: project · origin: sess-doc-retrieval-efficiency/systems-analyst · review: review-systems-analyst · subjects: SUBJ-005,SUBJ-006 · severity: high · summary: Four-way verbatim doctrine duplication forces 4-file read on every doc-write · impact: line-copies across AGENTS.md, spec, rules, skill files · hash: sha256:836fb29fb828e52c34e4063209542ee56f50dc4782953e18ced76893fe82c3f0`
- [ ] `scope: project · origin: sess-doc-retrieval-efficiency/information-retrieval-engineer · review: review-ir-engineer · subjects: SUBJ-003,SUBJ-004 · severity: high · summary: Manifest lacks semantic selection fields; docs unselectable without opens · impact: Layer 1 index-only ranking is speculation, forces re-open · hash: sha256:db23f33804265d90ce6ccc233b7cf052e541f26812eaf5a197e65940ad7c6d62 · defer: true`

## Delta vs previous runs of this series
- **Reconfirmed (new evidence, new session):** cross-ref/path decay class
  (cf. BLG-sess-doc-4 — here ghost `fallback/index.md` verified in 5 live specs,
  distinct instance of the same family); prose-contract divergence risk
  (cf. BLG-sess-doc-3 claim-vs-truth — here Selector dual-contract instance).
- **New classes not seen in runs 1–2:** retrieval-cost metrics (prefix tax,
  hop traces); manifest-as-index adequacy; doctrine 4-way duplication; hub
  concentration & manifest cycles; enrichment-vs-simplicity convergence.
- **No overlap with** BLG-sess-doc-5 (CA-3 schema) or Documenter contour items.

## Post-Council Clarifications
- [x] Q1 (Data Modeler / IR Engineer): Canonical name & cap for the semantic
      manifest field — `summary:` ≤200 (DM) vs `purpose:` ≤80 (IRE), and hash
      key name `content_hash` vs `source_sha256`? · **DISMISS** (operator
      2026-11-28: not relevant, proceed as decided — names to be settled in the
      post-series fix plan at implementation time)
- [x] Q2 (Data Modeler): Include `manifest_schema_version` in the same wave?
      · **DISMISS** (operator 2026-11-28 — proceed as decided; schema-versioning
      decision deferred to fix plan)
- [x] Q3 (Human-Centric Designer): Who runs the fragmentation measurement and
      when — pre-implementation gate task or post-series analysis? · **DISMISS**
      (operator 2026-11-28 — proceed as decided; measurement remains gated by the
      consensus direction itself)

## Clarification Supplement Log
Answered: none. Dismissed: Q1, Q2, Q3 (all, operator single reply 2026-11-28 —
authoritative "not relevant, proceed as decided", no re-review; no roles had
answered material questions → no learning round). Unresolved-archived: none.
`brief_version: 2` (no amendment — dismissals amend nothing),
`supplement_rounds_used: 1`, `learning_complete: true`.

Status: **Resolved (clarifications exhausted)**.

## Footer
Backlog (active): BLG-sess-doc-1..3 (open, run 1), BLG-sess-doc-4,5 (open, run 2).
Resolved since previous session: none. New this session (see Action Items
provenance runs): BLG-sess-doc-6 (F1), BLG-sess-doc-7 (F2), BLG-sess-doc-8
(F3, defer: true). Gate log: 5 marks received, 3 retained.
