# Consensus Document — sess-gate-arbiter-1

## Session header
- worktree-path: /home/pn/projects/council-dev
- MODE: dev-dogfood/v1-arbiter
- mode: dev-dogfood (arbiter session conducted by the v1 engine)
- engine: v0.6.1@3d29792
- arbiter: v0.6.1@3d29792
- window: gate-G @ draft@9662fb7 / draft-freeze-1 (sessions #1–#3)
- roster: Architect, Reliability & Security Specialist, Human-Centric Designer (locked Core, rule 1 — no Extended, no analyzer)
- analyzer: disabled (rule 1 invariant; meta-task exemption)
- ca3: not run (enable_clarification_pass: false; adjudication context pre-embedded in brief)
- Status: completed

## Summary Position
All three Core roles returned **status: agree** with a convergent recommendation: count all three window sessions and issue **GATE VERDICT: PASS**. The sole rule-2 gap (canonical `MODE:` line mechanically absent in `sess-gate-1`/`sess-gate-2`, lowercase `mode:` present) has a root cause in the engine consolidation skeleton, discovered and self-repaired by the window itself in gate #3; all three sessions carry both artifacts, both pins, unified `draft@9662fb7`, and `completed` status. The arbiter exercises documented discretion (ADJUDICATION-1) and records a bounded precedent.

## Consolidation Progress
- Step 0 Inventory: ✓ expected 3 from brief, received 3 (Architect, Reliability & Security, Human-Centric Designer)
- Step 1 Normalize: ✓ 15 rows from 3 roles
- Step 2 Dedup: ✓ 9 merged rows, 0 conflicting pairs, 2 convergence clusters
- Step 3 Consensus: ✓ resolved (all agree; reservations recorded, no blocks, no opposing stances)
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: ✓ (main body under 300 lines; matrix → Appendix A)

--- CONSOLIDATION CHECKPOINT --- Step 0 Inventory — expected 3, received 3 (locked Core per rule 1)
--- CONSOLIDATION CHECKPOINT --- Step 1 Normalize — 15 rows from 3 roles
--- CONSOLIDATION CHECKPOINT --- Step 2 Dedup — 9 merged rows, 0 conflicts, 2 HEURISTIC clusters
--- CONSOLIDATION CHECKPOINT --- Step 3 Consensus — resolved (all agree)
--- CONSOLIDATION CHECKPOINT --- Step 4a Analysis — 9 rows placed
--- CONSOLIDATION CHECKPOINT --- Step 4b Determination — sections filled
--- CONSOLIDATION CHECKPOINT --- Step 4c Draft — main body under 300 lines

## Decision
**GATE VERDICT: PASS** (see §Verdict). Gate window G satisfies arbiter-gate-rules rules 2–5 with one named, bounded discretionary adjudication (ADJUDICATION-1, MODE-line counting), all three roles concurring.

## Tally Table (rules 2–4 compliance per session)

| Session | task-brief | consensus-doc | engine pin | arbiter pin | MODE line | Status | Counted |
|---|---|---|---|---|---|---|---|
| sess-gate-1 | ✓ | ✓ | draft@9662fb7 ✓ | v0.6.1@3d29792 ✓ | lowercase `mode:` only — canonical form absent (skeleton root cause) | completed | **yes** (discretion, ADJUDICATION-1) |
| sess-gate-2 | ✓ | ✓ | draft@9662fb7 ✓ | v0.6.1@3d29792 ✓ | lowercase `mode:` only — canonical form absent (skeleton root cause) | completed | **yes** (discretion, ADJUDICATION-1) |
| sess-gate-3 | ✓ | ✓ | draft@9662fb7 ✓ | v0.6.1@3d29792 ✓ | canonical `MODE: dev-dogfood/v2@draft-freeze-1` ✓ (self-applied A1) | completed | **yes** (strict) |

Pin-chain verification (arbiter-run, mechanical): `git rev-list -n1 draft-freeze-1` = `9662fb7` = declared engine sha in all six artifacts; all three briefs and consensus-docs declare `engine: draft@9662fb7`, `pin: draft-freeze-1`, `arbiter: v0.6.1@3d29792` mutually consistently (rule 3 unified pin ✓; rule 4 statuses ✓ — `conditionally resolved` is a consensus classification, not a session status; all three declare `Status: completed`).

## Adjudications

### ADJUDICATION-1 — MODE-line counting: discretionary (3:0)
**Question:** rule 2 requires the canonical `MODE: dev-dogfood/...` line; sessions #1/#2 carry only lowercase `- mode: dev-dogfood` (semantically equivalent declaration, non-canonical form). Strict reading ⇒ both uncountable ⇒ <3 completed ⇒ rule 6 FAIL + window restart. Discretionary reading ⇒ both countable ⇒ rule 5 satisfied ⇒ PASS.
**Ruling:** discretionary count. Grounds, per role convergence:
1. **Sanction scope.** Rule 2's non-counting consequence is textually scoped to «Отсутствие артефакта или пина» — artifacts and pins, all present and consistent. The MODE predicate is named, but the enumerated sanction does not reach it; rule 4's `completed` definition binds MODE to status, creating an under-determined gap at exactly this case (SUBJ-001).
2. **Root cause = engine, not sessions.** The pinned consolidation skeleton contains no copyable MODE/pin header snippet (gate-3 finding F1, 3-role convergence, orchestrator-verified). Sessions #1/#2 faithfully reproduced the skeleton output; their orchestrators could not have known. A strict FAIL would punish compliant sessions for a toolchain defect and discard three consolidations that demonstrably executed the draft (SUBJ-002–004).
3. **In-window self-repair.** Gate #3 diagnosed the root cause, self-applied the fix (A1), and prescribed hand-carrying the line for sessions #4/#5 — the dogfood property rule 5 tests (draft executable / self-auditable on itself) is affirmatively demonstrated by this very defect cycle (SUBJ-004/005).
**Bounded precedent (recorded, per all three roles):** *missing canonical MODE **form**, with both pins present and consistent, a semantic mode-declaration present, and root cause traced to a known engine-skeleton defect ⇒ remediable formatting, session countable.* The precedent does **not** extend to a wholly absent mode declaration, absent/mismatched pins, or absent artifacts — those remain non-countable under rule 2 as written. Codification routes to the post-window fix plan (A-1 below), not silently to rule text.

### ADJUDICATION-2 — Disposition of role-raised criticals (3:0)
- **Architect** raised a critical (strict-reading tally collapse) and self-downgraded it to **high** for missing a concrete failure mode per the engine's invalid-justification rule — recorded in §Downgraded Critical Findings.
- **Human-Centric** raised a critical (uncodified discretion ⇒ arbitrary-enforcement risk; failure mode: future arbiters waive rule-2 predicates routinely, eroding gate integrity). The verdict **closes it in-session**: ADJUDICATION-1 states the ruling with bounded grounds, and A-1 routes codification — the finding's own remedy is executed by this document.
- **Reliability & Security** raised no critical; its waiver-precedent concern (high) is likewise addressed by the bounded-precedent language.
No unclosed critical findings remain from the arbiter's roles (rule 5 condition met).

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 arbiter-gate-rules rules 2–5, 7 | Agreed | Rule 2 sanction-scope gap identified; bounded precedent recorded; rule-text amendment candidate → fix plan |
| SUBJ-002 sess-gate-1 artifacts | Agreed | Rule-2 substance satisfied; MODE form absent (skeleton cause) → counted per ADJUDICATION-1 |
| SUBJ-003 sess-gate-2 artifacts | Agreed | Same disposition as SUBJ-002; Step 0 checkpoint omission confirmed as second skeleton under-signal |
| SUBJ-004 sess-gate-3 artifacts | Agreed | Strict rule-2 compliance; self-applied A1 evidences executability-on-self |
| SUBJ-005 Window-level unified pin / executable-on-self | Agreed | Pin chain mechanically verified to tag; 3 full consolidations at one pin, no session broken by draft contradiction |

## Rationale
- **Convergent (all 3 roles):** count sessions #1/#2 under a named bounded precedent; issue PASS with codification routed to the fix plan — structural intent of rule 2 (artifact presence, pin identity, traceability) fully met; MODE-form gap is remediable formatting with engine root cause.
- **Convergent (Architect + HCD):** strict application would sanction sessions for an engine defect discovered *by the window itself*, discarding the window's strongest positive evidence (self-diagnosis + self-repair) and signaling an enforcement culture of «engine-generated defect = orchestrator fault».
- **Convergent (R&S + HCD):** discretion without codification is itself the risk — hence the bounded-precedent wording in ADJUDICATION-1 plus fix-plan codification (skeleton snippet A1 first; rule-2 amendment candidate next freeze).
- **R&S (isolated, high):** prose-only enforcement chain (pin immutability, commit audit, advisory pre-flight) is the accepted fallback-mode residual — registered, not gate-blocking (fallback per §1.5, enforcement backlog for code-Moderator already open).
- Positive (all roles): footer/pin claims form a consistent audit chain across the window (identical pins, completed statuses, no-edit claims, pre-flight OK, engine-sync OK); zero unclosed critical findings in all three window docs; every surviving window finding is calibrated high/medium/low and routed to the fix plan.

## Role Reviews (final round, condensed — full positions)

### Architect Review — Status: agree
Summary: all three sessions satisfy rule 2's core intent; the MODE gap is a remediable formatting omission rooted in the engine skeleton, discovered and fixed mid-window; strict predicate textually unmet, so explicit arbiter discretion required. Findings: strict mechanical count collapses the tally on one predicate [high, self-downgraded from critical]; root cause systematic skeleton defect (sessions failed identically, not by drift) [high]; gate #3 proves the fix actionable and pin chain perfect at `draft@9662fb7` [high]; draft executability verified — 3 consolidations, no draft contradiction breakage, rule 4 statuses compliant [info]; two echo defects (lowercase `mode:` in briefs; gate #2 missing Step 0 checkpoint) confirm skeleton under-signaling, not runtime issues [medium]. Recommends: discretionary count → PASS; skeleton A1 immediately; codify remediable-formatting treatment.

### Reliability & Security Specialist Review — Status: agree
Summary: support with concerns — no unclosed critical blocks PASS under rule 5; pins/status claims consistent window-wide; the MODE waiver must be an explicit recorded ruling, not implicit discretion. Findings: prose-only enforcement chain (pin immutability / commit audit / advisory pre-flight) is the residual reliability surface [high]; discretionary counting without codified exception criteria erodes rule 2 across future windows [high — addressed by ADJUDICATION-1 bounded language]; provenance-hash non-determinism persists for existing artifacts pending A2 [medium]; Step 4c intra-step replay can silently breach the 300-cap under interruption [medium]; footer chain consistency verified window-wide — no inter-document contradiction [info]. Recommends: codify the ruling in consensus body (done); prioritize provenance raw-snippet mandate in the fix plan; plan 4c-idempotency checks for the code-Moderator era.

### Human-Centric Designer Review — Status: agree
Summary: strict application would be unfair — the defect was the engine skeleton producing every session identically, not orchestrator negligence; count the sessions, codify the precedent. Findings: uncodified discretion risks arbitrary future enforcement [critical — closed in-session by ADJUDICATION-1, see §Adjudications]; sessions carry semantic MODE intent, keyword case is the sole variance [high]; root cause discovered mid-window; strict reading retro-penalizes an instruction gap [high]; counting-vs-discarding sets the enforcement-culture signal — counting-with-documentation aligns with trust and Maximum simplicity [medium]; #3's self-fix creates a timing asymmetry, not a diligence difference — and is itself evidence of executability-on-self [medium]. Recommends: codify remediable-formatting precedent; count all three with explicit rationale; skeleton snippet as P0 of the fix plan.

## Reservations
- **Reliability & Security:** agree-with-concerns — the waiver stands only with the bounded-precedent language and its fix-plan codification actually landing; absent that, precedent erosion is the predictable failure mode (SUBJ-001).
- **Architect:** rule-2 text should be amended next freeze to state whether the MODE line carries the non-counting sanction or is remediable formatting — the arbiter should not legislate from the bench twice (SUBJ-001).
- **Human-Centric:** clarify in rule text whether «отсутствие строки» covers form-deviation (case/format) vs wholly-absent declaration (SUBJ-001).

## Conflicts & Disagreements
— None — (all three roles concur on discretionary counting and PASS; strict-reading consequences were argued, not opposed).

## Open Questions
- Should the bounded precedent be mirrored into `rehearsal-plan.md`/arbiter guidance now, or travel only in the fix plan (gate-3 A7 channel)? (Architect)
- Should `mode:`/`MODE:` normalization get a deterministic checker (post-Moderator BLG candidate), or remain a prose convention? (Architect, R&S)
- Apply the codified precedent as forward-looking policy only, or as the interpretive lens this window already exercised? (HCD — this verdict treats it as always-intended-but-underspecified, restated interpretively.)

## Action Items (post-window fix plan routing — arbiter does not edit draft/)
| # | Action | Source | Priority |
|---|--------|--------|----------|
| A-1 | Codify the bounded precedent («missing MODE *form* + both pins + semantic declaration + engine root cause = remediable formatting») in arbiter guidance / rehearsal-plan; register rule-2 text-amendment candidate for the next freeze | ADJUDICATION-1; gate-3 A7 | high |
| A-2 | Skeleton header snippet fix (gate-3 A1) first in the fix plan — closes MODE/pin mechanical compliance for all future sessions | gate-3 A1; all 3 roles | high |
| A-3 | Provenance raw-snippet disk-reference mandate (gate-3 A2) ahead of checkpoint unification — closes the hash non-reproducibility vector | R&S | high |

## Verdict

**GATE VERDICT: PASS**

Rule-by-rule (arbiter-gate-rules, sole-owner text):
1. **Rule 1 (состав арбитра):** this session — single session on v1 engine `v0.6.1@3d29792` (no alias), locked Core three roles, no Extended, no analyzer, zero edits to `draft/` — compliant.
2. **Rule 2 (вход):** all three sessions carry `task-brief.md` + `consensus-doc.md` with both pins (`engine: draft@9662fb7`, `arbiter: v0.6.1@3d29792`). Canonical `MODE:` line mechanically present in #3 only; #1/#2 counted under **ADJUDICATION-1** (documented discretion, bounded precedent; sanction text scoped to artifacts/pins; engine-skeleton root cause; in-window self-repair).
3. **Rule 3 (единый пин):** all six artifacts declare `draft@9662fb7`; tag `draft-freeze-1` → `9662fb7` (arbiter-verified). No intra-window sha shift. Compliant.
4. **Rule 4 (статусы):** all three `Status: completed` with consensus-doc + pins; MODE predicate folded into rule-2 adjudication above; no aborted / premise-drift / invalid sessions. Compliant with ADJUDICATION-1.
5. **Rule 5 (проход):** ≥3 completed on the unified pin (3/3 counted); zero unclosed critical findings from the arbiter's own roles (ADJUDICATION-2); draft executable on itself — three full consolidations at the frozen pin, no session broken by a draft contradiction, and the window's own defect-discovery/repair cycle is affirmative evidence. Satisfied.
6. **Rule 6 (провал):** no freeze violation, no <3-completed condition, no critical protocol defect found by the arbiter. Not triggered.
7. **Rule 7 (формат):** this section + tally table + rationale present. Compliant.
8. **Rule 8 (pre-flight):** window engine `.engine/draft-freeze-1/` pre-flight OK at window opening; arbiter's v1 engine `engine-links: BROKEN 2` is v1-exempt (frozen legacy `../docs/...` form), not a window defect. Compliant.

**Consequence (per rule 7 and the task brief):** with the operator's approve of this verdict, this consensus-doc + the window artifacts become the basis for `switch-over-procedure.md` step 1 (pre-conditions 0.1–0.5). The advisory reservations (rule-2 text amendment, precedent codification A-1, skeleton fix A-2) belong to the post-window fix plan and do not condition the verdict (Instant operator approval — no gating).

## Escalation References
— None — (no `blocked-in-scope` / `blocked-escalation` at any round).

## Downgraded Critical Findings
- **Architect F1** critical→high — strict-reading tally-collapse finding; invalid justification for critical per engine rule (no concrete failure mode beyond tally collapse named); self-downgrade recorded for transparency.
- **Human-Centric F1** critical — retained-then-closed: justification named a concrete failure mode (routine future waiver of rule-2 predicates); closed in-session by ADJUDICATION-1's bounded-precedent language + A-1 routing (not a downgrade; disposition recorded per ADJUDICATION-2).

## Appendix A: Normalization Matrix (15 rows × 5 cols, final-round)
| Subject ID | Severity | Stance | Key Finding (≤2 lines) | From Role |
|---|---|---|---|---|
| SUBJ-002,003,005 | high | support | Strict reading collapses tally on MODE-form predicate; rule text under-determined | Architect (crit→high) |
| SUBJ-002,003,004 | high | support | Root cause = skeleton omission; sessions failed identically (systemic, not drift) | Architect + HCD |
| SUBJ-003,004,005 | high | support | Gate #3 self-applied fix proves actionability; pin chain perfect at 9662fb7 | Architect |
| SUBJ-002,003,004 | medium | support | Echo skeleton under-signals: lowercase mode: in briefs; gate #2 Step 0 omission | Architect |
| SUBJ-001 | high | support | Prose-only enforcement chain (pin/audit/preflight) — accepted fallback residual | Reliability |
| SUBJ-001,005 | high | support | Waiver without codification erodes rule 2 in future windows | Reliability + HCD |
| SUBJ-001,002,003 | medium | support | Provenance-hash non-determinism persists for existing artifacts (A2 pending) | Reliability |
| SUBJ-001 | medium | support | Step 4c intra-step replay; 300-cap breach vector under interruption | Reliability |
| SUBJ-002,003,004,005 | critical→closed | support | Uncodified discretion ⇒ arbitrary-enforcement risk; closed by bounded precedent | Human-Centric |
| SUBJ-002,003 | high | support | Semantic MODE intent present; keyword case is the sole variance | Human-Centric |
| SUBJ-004,005 | high | support | Strict reading retro-penalizes an instruction gap the engine exposed | Human-Centric |
| SUBJ-005 | medium | support | Counting signal = trust culture; discarding = «engine fault charged to orchestrator» | Human-Centric |
| SUBJ-004 | medium | support | #3/#1-2 asymmetry is timing of self-fix, not diligence; evidences executability | Human-Centric |
| SUBJ-005 | info | support | Draft executability verified; rule 4 statuses compliant; rule 5 positive evidence | Architect |
| SUBJ-002,003,004 | info | support | Footer/pin audit chain consistent window-wide; no inter-doc contradiction | Reliability |

## Appendix B: Convergence Clusters (HEURISTIC)
- **Cluster 1 — discretionary count with codification** (all 3 roles): identical recommendation across roles — count, PASS, bound the precedent, codify in fix plan. Drives ADJUDICATION-1 and A-1.
- **Cluster 2 — skeleton completeness as root remediation** (Architect + HCD, gate-3 lineage): A1/A-2 single-file fix prevents recurrence window-wide; echoes gate-1 #7 and gate-3 F1. Drives A-2.

## Footer
— No cross-session findings — (arbiter session, verdict-only authority; promotion gate: 0 marks received, 0 retained).
Session integrity: arbiter pins `v0.6.1@3d29792` immutable; window pin `draft@9662fb7` / `draft-freeze-1` untouched; no edits to draft/, docs/, tools/, backlog/, or other sessions' artifacts during this session; no analyzer or CA-3 artifacts produced (rule 1 / brief config). Advisory per Instant operator approval: verdict informs the operator's approve; never gates.
