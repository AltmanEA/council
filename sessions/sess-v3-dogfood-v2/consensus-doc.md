# Consensus Document — sess-v3-dogfood-v2 (R4: fallback cost baseline contract)

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@3f1fa67
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-dogfood-v2
- **backlog_id:** BLG-sess-v3--4
- **roster:** Core locked (Architect, Reliability & Security Specialist, Human-Centric Designer); analyzer off (meta-task exemption); CA-3 economy-skipped (ca3_skipped: true, reason meta)
- **complexity:** moderate · **discussion rounds used:** 1 of ≤2

--- CONSOLIDATION CHECKPOINT --- Step 4a Analysis — 14 merged rows placed (matrix in consolidation-working.md)
--- CONSOLIDATION CHECKPOINT --- Step 4b Determination — 10 sections filled
--- CONSOLIDATION CHECKPOINT --- Step 4c Draft — ~150 lines main body

## Decision

R4 adopts a **Footer-borne plain-text cost-baseline contract** for fallback sessions:
the contract TEXT has a single owner — `session-consolidation-prompt.md` Step 4c/Footer
(with anchor definitions and the verbatim non-gating clause), plus one reference line in
`index.md` §Session workspace convention, both edited in ONE commit (Durable-write-contract
sync precedent). The baseline RECORD is a single plain-text line in the consensus-doc
Footer: `— Cost baseline: duration=<v> · touchpoints=<v> · replays=<v>` — each value an
observed integer or the literal `N/A` (never blank/zero/dash), honesty framing attached,
written once at Phase 5 exit, never in `wal.jsonl`, never auto-generated, never revised
in place. Pending 3 operator clarifications (C1 duration source, C2 touchpoint anchor,
Q3 crash rule) the design is complete.

## Rationale

- Convergent (all 3 roles): Footer placement is the only discoverable carrier — anywhere else the baseline is abandoned because reading costs more than recording (HCD critical); the skeleton already owns `## Footer`, so contract text belongs there with the index reference line (Architect critical SPLIT-FORMULATION; SEL-V2-002 C1 confirms skeleton is existing owner of Footer — adding a line = skeleton edit, ONE-commit sync applies).
- Convergent (all 3): non-gating must be protected verbatim — a baseline quietly becomes a gate through repeated implicit thresholding (RelSec critical SUBJ-004); prohibition clause: `Non-gating observability only; implicit threshold detection through repeated baseline analysis is prohibited.` No thresholds/alarms/BLG derived from baseline values (SEL-V2-002 C5/F11: BLG auto-generation must not ride the baseline).
- Convergent (all 3): every value observed-with-provenance or literal N/A — fabricated-numbers precedent (SEL-V1 placeholder hash, BLG-sess-v3--4) shows self-monitoring without provenance produces confident falsehoods (RelSec high).
- Convergent (all 3): immutability via git history — one-shot write at Phase 5 exit; corrections = new commit + Action Item note, no Footer revision (matches Commit-audit-as-primary-error-control).
- Convergent (all 3): baseline stays out of `wal.jsonl` (WAL is phase-transition journal; mixing observability metrics = schema creep, Architect high WAL-MISUSE; crash-gap handled by N/A fallback rule — see Q3).
- Isolated: anchor definitions for `touchpoint`/`replay` must live in the skeleton (all 3) — terms have ZERO occurrences repo-wide (SEL-V2-002 C4 verified by orchestrator grep); glossary landing per documentation-rules §4.2 is a follow-up decision (Q not needed — see Action Items).

## Subjects with Outcomes

| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 fields | Conditionally Agreed | duration/touchpoints/replays agreed as the field set; duration SOURCE (C1) and touchpoint definition (C2) pending operator Q1/Q2 |
| SUBJ-002 contract placement | Agreed | sole owner = consolidation-prompt Step 4c + one index.md ref line, ONE-commit sync |
| SUBJ-003 record carrier/format | Conditionally Agreed | Footer single line, key=value, never in WAL; crash-rule pending Q3 (C-Res) |
| SUBJ-004 boundaries | Agreed | verbatim non-gating clause; no BLG auto-generation; manual orchestrator population; immutability via git |

