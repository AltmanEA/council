# Consensus Document — sess-gate-3

## Session header
- worktree-path: /home/pn/projects/council-dev
- mode: dev-dogfood
- MODE: dev-dogfood/v2@draft-freeze-1
- engine: draft@9662fb7
- pin: draft-freeze-1
- arbiter: v0.6.1@3d29792
- classification: Complex
- roster: Architect, Reliability & Security Specialist, Human-Centric Designer (locked Core) + Operations Engineer (Extended, analyzer-recommended, operator-approved)
- analyzer: enabled (review-analyzer.json / .md; operator ACCEPTED 2026-11-29)
- ca3: ran (service-agents/ca3-clarify.jsonl; 7 signals, 5 questions, 5 answers merged, 0 dismissed; brief v2, v1 archived)
- Status: completed

## Summary Position
All four activated roles returned **stance: support**; statuses agree×1 (HCD), concerns×3 (Architect, Reliability — mitigated, Operations). The session-artifact lifecycle of the v2 draft engine (consolidation contract Steps 0–5, two-zone Consensus Document + promotion gate, extract/backlog tooling contract) is executable in fallback mode with no gate-blocking defect and no critical finding; every surviving theme is a skeleton-completeness or determinism refinement routed to the post-window fix plan. Session integrity held: pin immutable, zero edits to draft/docs/tools/backlog, pre-flight OK, engine-sync OK.

## Consolidation Progress
- Step 0 Inventory: ✓ expected 4 from brief, received 4
- Step 1 Normalize: ✓ 23 rows from 4 roles
- Step 2 Dedup: ✓ 12 merged rows, 0 conflicting pairs, 4 convergence clusters
- Step 3 Consensus: ✓ conditionally resolved
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: ✓ (main body under 300 lines; matrix → Appendix A)

--- CONSOLIDATION CHECKPOINT --- Step 0 Inventory — expected 4, received 4 (Architect, Reliability & Security, Human-Centric Designer, Operations Engineer); extended roster permitted by protocol
--- CONSOLIDATION CHECKPOINT --- Step 1 Normalize — 23 rows from 4 roles
--- CONSOLIDATION CHECKPOINT --- Step 2 Dedup — 12 merged rows, 0 conflicts flagged, 4 HEURISTIC convergence clusters
--- CONSOLIDATION CHECKPOINT --- Step 3 Consensus — conditional
--- CONSOLIDATION CHECKPOINT --- Step 4a Analysis — 12 rows placed
--- CONSOLIDATION CHECKPOINT --- Step 4b Determination — sections filled
--- CONSOLIDATION CHECKPOINT --- Step 4c Draft — main body under 300 lines

## Decision
**Conditionally resolved.** The consolidation contract, two-zone Consensus Document structure, and promotion-gate tooling pass gate window G session #3: mechanically executable by a fallback orchestrator at pin draft-freeze-1, confirmed against two live consolidations; no critical finding, no disagreement, no escalation. Three high-severity structural refinements (skeleton header/MODE snippet, capture-time hash determinism, intra-step 4c replay guard) route to the post-window fix plan; sessions #4/#5 of this window must hand-carry the canonical `MODE:` line.

