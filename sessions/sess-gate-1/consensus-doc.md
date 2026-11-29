# Consensus Document — sess-gate-1

## Session header
- worktree-path: /home/pn/projects/council-dev
- mode: dev-dogfood
- engine: draft@9662fb7
- pin: draft-freeze-1
- arbiter: v0.6.1@3d29792
- classification: Complex
- roster: Architect, Reliability & Security Specialist, Human-Centric Designer (locked Core) + Operations Engineer (Extended, operator-approved)
- analyzer: enabled (review-analyzer.json / .md)
- ca3: ran (ca3-clarify.jsonl; 6 signals, 5 questions, 5 answers merged, 0 dismissed; brief v2)
- Status: completed

## Summary Position
All four activated roles returned **stance: support / status: concerns**. The three v2 protocol extensions (Pre-Council Grill CA-3, Post-Council Clarification Round, Out-of-Scope Findings channel) are structurally sound overlays on the protocol-core phase sequence 0–5 with no phase-sequence conflict and no gate-blocking defect. All findings are advisory → backlog or orchestrator-runbook material. No session-integrity rule was breached (engine pin immutable, no edits to draft/docs/tools/backlog during the session).

## Consolidation Progress
- Step 0 Inventory: ✓ expected 4 from brief, received 4 (Architect, Reliability, Human-Centric, Operations)
- Step 1 Normalize: ✓ 23 rows from 4 roles
- Step 2 Dedup: ✓ 14 merged rows, 0 conflicting pairs, 3 convergence clusters (HEURISTIC promotion candidates noted)
- Step 3 Consensus: ✓ conditionally resolved (all concerns, no blocks, no opposing stances)
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: ✓ (main body under 300 lines; matrix → Appendix A)

--- CONSOLIDATION CHECKPOINT --- Step 0 Inventory — expected 4, received 4 (Architect, Reliability & Security, Human-Centric Designer, Operations Engineer); extended roster permitted by protocol
--- CONSOLIDATION CHECKPOINT --- Step 1 Normalize — 23 rows from 4 roles
--- CONSOLIDATION CHECKPOINT --- Step 2 Dedup — 14 merged rows, 0 conflicts flagged, 3 HEURISTIC convergence clusters
--- CONSOLIDATION CHECKPOINT --- Step 3 Consensus — conditional
--- CONSOLIDATION CHECKPOINT --- Step 4a Analysis — 14 rows placed
--- CONSOLIDATION CHECKPOINT --- Step 4b Determination — sections filled
--- CONSOLIDATION CHECKPOINT --- Step 4c Draft — main body under 300 lines

## Decision
**Conditionally resolved.** Approve the v2 protocol extensions (CA-3, Clarification Round, Out-of-Scope channel) for the gate window: internally consistent with the protocol-core base and the session-consolidation procedure, executable in fallback mode, no critical findings. All concerns are non-blocking and route to backlog / orchestrator-runbook follow-ups.

