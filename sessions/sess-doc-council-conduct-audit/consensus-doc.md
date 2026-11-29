# Consensus Document

> **purpose:** test run — collection mode, no fixes (operator decision 2026-11-27,
> multi-run series on one engine). Findings are collected only; fix plan deferred
> until after the series. Status label: **Resolved (conditional)**.

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-dogfood
- **engine:** draft@808d5bb (`.engine/draft-rehearsal-1`, tag `draft-rehearsal-1`)
- **session_id:** sess-doc-council-conduct-audit
- **brief_version:** 2 (CA-3: 5 answers merged, 0 dismissed)

## Decision
The council-conduct documentation set (draft engine + council-conduct specs) is
audit-ready with **conditionally resolved** outcome: 2 agree (R&S, CCA), 4 concerns
(Architect, HCD, DocGov, TA), no blocks; one severity conflict carried to operator
gate (SUBJ-006, SUBJ-004). No fixes applied — collection mode.

## Rationale
- Convergent (5–6 roles): post-migration cross-reference breakage in engine files
  is the dominant defect class (SUBJ-001) — independently line-verified by
  Architect, DocGov, TA; CCA upgraded RS's medium to critical on tooling
  consumer-effect; HCD accepted medium (workaround exists).
- Convergent (4 roles): «exactly three roles» in consolidation prompt conflicts
  with Core+Extended model (SUBJ-006) — severity split DEFECT vs ADVISORY carried
  to operator (below).
- Convergent (3 roles): task-brief template lacks the Provenance header every real
  brief carries (TA critical, CCA/Architect reaffirmed) — SUBJ-005.
- Isolated: stdin injection vector via Koda profile (RS, unchallenged); manual
  SHA-256 gate step (HCD); stale «Aligned with» version claims (DocGov).

## Subjects with Outcomes
| Subject | Status | Notes |
|---------|--------|-------|
| SUBJ-001 cross-ref resolvability | Agreed (defect exists; severity disputed) | critical (Arch/DocGov/CCA/TA) vs medium (RS/HCD) |
| SUBJ-002 engine↔protocol-core semantics | Agreed | `agreed` vs `agree` enum drift (HCD, CCA medium-DEFECT); Ops-Engineer tier presentation (CCA low) |
| SUBJ-003 Promotion Gate ↔ contracts | Conditionally agreed | verb-block syntax advisory (Q2=B); SHA-256 manual step medium (HCD) |
| SUBJ-004 Clarification Round ↔ contracts | Disputed → operator | ca-run.jsonl schema: CCA critical-DEFECT vs DocGov advisory vs Architect medium |
| SUBJ-005 template triad coherence | Agreed (defects exist) | Provenance header missing (critical); `analyzer_enabled: auto` dead code (TA high → CCA medium-ADVISORY); D1–D4 binary vs tri-category (medium) |
| SUBJ-006 consolidation «three roles» | CONFLICT → operator | Arch/HCD/TA defect high/critical vs CCA/DocGov advisory |
| SUBJ-007 koda ↔ index agreement | Agreed | `subjects.md` dual-source (Arch medium); hash label (RS, self-downgraded to low per Q2=B) |
| SUBJ-008 workspace convention ↔ practice | Agreed | stale exclusion list (RS informational); version-statement rot (DocGov high, CCA low-advisory) |

## Conflicts & Disagreements
- **SUBJ-006:** Architect/HCD/TA — defect high/critical: in fallback mode prose IS
  the implementation; the operator reads consolidation-prompt standalone; Koda
  reading-instruction (lines 160–165) mitigates one profile only. CCA/DocGov —
  advisory: Q2=B materiality gate, no parser consumes «three»; roster guard is the
  brief's role list. **Operator decision required** (verb-block gate below).
- **SUBJ-004 (ca-run.jsonl):** CCA — critical DEFECT (tools read Ca3ClarifyRecord
  schema, engine writes trace schema with different fields). DocGov — advisory (two
  distinct files with distinct schemas, needs prose clarification, not a contract
  conflict). Architect — medium (fallback exempt from structured contracts).
  **Operator decision required.**

## Reservations
- **Architect:** SUBJ-006 must be fixed regardless of Q1 deferral (expectation =
  contract in fallback).
- **HCD:** cognitive overload of Step 4 (matrix + dedup + consensus + 300-line cap
  in one manual operation) — HCD-critical, unchallenged by other roles.
- **RS:** stdin injection vector stays open pending sanitization story; accepted
  for dogfood only.