## Rationale
- **Convergent (Operations + HCD + Architect, 3 roles):** the consolidation skeleton is structurally incomplete — no copyable `MODE:`/pin header snippet; both prior gate docs mechanically miss rule 2's MODE predicate (orchestrator-verified). Single-file skeleton fix protects window sessions #4/#5. [SUBJ-004, SUBJ-005]
- **Convergent (Architect + Reliability, converged in round 2):** provenance hash is non-reproducible from disk alone — orchestration transforms text (condense/re-type) between capture and hashing. Compatible with operator Q2 (prose+hash sufficient) if a mandatory "save raw snippet before transform" step is added; hash utility is otherwise a fingerprint, not a verifiable digest. [SUBJ-001, SUBJ-002, SUBJ-003]
- **Convergent (Reliability + Operations + Architect, 3 roles):** intra-step partial write in Step 4c replays on resume, duplicating content and silently exceeding the 300-line cap; checkpoints guard step boundaries only. Calibrated high (not critical): footer/validator catch drift post-hoc, never gating a verdict. [SUBJ-001]
- **Convergent (HCD + Operations + Reliability + Architect, 4 roles):** checkpoint convention friction — dual-format (delimiter + progress line) for 4a–4c plus Step 0 line omission in gate #2 prove the resume heuristic is under-signalled; unified delimiter format plus idempotent anchors is the agreed remedy direction. [SUBJ-001, SUBJ-004]
- Positive (all roles): two-pin header compliance confirmed in both prior sessions; extraction tool bridges three field-naming registers correctly in code; dedup threshold accepted per operator Q4; promotion gate worked as designed at 0-retention both gates; this session's own consolidation exercised Steps 0–5 + checkpoints end-to-end without ambiguity.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 draft/session-consolidation-prompt.md | Conditionally Agreed | Steps 0–5 executable; 4c replay guard + checkpoint format unification → fix plan |
| SUBJ-002 service-contract §Consensus Document Structure | Conditionally Agreed | Two-zone + footer layout coherent; field-mapping register table (pre-Moderator) → fix plan |
| SUBJ-003 extract_project_findings.py + backlog-schema | Conditionally Agreed | parse→validate→dedup→patch contract matches prose; hash determinism step + exit-0 observability → fix plan; threshold accepted (Q4) |
| SUBJ-004 Live gate evidence (gate #1/#2) | Conditionally Agreed | Two pins compliant; MODE line mechanically absent (skeleton root cause); Step 0 checkpoint omission in gate #2 confirmed |
| SUBJ-005 arbiter-gate-rules rules 2–4 | Conditionally Agreed | Rule-2 canonical predicate = rule text read by arbiter (operator Q5); prior sessions at arbiter discretion on MODE gap |

## Conflicts & Disagreements
— None — (no opposing stances on any shared subject). Two intra-session tensions were resolved in-round, not left open: (a) Architect vs Reliability on provenance-hash severity — Reliability adopted Architect's fixed-disk-reference remedy, severity converged at high; (b) HCD round-1 factual error (claimed 4a–4c checkpoints only in the Progress table) corrected by orchestrator verification — both live docs carry full `---` delimiter lines; restated in round 2. Architect Rec-5 (retroactive sess-gate-2 checkpoint fix) withdrawn per audit-trail precedent (sessions/* immutable; WIP L33).

## Reservations
- **Architect:** three-register field mapping (skeleton `origin:` ↔ wire `origin_session` ↔ backlog `related_subjects`) is correct in code but declared nowhere — acceptable now, required-fix for the code-Moderator era (SUBJ-001, SUBJ-005).
- **Reliability & Security:** intra-step 4c replay gap unmeasured in production (no interruption yet); severity held high — visibility ≠ prevention (SUBJ-001).
- **Operations Engineer:** rule-2 MODE predicate remains mechanically unmet for sessions #1/#2 — verdict relies on arbiter discretion per Q5; arbiter guidance should codify remediable-formatting treatment (SUBJ-005).
- **Human-Centric:** two-zone semantics remain unexposed (0 retention both gates); quick-reference box is the minimal fix (SUBJ-002).

## Open Questions
- Does `_split_metadata()` mis-parse summaries containing the `·` separator or backticks — silent provenance corruption vector? (Architect)
- Should the dedup threshold value be surfaced in `dedup-candidates.md` so adjudication is informed? (Architect, Operations)
- Should the arbiter codify missing-MODE as remediable formatting when both pins are present? (Operations)
- Is the "write `— None —` for empty sections" anti-pattern machine-checkable as a post-condition? (Reliability)

## Material Questions (per role)
— None — All CA-3 ambiguities (precedence, provenance sufficiency, exit-0 observability, threshold acceptance, rule-2 predicate) were resolved by operator answers before Phase 1; no surviving open question would flip any role's position (all roles support). No Post-Council questionnaire required.

## Action Items
| # | Action | Role hint | Priority | Scope |
|---|--------|-----------|----------|-------|
| A1 | Add copyable header snippet to consolidation skeleton Step 4c: canonical `MODE: dev-dogfood/v2@<pin>` + `engine:`/`arbiter:`/`pin:` lines (closes rule-2 mechanical compliance for future sessions) | Operations + HCD + Architect | high | task |
| A2 | Mandate "save raw finding snippet to disk" step between Phase 2 end and Step 4a; hash computed over that exact file only (determinism within prose premise, operator Q2-compatible) | Architect + Reliability | high | task |
| A3 | Unify checkpoint emission: single `--- CONSOLIDATION CHECKPOINT ---` delimiter format across Steps 0–4c; add idempotent section anchors (e.g. `<!-- STEP_END: 4a -->`); decide Progress-table fate (remove per HCD vs separate summary per Ops) in fix session | HCD + Reliability + Architect + Operations | high | task |
| A4 | Declare canonical field-mapping table (skeleton ↔ wire schema ↔ backlog template) in service-contract §BacktickedProvenanceSchema, cross-referenced from skeleton + tools/README | Architect | medium | task |
| A5 | Skeleton usability: Two-Zone Quick Reference box + copyable provenance-run snippet under Action Items | HCD | medium | task |
| A6 | Tooling observability: unconditional stdout outcome marker in extract_project_findings.py (EXIT: clean/skip/empty + marks_received) and one-line dedup-threshold rationale in tools/README | Reliability + Operations | low | task |
| A7 | Record in rehearsal-plan/arbiter context: missing-MODE handling guidance for rule-2 tally of sessions #1/#2 (arbiter decision, not a draft edit) | Operations | low | task |

## Task Findings
1. [high] Skeleton omits canonical MODE/pin header snippets → both live gate docs mechanically miss rule 2's MODE predicate; defect reproduces in every session (Operations + HCD + Architect, 3-role convergence; orchestrator-verified). SUBJ-004, SUBJ-005
2. [high] Provenance hash non-reproducible from disk: text transform between capture and hashing breaks the audit chain even under prose-sufficiency premise; fix = fixed disk reference point (Architect + Reliability converged). SUBJ-001, SUBJ-002, SUBJ-003
3. [high] Intra-step Step 4c partial-write replay duplicates content and can silently exceed the 300-line cap; checkpoints guard boundaries only (Reliability + Operations + Architect; calibrated high — post-hoc detection exists, prevention does not). SUBJ-001
4. [high] Checkpoint friction: dual-format (delimiter + progress line) for 4a–4c, and gate #2's missing Step 0 line prove the resume convention is under-signalled (HCD + Operations + Reliability + Architect; HCD finding restated after round-1 factual correction). SUBJ-001, SUBJ-004
5. [medium] Three-register field naming (skeleton/wire/backlog) correct only via code; no prose declares the mapping — opacity for validators, required pre-Moderator (Architect). SUBJ-001, SUBJ-005
6. [medium] Exit 0 conflates appended / exact-skip / no-items; stdout echo exists but is conditional (empty runs silent). Not gate-blocking per operator Q3 — footer log accepted as observability; marker still worthwhile for programmatic consumers (Operations + Reliability). SUBJ-003
7. [medium] Two-zone promotion path invisible: 0 retention across both gates, no quick-reference, no live example; zone separation invariant unenforced (HCD + Architect). SUBJ-002, SUBJ-004
8. [low] Provenance-run syntax (8 fields, hand-typed, no template) — high cognitive load at write-back stress point; snippet template closes it (HCD; gate #1 #7 lineage). SUBJ-004
9. [low] Dedup threshold 0.7 false negatives, accepted per operator Q4; remaining residue = documentation of calibration rationale in tools/README (Reliability + Operations; gate #1 #8 re-reference). SUBJ-003
10. [low] Torn checkpoint line forces full replay of later sub-steps (sequential-completion assumption); redundant-work risk, calibrated medium→low with convergence on gate #1's torn-JSONL precedent (Reliability). SUBJ-001
11. [info] Main-body/appendix decidability for Post-Council growth resolved by whole-section appendix move (Ops/HCD consensus); no numeric cap needed (HCD informational). SUBJ-001
12. [info] Rule-2 tally of gate #1/#2 now depends on arbiter reading rule text (operator Q5): two pins met, MODE absent → arbiter discretion documented in reservations (Operations). SUBJ-005

## Project-Wide Findings
— None — (no role emitted a `Project-Wide:` prose mark; all findings task-scoped per gate #2 channel precedent. Promotion gate log: 0 marks received, 0 retained.)

## Post-Council Clarifications
— None — (no material questions per any role; see §Material Questions. Consensus Document effective version: v1. Status label: `Resolved` (clarifications not required).)

## Escalation References
— None — (no `blocked-in-scope` / `blocked-escalation` at any round).

## Footer
— No cross-session findings. (promotion gate log: 0 marks received, 0 retained.)
Consensus classification: **Conditionally resolved.** Session integrity: engine pin draft@9662fb7 / draft-freeze-1 immutable throughout Phase 1 → consensus-doc; no edits to draft/, docs/, tools/, backlog/; pre-flight OK; engine-sync OK (9662fb7d). Canonical MODE line carried in this session's header (A1 self-application).

## Downgraded Critical Findings
— None via auto-downgrade rule. Reasoned calibrations recorded: R&S provenance finding medium→high (adopted Architect determinism argument); Architect retro-fix Rec withdrawn (audit precedent), severity labels "major" normalized to enum {high, medium, low} per severity enum; R&S non-canonical status "concerns mitigated" normalized to `concerns`.

---

## Appendix A: Normalization Matrix (23 rows × 5 cols, final-round)
| Subject ID | Severity | Stance | Key Finding (≤2 lines) | From Role |
|---|---|---|---|---|
| SUBJ-004,005 | high | support | MODE/pin snippets absent from skeleton; rule-2 predicate unmet in live docs | Operations |
| SUBJ-004,005 | high | support | Skeleton omission = systemic first-time-orchestrator trap | Human-Centric |
| SUBJ-004 | medium | support | MODE gap root cause structural, not drift; accepted pending Q5 | Architect |
| SUBJ-001,002,003 | high | support | Provenance hash non-reproducible (capture→hash transform gap) | Architect |
| SUBJ-001,003 | medium→high | support | Hash determinism reclassified; fixed disk reference mandated | Reliability |
| SUBJ-001 | high | support | Step 4c intra-step replay duplicates content, cap breach | Reliability |
| SUBJ-001 | high | support | 4c replay confirmed; footer reveals post-hoc only | Operations |
| SUBJ-001 | medium | support | Intra-step idempotency gap; section anchors remedy | Architect |
| SUBJ-001,004 | high | support | Checkpoint dual-format burden + Step 0 omission (restated) | Human-Centric |
| SUBJ-001 | medium | support | Sequential resume assumption; torn line → replay | Reliability |
| SUBJ-001 | medium | support | Format split mid-document confuses first-timer; Step 0 omitted | Operations |
| SUBJ-001,005 | medium | support | Three-register naming divergence, code-only mapping | Architect |
| SUBJ-003 | medium | support | stdout conditional; empty runs silent; exit-0 conflation | Operations |
| SUBJ-003 | low | support | Exit-code conflation, footer compensates per Q3 | Reliability |
| SUBJ-002,004 | medium | support | Two-zone discoverability; 0-retention invisibility | Human-Centric |
| SUBJ-002,004 | low | support | Zone separation unenforceable, advisory only | Architect |
| SUBJ-004 | low | support | Provenance-run 8-field hand-typing cognitive load | Human-Centric |
| SUBJ-003 | low | support | Dedup threshold rationale undocumented (value accepted) | Operations |
| SUBJ-003 | info | support | Threshold false negatives; rarely exercised at 0-retention | Reliability |
| SUBJ-001 | info | support | Post-Council appendix-move resolves cap decidability | Human-Centric |
| SUBJ-002 | info | support | Zero-retention feedback loop; live example cheapest fix | Human-Centric |
| SUBJ-001 | info | support | Step 5 self-check format-blind to checkpoint divergence | Human-Centric |
| SUBJ-005 | info | support | Rule-2 tally of #1/#2 at arbiter discretion (Q5) | Operations |

## Appendix B: Convergence Clusters (HEURISTIC — promotion candidates, operator decides)
- **Cluster 1 — skeleton completeness** (Ops + HCD + Architect on MODE/pin snippets; HCD provenance snippet; HCD quick-reference): one file (consolidation skeleton) absorbs four recommendations; drives A1, A5.
- **Cluster 2 — hash determinism** (Architect + Reliability converged round 2): capture-time raw-snippet disk write as fixed reference; drives A2. Compatible with operator Q2 acceptance.
- **Cluster 3 — checkpoint executability** (4 roles): dual-format + Step 0 omission + intra-step replay; drives A3. Remedy directions partially in tension (remove progress table vs keep separate summary) — fix session decides.
- **Cluster 4 — tooling observability within accepted limits** (Reliability + Operations): exit-0/empty-run signal + threshold rationale; drives A6. Explicitly non-gating per operator Q3/Q4.