## Rationale
- **Convergent (Operations, Reliability, Architect):** the fallback-mode extraction/provenance contract (prose-derived `Project-Wide:` marking → `extract_project_findings.py` → Action Item `scope: project` provenance run + hash) is under-specified. This is the dominant operational debt; it degrades silently (false-negative dedup, hand-typed metadata) but is gated by exit-code 1/2, so never commits a bad state. [SUBJ-002, SUBJ-003, SUBJ-004]
- **Convergent (Reliability, Architect):** crash-resume coverage is asymmetric. `ca3-clarify.jsonl` has no defined torn-last-line recovery (execution-runtime's atomic-write guarantees apply only to the code-Moderator, not manual subagent writes), and the Post-Council learning round has no disk resume marker at all. Reliability demoted torn-JSONL high→medium (failure mode is redundant work, not corruption). [SUBJ-003, SUBJ-005]
- **Convergent (Human-Centric, Operations, Reliability):** a "first-time orchestrator runbook gap" — five manual-operation items (two-pin header, provenance run, JSONL recovery, invalid-format self-parsing, two-zone discoverability) are executable but under-signalled. Solvable by one walkthrough artifact, not spec changes. [SUBJ-002, SUBJ-004]
- Architect: dual `brief_version` mutation (CA-3 overwrite + Post-Council amend) is a version-slicing risk mitigated by brief-archive, lacking a disambiguating sub-counter convention. [SUBJ-001, SUBJ-003]
- Positive: engine copy `.engine/draft-freeze-1/` confirmed faithful to `draft/` (no drift); pre-flight + engine-sync both OK; tool contract matches prose. [SUBJ-001, SUBJ-003, SUBJ-004]

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 protocol-core (CA-3, Clar Round, Phase 5 Ext) | Conditionally Agreed | No phase-sequence conflict; dual brief_version + prose-only project-wide marking noted |
| SUBJ-002 service-contract (Action Item, SessionManifest, ConsensusVerdict) | Conditionally Agreed | Provenance fields not derivable from prose alone; extraction contract under-specified |
| SUBJ-003 draft/index.md (fallback execution, CA-3 fallback, Stance) | Conditionally Agreed | Fallback crash-resume gaps (torn JSONL, Post-Council learning round) |
| SUBJ-004 draft/session-consolidation-prompt.md | Conditionally Agreed | Skeleton lacks two-pin header + copyable provenance snippet; checkpoint resume assumes sequential completion |
| SUBJ-005 execution-runtime (crash-resume, assembly order) | Conditionally Agreed | Crash rules complete for code-Moderator only; fallback-mode equivalence undefined |

## Conflicts & Disagreements
— None — (all four roles converge on support/concerns; no opposing stances on any shared subject). Round 1 resolved the apparent Architect-vs-Reliability tension on crash-resume completeness: Architect conceded the fallback-mode gap; Reliability demoted severity. Convergence, not conflict.

## Reservations
- **Architect:** dual `brief_version` namespace ambiguity (SUBJ-001, SUBJ-003); extract_project_findings.py tool contract lives outside the consolidated view (SUBJ-002/003/004).
- **Reliability & Security:** torn-JSONL recovery + Post-Council learning-round resume undefined (SUBJ-003, SUBJ-005); fallback `invalid-format` escalation has no operator self-parsing procedure (SUBJ-001, SUBJ-005).
- **Human-Centric:** CA-3+Post-Council ~8-question interaction surface (SUBJ-003, SUBJ-004); role-name scanning cost in CA-3 delivery; DELTA-view under-signalled (SUBJ-004).
- **Operations Engineer:** two-pin header absent from skeleton (CONTEXT, SUBJ-004); hand-typed provenance run (SUBJ-001/003); dedup threshold 0.7 hardcoded/opaque (SUBJ-001).

## Open Questions
- How many sessions typically run CA-3 (with answers) and a Post-Council round both, making dual brief_version co-active? (Architect)
- Who owns the fallback-Markdown → canonical-JSON adapter — code-Moderator or a standalone migration utility? (Architect, Operations)
- Is the fallback exemption from structured phase files temporary or permanent dual-reality? If permanent, every contract needs a parallel fallback procedure. (Reliability)
- Realistic max material_questions per role across complex sessions — does CA-3+Post-Council approach 10 questions? (Human-Centric)
- Does the 300-line main-body cap need to account for a growing Post-Council section across supplement rounds? (Operations)

## Material Questions (per role)
— None — All roles returned status `concerns` with `support` stance and no `blocked-*`; no open question's answer would flip any role's position. The CA-3 operator clarifications (brief v2) already bound the classification decisions that could have been material. No Post-Council questionnaire is therefore required.

## Action Items
| # | Action | Role hint | Priority | Scope |
|---|--------|-----------|----------|-------|
| A1 | Add torn-last-line JSONL recovery rule to draft/index.md §Crash-Resume (verify last line parses; truncate-on-failure) and a disk resume marker for the Post-Council learning round | Reliability + Operations | high (not gate-blocking) | task |
| A2 | Inline the extract_project_findings.py contract (CLI flags, exit-code semantics, dedup-candidate workflow) into draft/index.md / consolidation-prompt; add a copyable provenance-run snippet | Architect + Operations | medium | task |
| A3 | Add fallback-mode `invalid-format` escalation procedure ("cannot parse role status → record blocked-escalation / information-gap") to draft/index.md | Reliability | medium | task |
| A4 | Define a brief-version sub-counter convention (e.g. v<A>.<B>: CA-3 vs post-consensus) to disambiguate amendment layers | Architect | low-medium | task |
| A5 | Add a one-page first-time-orchestrator runbook (two-pin header, zone semantics, DELTA view, CA-3 vs Post-Council distinction) | Human-Centric | low | task |
| A6 | Document severity-first tie-break (subject-ID order default, operator may reorder) as a known variance source in Step 2 | Reliability | low | task |

## Task Findings
1. [medium] Dual `brief_version` mutation across CA-3 overwrite + Post-Council amend → version-slicing risk; mitigated by brief-archive, needs sub-counter convention (Architect). SUBJ-001, SUBJ-003
2. [medium] Out-of-Scope capture is prose-only; Action Item schema fields (origin_session/role/review_id/justification_hash) not derivable from prose; extract_project_findings.py contract not specified inline (Architect). SUBJ-002, SUBJ-003, SUBJ-004
3. [medium] Torn last line of append-only `ca3-clarify.jsonl` has no defined crash-resume rule; execution-runtime atomic-write guarantees apply only to code-Moderator (Reliability; demoted from high). SUBJ-003, SUBJ-005
4. [medium] Post-Council Clarification Round learning round has no crash-recovery / disk resume marker (Operations; converges with #3). SUBJ-003, SUBJ-005
5. [medium] Hash-provenance determinism gap in fallback: hash computed over regex-extracted prose metadata, not canonicalized JSON → false-negative exact dedup (Reliability). SUBJ-003
6. [medium] Fallback `invalid-format` escalation relies on operator self-parsing; InvalidFormat policy has no fallback-mode equivalent (Reliability). SUBJ-001, SUBJ-005
7. [medium] Consolidation skeleton lacks two-pin header instruction and copyable provenance-run snippet (Operations; CONTEXT per CA-3 Q4 — high-severity operational but not a protocol FIX). SUBJ-004, SUBJ-001, SUBJ-003
8. [medium] extract_project_findings.py dedup threshold hardcoded 0.7, no operator-facing explanation → opaque adjudication (Operations; converges with #5). SUBJ-001
9. [medium] CA-3+Post-Council ~8-question interaction surface (Human-Centric; softened from high — operator ruled limits independent, no combined cap required) (SUBJ-003, SUBJ-004)
10. [medium] CA-3 delivery mixes long full role names into checklist lines, raising scan cost; DELTA-view under-signalled in skeleton (Human-Centric). SUBJ-003, SUBJ-004
11. [medium] Two-zone (Task/Project-Wide) layout discoverable only via schema literacy; no novice walkthrough (Human-Centric; converges with #7). SUBJ-002
12. [medium] Severity-first cap: tie-break for equal-severity >3 not deterministic; operator discretion sufficient per CA-3 Q3 (known variance) (Reliability). SUBJ-001, SUBJ-004
13. [low] CA-3 skip semantics declarative only; execution-runtime phase-state diagram lacks skip-guard transition (Architect). SUBJ-005
14. [low] Prose-only project-wide marking enables capture-phase noise (low; cap gates proliferation) (Reliability). SUBJ-001
15. [low] Consolidation checkpoint resume assumes sequential completion; partial-write between checkpoint and content not flagged (Operations/Reliability; operational convention) (SUBJ-004)

## Project-Wide Findings
— None — (no role emitted a `Project-Wide:` prose mark; all findings are task-scoped. 0 marks received, 0 retained.)

## Post-Council Clarifications
— None — (no material questions per any role; see §Material Questions). Consensus Document effective version: v1. Status label: `Resolved` (clarifications not required).

## Escalation References
— None — (no `blocked-in-scope` or `blocked-escalation` at any round).

## Footer
— No cross-session findings. (promotion gate log: 0 marks received, 0 retained.)
Consensus classification: **Conditionally resolved.** Session integrity: engine pin draft@9662fb7 / draft-freeze-1 immutable; no edits to draft/, docs/, tools/, backlog/ during session; pre-flight OK; engine-sync OK.

## Downgraded Critical Findings
— None — (no role raised a `critical` finding; Reliability's torn-JSONL was self-demoted high→medium on reasoned failure-mode analysis, not via the invalid-justification auto-downgrade rule).

---

## Appendix A: Normalization Matrix (23 rows × 5 cols)
| Subject ID | Severity | Stance | Key Finding (≤2 lines) | From Role |
|---|---|---|---|---|
| SUBJ-001,003 | medium | support | Dual brief_version mutation (CA-3 + Post-Council) | Architect |
| SUBJ-002,003,004 | medium | support | Prose-only project-wide → Action Item schema gap; tool contract not inline | Architect |
| SUBJ-005 | low | support | CA-3 skip semantics declarative only, no transition predicate | Architect |
| SUBJ-004 | low | support | Consolidation prompt lacks Post-Council resume hook | Architect |
| SUBJ-001,003,004 | info | support | Engine copy fidelity confirmed, no drift | Architect |
| SUBJ-005 | info→medium | support | Crash-resume complete for code-Moderator only (revised R1) | Architect |
| SUBJ-001,003 | info | support | Two-zone layout consistent spec↔draft | Architect |
| SUBJ-003,005 | high→medium | support | Torn JSONL last line, no recovery rule | Reliability |
| SUBJ-003 | medium | support | Hash-provenance determinism gap (prose hash) | Reliability |
| SUBJ-001,004 | medium | support | Severity-first tie-break nondeterminism | Reliability |
| SUBJ-001,005 | medium | support | invalid-format escalation self-parsing | Reliability |
| SUBJ-001 | low | support | Prose-only project-wide marking scope creep | Reliability |
| SUBJ-004 | low | support | Checkpoint resume assumes sequential completion | Reliability |
| SUBJ-003,004 | high→medium | support | CA-3+Post-Council ~8q stacking (softened R1) | Human-Centric |
| SUBJ-003 | medium | support | CA-3 long role-name scanning cost | Human-Centric |
| SUBJ-002 | medium | support | Two-zone discoverability needs walkthrough | Human-Centric |
| SUBJ-004 | medium | support | DELTA view under-signalled | Human-Centric |
| SUBJ-003 | low | support | Status labels self-describing (positive) | Human-Centric |
| SUBJ-003 | low | support | Progressive disclosure of Resolved labels (positive) | Human-Centric |
| SUBJ-004 | high(CONTEXT) | support | Skeleton lacks two-pin header instruction | Operations |
| SUBJ-003,001 | medium | support | Provenance run hand-typed, no snippet | Operations |
| SUBJ-001 | medium | support | Dedup threshold 0.7 hardcoded/opaque | Operations |
| SUBJ-003,005 | medium | support | Post-Council learning round no crash-recovery | Operations |
| SUBJ-003 | low | support | No observability hook for session state | Operations |
| SUBJ-003 | low | support | engine-sync advisory exit codes — stale risk | Operations |

## Appendix B: Convergence Clusters (HEURISTIC — promotion candidates, operator decides)
- **Cluster 1 — fallback extraction/provenance under-specification** (Architect #2, Reliability #2/#5, Operations #2/#3): three roles independently surface the prose-derived extraction/provenance fragility. Combined weight justifies elevating A2 in the fix plan. Not auto-promoted.
- **Cluster 2 — asymmetric crash-resume coverage** (Reliability #1, Operations #4, Architect revised): CA-3 partial (no torn-line rule), Post-Council none. Justifies A1. Not auto-promoted.
- **Cluster 3 — first-time-orchestrator runbook gap** (Human-Centric #2/#4, Operations #1/#2, Reliability #4): five manual-operation under-signals. Justifies A5. Not auto-promoted.