- **DocGov:** consensus links dated but un-annotated `[history]` — growth debt.
- **CCA:** doc-only defects currently have no separate severity tier vs runtime-
  manifested ones (open question).
- **TA:** `analyzer_enabled: auto` is declared capability with no spec — dead code
  until specified (Q3=C left open by operator).

## Open Questions (deduplicated)
1. Path-resolution policy for engine refs: rewrite `../docs/<id>/` → `docs/spec/…`
   and fixate a base-URI convention for `draft/…` refs (Arch/DocGov/RS/HCD).
2. Fallback placement contract for CA-3 JSONL artifacts (Arch/HCD).
3. `analyzer_enabled: auto` — specify auto-resolve or drop the value (TA/CCA).
4. Ops Engineer listed as Base Role while tier model says Extended — intentional?
   (CCA).
5. Are «Aligned with vX» statements auto-maintained or manual? If manual — remove?
   (DocGov).

## Material Questions (per role)
- Architect: OQ1 (fix now vs defer), OQ2 (ca3 artifact location), OQ3 (auto value).
- R&S: path resolver scope; Koda stdin sanitization mechanism.
- HCD: D2 input-document set; stance mapping source for consolidation Step 3.
- DocGov: `draft/` resolution strategy; alignment-statement maintenance; koda file
  authority question.
- CCA: template exposure of `pre_phase_0`; Ops-Engineer base-role intent; doc-only
  severity tiering.
- TA: canonical `SUBJ-[0-9]{3}` enforcement; template auto-field policy.

## Action Items
- [ ] Task-scope fixes deferred to post-series plan (collection mode): path
      rewrite set (Q2=A policy), template Provenance section, enum normalization,
      exclusion-list completion, version-statement refresh, Base-Roles table fix
      (Q3=A). (all roles)
- [ ] Deferred: redesign complexity threshold D1–D4 — complexity must not derive
      from line count (operator Q1, Supplement v3); `session-complexity-threshold.md`
      dimensions to be reworked in fix plan.
- [ ] `scope: project · origin: sess-doc-council-conduct-audit/architect · review: review-architect · subjects: SUBJ-001,SUBJ-003 · severity: high · summary: Dogfood gate lacks automated pre-flight cross-ref validation for engine docs · impact: path-break class fired third time after 808d5bb · hash: sha256:c61be02ff89f1a9bd7ae3c95e57ef09f65c0f9da7fbeae1a28f47d0e193c9203`
- [ ] `scope: project · origin: sess-doc-council-conduct-audit/contract-conformance-auditor · review: review-cca · subjects: SUBJ-004 · severity: critical · summary: CA-3 trace artifact schema divergence ca-run.jsonl vs ca3-clarify.jsonl · impact: future code-Moderator adapter would mis-parse CA-3 traces · hash: sha256:14f228948dfafeb7fd79f4b23d7c740a4e10bc8e36d50c3ebf54dd5246dc2e53`

## Task Findings
Primary zone — findings deciding this audit (full detail in reviews/):
- [critical] Engine cross-refs `../docs/…` unresolvable post Spec+Guide migration
  (≥7 occurrences index.md:20,306,316,335,341; glossary ref line 341). SUBJ-001.
- [critical] Task-brief template missing fillable Provenance section that every
  real brief carries. SUBJ-005.
- [critical] «Exactly three roles» vs Core+Extended roster — severity under
  operator gate. SUBJ-006.
- [critical] Consolidation Step 4 single-shot cognitive overload (N×6 matrix +
  triple dedup + consensus + 300-line cap). SUBJ-002/006 (HCD).
- [critical→contested] ca-run.jsonl vs Ca3ClarifyRecord schema divergence in
  engine trace step. SUBJ-004.
- [high] Stale «Aligned with v0.4.0/v0.3.1» (actual v0.6.1/v0.5.1) and fallback
  0.3.0 claim. SUBJ-008.
- [high] `analyzer_enabled: auto` declared without spec (dead code). SUBJ-005.
- [high] `draft/…` relative refs ambiguous from `.engine/` (no base URI). SUBJ-001.
- [medium] `agreed` vs frozen enum `agree`; display vs kebab-case wire values.
  SUBJ-002/004.
- [medium] `subjects.md` in koda artifacts list — dual source vs brief. SUBJ-007.
- [medium] stdin injection vector in Koda profile (unchallenged, RS). SUBJ-007.
- [medium] Phase 5 gate demands manual SHA-256 + long provenance run formatting.
  SUBJ-003.