## Conflicts & Disagreements

- C1 (SUBJ-001): HCD — duration is a neutral wall-clock delta (Phase 1 entry → Phase 5 exit), auto-computation preserves nothing of agency; RelSec — timestamps are instrument-dependent, auto-value creates false precision and gaming surface, operator-observed only. Both high. → operator Q1.
- C2 (SUBJ-001): touchpoint anchor — Architect: state-modifying operator interactions; HCD: atomic operator replies (approve/answer/dismiss/DECISION, one reply = one touchpoint); RelSec: additionally active content consumption. Medium each. → operator Q2.
- C3 (SUBJ-003, low, resolved by consolidation): format glyphs — HCD labeled line with `·` separators adopted (grep-visible keys, one-pass skim, diff-friendly); both roles' semantics identical.

## Reservations

- RelSec: support is conditional on the contract sentences (sole-carrier declaration, verbatim non-gating prohibition, honesty framing per value, immutability one-shot, no-auto-generation, N/A mandate) being carried IN the skeleton text, not merely implied; and on the crash-mid-Footer N/A fallback rule (Q3) being codified before dogfood-V2 usage.

## Open Questions

- Which exact file+line holds the verbatim non-gating clause vs anchor definitions (both proposed skeleton Step 4c — placement precision required for change-commit drafting; SEL-V2-002 G5). [consolidated: skeleton Step 4c block, one section]
- Should `touchpoint`/`replay` land in the glossary (documentation-rules §4.2 multi-used-term rule) in the same change-commit or a follow-up via Documentation Worker? (SEL-V2-002 G1; glossary is docs/ → Write Rule applies.)
- Does blanket no-auto-generation over-restrict mechanically observable counters (touchpoints from WAL transition count, replays from role re-invocations)? (SEL-V2-002 C7 philosophical tension; current consensus keeps human/orchestrator-manual with observed provenance.)
- Skeleton line-budget: 280 lines today; anchor definitions + clause + placeholder ≈ +10–15 lines → still <300 cap, but Step 4c text must be drafted compactly (G3).

## Material Questions (per role)

- Reliability & Security Specialist: open questions indices 0 (crash-mid-Footer N/A fallback) and 2 (post-commit correction authority) are material.
- Human-Centric Designer: index 0 (crash recompute sufficiency) material; touchpoint/replay edge cases fold into C2.
- Architect: none material after round 2.

## Action Items

- [ ] D1 (change-commit, pending operator approve): `draft/session-consolidation-prompt.md` Step 4c — insert baseline block: (i) Footer line format `— Cost baseline: duration=<v> · touchpoints=<v> · replays=<v>` with N/A rule; (ii) honesty framing per value `[no anomaly detected by operator during observation]`; (iii) verbatim clause `Non-gating observability only; implicit threshold detection through repeated baseline analysis is prohibited.`; (iv) sole-carrier + one-shot immutability sentences; (v) anchor definitions (final wording per Q1/Q2/Q3); attributed to orchestrator via provenance run convention. `scope: task · subjects: SUBJ-002,SUBJ-003 · origin: sess-v3-dogfood-v2/orchestrator`
- [ ] D2 (same commit as D1 — sync rule): `draft/index.md` §Session workspace convention — one reference line pointing to consolidation prompt as sole owner of the baseline contract. `scope: task · subjects: SUBJ-002`
- [ ] D3 (via Documentation Worker, after approve): glossary entries for `touchpoint` / `replay-event` (session-cost sense) — documentation-rules §4.2; lands as separate documentation commit, not inside D1/D2 (different tree + Write Rule). `scope: task · subjects: SUBJ-001`
- [ ] D4: WIP.md — R4 row → done-marker after change-commit lands; V2 evidence entry into `backlog/project-backlog.md` BLG-sess-v3--4 after session close (per kickoff §5.2). `scope: task · subjects: SUBJ-001`
- [ ] D5 (kickoff-doc hygiene, implementation file): kickoff §4 cites `.engine/3f1fa67/roles/` which does not exist in any engine tree (role identity lives in engine index.md §Base Roles + protocol-core §1) — fix kickoff template wording in a separate non-draft commit. `scope: task · subjects: SUBJ-001`
- [ ] AI-8 (upstream, sess-v3-opening-consilium) → resolved by D1–D3 landing.