- [medium] D1–D4 binary checklist cannot represent tri-category classification.
  SUBJ-005.
- [low] Ops Engineer tier presentation; skip-guard prose drift; exclusion list
  incomplete (`prompts/`, `raw-*.json`, `runs.log`); un-annotated historical
  consensus links; BLG-ID namespace collision (`session_id[:8]` — both series
  sessions yield prefix `sess-doc`). SUBJ-002/008.
- [process, orchestrator-recorded] Phase 2 prompts omitted the `Project-Wide:`
  capture-marking convention; secondary-zone items below are
  orchestrator-assigned with role provenance, not role-marked (protocol deviation,
  recorded as series finding).

## Project-Wide Findings
(orchestrator-assigned capture — see process note above; operator gate: single
reply `APPROVE: … · DISMISS: … · DEFER: …`, cap ≤3 severity-first)
- [ ] F1 · [high] · Dogfood gate lacks automated pre-flight cross-ref validation
  for engine docs · why: recurring break class fired a third time (808d5bb kind) ·
  approve/dismiss/defer?
- [ ] F2 · [critical] · CA-3 trace artifact naming/schema divergence
  ca-run.jsonl vs ca3-clarify.jsonl · why: future code-Moderator adapter would
  mis-parse CA-3 traces · approve/dismiss/defer?

## Post-Council Clarifications
- [ ] Q1 (Human-Centric Designer): What is the exact input-document set for D2
  (task brief itself? engine files? audit-target specs?) · why: ambiguous D2
  misclassifies complexity → wrong analyzer/CA-3 gating · Options: [A brief-only /
  B engine+targets / C fixed catalog]
- [ ] Q2 (Architect, Documentation Governance Specialist): Path policy for engine
  refs — rewrite `../docs/…` to `docs/spec/…` and pin a base-URI convention for
  `draft/…`? · why: recurring break class; gate reproducibility depends on it ·
  Options: [A rewrite+pin convention / B keep prose+manual / C defer to fix plan]
- [ ] Q3 (Contract Conformance Auditor): Is Operations Engineer as «Base Role» in
  engine index.md intentional (always-on) or a presentation slip? · why: roster
  semantics decide tier-model conformance · Options: [A slip→fix table / B
  intentional→document rule]

## Escalation References
— None — (no blocked-in-scope/blocked-escalation statuses).

## Downgraded Critical Findings
- No moderator-forced downgrades for invalid justification (all critical findings
  carried concrete failure modes + subject refs).
- Self-adjustments in Round 1 (transparency): TA path-breakage critical→high
  (Q2=B); RS hash-label medium→low (CCA corroboration); HCD OQ-classified items
  per CCA consumer-effect test.

## Clarification Supplement Log
Answered: Q1 (D2 criterion — operator: redesign the criterion itself, complexity
must not derive from line count), Q2 (path policy — A: rewrite + base-URI + F1
validation), Q3 (Ops Engineer Base Role — A: presentation slip, fix table).
Dismissed: none. Unresolved-archived: none. Gate: F1, F2 APPROVED (SUBJ-006 and
SUBJ-004 severity conflicts left to fix plan, collection mode). `brief_version: 3`,
`supplement_rounds_used: 1`, `learning_complete: true`.

| Role | Subject | Pre | Post | Delta |
|------|---------|-----|------|-------|
| HCD | SUBJ-005 | D2 set ambiguous, needs definition | D2 redesigned wholesale (operator) | root eliminated; qualitative classifier still needed; severity reduced |
| Architect | SUBJ-001 | 6+ broken refs, systemic | Q2=A: rewrite + base-URI + F1 pre-flight | systemic breakage → gated verified layout |
| DocGov | SUBJ-001 | fired twice, manual grep | F1 mandatory pre-gate validation | manual → automated gate-blocking (post-fix) |
| CCA | SUBJ-002 | low-advisory, intent unknown | Q3=A confirmed slip | MATERIAL resolved; severity unchanged |

Status: **Resolved** (clarifications complete).

## Footer
Backlog (active): BLG-sess-doc-1 (open), BLG-sess-doc-2 (open), BLG-sess-doc-3
(open, from sess-doc-documenter-consistency-v2) + BLG-sess-doc-4, BLG-sess-doc-5
(new, this session — see Action Items provenance runs). Resolved since previous
session: none. Gate log: 2 marks received, 2 retained.