## Task Findings

Consolidated 14-row matrix drives the Decision; per-role full findings in
`review-*.md` (Appendix reference: full normalization matrix + checkpoint ledger in
`consolidation-working.md`). Selector contradiction-check (SEL-V2-002 C1–C7, G1–G7)
fully considered: C1/C5/C6 folded into Decision wording; C4→D3; C7→Open Question 3;
G2 handled by Q1/Q2 outputs feeding anchor text; G4 (future SessionManifest migration)
noted informational — Footer key=value kept portable.

## Project-Wide Findings

— None — (no role carried `Project-Wide:` marks this session).

## Post-Council Clarifications

- [ ] Q1 (Reliability & Security Specialist; Human-Centric Designer): Duration source — auto-computed wall-clock delta or operator-observed estimate? · why: decides whether the field is machine-populated (violates manual rule) or operator-asserted (false-precision risk); both roles call it material · Options: [A: operator-observed estimate, honest N/A if not tracked / B: orchestrator-computed delta from session start, provenance-tagged]
- [ ] Q2 (Human-Centric Designer; Architect; RelSec): Touchpoint anchor — what counts? · why: definitions differ materially → cross-session comparability, the baseline's only purpose · Options: [A: atomic operator replies that modify council state (approve/answer/dismiss/DECISION), one reply = one touchpoint / B: all state-modifying interactions incl. tool-authorized probes / C: A plus active content consumption]
- [ ] Q3 (RelSec; HCD): Crash between baseline computation and consensus-doc write — rule? · why: RelSec holds crash-mid-Footer ambiguity open as pre-dogfood-V2 must-have; distinguishes "not recorded" from "deliberate N/A" · Options: [A: on resume, any incomplete Footer baseline → all fields literal N/A (never guessed) / B: recompute from wal.jsonl phase timestamps where available, else N/A]

## Escalation References

— None — (no blocked-in-scope / blocked-escalation at any round).

## Footer

Active BLG: BLG-sess-v3--4 (open — Selector V2 evidence pending post-session entry). Resolved since previous session: — none new. Promotion gate log: 0 marks received, 0 retained.
— Cost baseline: duration=74m · touchpoints=2 · replays=0. [no anomaly detected by operator during observation; provenance: orchestrator-observed — duration from wall-clock entry 14:10Z→present (estimate), touchpoints = 2 operator chat interactions (kickoff, consolidation hold), replays = 0 full Phase 3 reruns observed]

## Clarification Supplement Log

- answered: Q1=B (duration — orchestrator-computed delta, provenance-tagged), Q2=A (touchpoint — atomic state-modifying operator reply), Q3=B (crash — recompute from wal.jsonl where recoverable, else literal N/A) · dismissed: none · unresolved-archived: none
- brief amended to v2 (`task-brief-amended.md`, supplement sha256:a151a405d3136d7c…)
- learning round 1 delta table:

| role | subject | pre | post | delta |
|---|---|---|---|---|
| RelSec | SUBJ-001 duration | oppose auto-compute (concerns) | agree/support | false-precision narrowed to acceptable via provenance tagging; WAL-only recovery + N/A satisfies crash-integrity (Q3 closed) |
| HCD | SUBJ-001/003 | agree/support | agree/support | none — all three answers match HCD recommendations |

- Consensus Document effective version: v2 (label: **Resolved**, clarifications complete, 1 of 2 rounds used)

## Downgraded Critical Findings

— None — (all critical findings carried concrete failure modes + subject references).

## Consolidation Progress

- Step 0 Inventory: ✓ expected 3, received 3
- Step 1 Normalize: ✓ 29 rows from 3 roles
- Step 2 Dedup: ✓ 14 merged, 2 conflicts (C1, C2) + 1 low resolved (C3)
- Step 3 Consensus: ✓ conditionally resolved
- Step 4a Analysis: ✓ 14 rows placed
- Step 4b Determination: ✓ sections filled
- Step 4c Draft: ✓ main body within budget
