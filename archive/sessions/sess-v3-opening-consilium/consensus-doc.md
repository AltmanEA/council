# Consensus Document — v3 Opening Consilium (A1 validation council V1)

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-opening-consilium
- **roster:** Core locked (Architect, Reliability & Security Specialist, Human-Centric Designer) + Extended (Operations Engineer, analyzer-recommended, accepted)
- **analyzer_enabled:** true · **enable_clarification_pass:** true · **ca3_skipped:** false (trace: `service-agents/ca3-clarify.jsonl`; brief amended to v2)
- **complexity:** complex (C1/C2/C3) · **discussion rounds used:** 1 of ≤2 (operator closed at convergence)

## Decision

The v3 cycle scope is fixed as a **tagged two-zone roadmap**, carried in `WIP.md`
(primary operator-navigable carrier, per operator ruling Q4; this consensus-doc
holds provenance only). Zone `GATE` = correctness-critical, must complete before
switch-over; zone `DEFERRED` = carried as known risk or consumer-gated.

1. **SUBJ-002 (crash-resume/atomicity, BLG-sess-swi-1) → GATE, severity critical
   (merged).** Concrete failure mode: session interrupted between a phase-N file
   write and the phase-(N+1) swap emits a `consensus-doc.md` referencing decisions
   never materialized in engine state → mixed stale/fresh artifact chain,
   irreproducible outcomes (unmitigated by single-operator fallback; SIGHUP/OOM).
   Minimal fix surface: WAL + atomic rename per phase, driven by the skeleton
   layer. **Sequencing decision (Architect, uncontested after round 1):** the A-2
   skeleton fix is the architectural *precondition* of swi-1 (the atomic swap
   needs a skeleton that enforces phase transitions) — sequence A-2 → swi-1 as
   separate commits, one track.
2. **SUBJ-003 splits into two dispositions (operator Q1: swi-1/swi-3 are two
   independent tracks).** R#1 F1–F3 (brief-header `pin:` carrier, purpose-marker
   guard, pin-vs-brief coherence) → **GATE**: header-carrier defects written by
   every fallback council and read by every downstream consumer; enforceable as
   skill-wrapper/prose guard rails, no code restructuring (Maximum simplicity).
   swi-3 core + BLG-sess-fix-4 → **DEFERRED** as registered known risk: no
   runtime consumer (operator Q2), near-zero marginal cost today, re-verified by
   fresh dogfood on v3 draft post-V3; "defer, do-not-close".
3. **SUBJ-004 (code-based Moderator / Layer-2 adapter) → DEFERRED,
   consumer-gated.** Runtime consumer has not appeared under any candidate
   trigger (planned-commit / programmatic-caller / volume — operator ruling).
   No code this cycle. **Stagnation tripwire (ops safeguard, not a gate rule):**
   if the code-Moderator is not materially planned within 2 operational council
   cycles from this consilium → escalate to operator for immediate
   freeze/proceed decision (precedent: BLG-sess-sel-3 2-cycle rule).
4. **L31 manifest enrichment → DEFERRED** (enrichment ≠ correctness).
   **BLG-sess-swi-2 (skeleton MODE/pin defect):** accepted as known adjudication
   tax until the A-2 track lands; ADJUDICATION-1 covers gate-time form-gap
   remediation.
5. **Selector validation cadence committed:** V2 = first fresh dogfood (Mode B)
   after substantive `draft/` edits; V3 = stress-test after V2 produces
   telemetry; **only V3 unlocks A6 code rights** (operator Q5). V2 blocks V3 by
   ordering; no separate stress-loop infrastructure.
6. **Intake mechanisms adopted (HCD, adopted with caps):** per-zone inline tags
   with stable ordering; `★` marks new-intake items, sorted first within zone,
   max two ★ per zone; GATE zone cap ≤6 items; backlog archaeology processed in
   a separate follow-up session; per-session fallback cost baseline (duration,
   operator touchpoints, replay events) recorded at session close as
   non-gating observability for future gate decisions.

## Subjects — outcomes
| Subject | Outcome |
|---|---|
| SUBJ-001 v3 scope & prioritization | **agreed** — two-zone roadmap in WIP.md; intake mechanisms adopted |
| SUBJ-002 crash-resume/atomicity | **agreed** — GATE; critical (merged); A-2 → swi-1 sequence, one track |
| SUBJ-003 registered-vs-enforced | **conditionally agreed** — R#1 F1–F3 GATE; swi-3 core + fix-4 DEFERRED (reservation R2 below) |
| SUBJ-004 code-Moderator | **agreed** — DEFERRED, consumer-gated, with 2-cycle tripwire |

## Role reservations
- **R1 (HCD, resolved):** initial critical finding "four-class parallel overload"
  downgraded to high by orchestrator (critical-justification rule: no concrete
  failure mode named); concern cleared in round 1 via adopted zone format + caps.
- **R2 (Ops, noted):** preferred SUBJ-003 enforcement fixes pre-gate; concedes
  deferral given operator "triage premature", but records that fix-4 and header
  guards carry recurring per-session manual cost while deferred.
- **R3 (R&S, noted):** stance null — defers final scope judgment to operator;
  insisted (kept as action item AI-7) on full closure of BLG-sess-sel-1 as
  pre-finalization hygiene of the guarantee taxonomy.

## Open questions (informational, carried)
- Does the arbiter zero-critical gate rule count an unresolved swi-1 finding at
  gate time, or would it be recategorized, and by whom? (R&S)
- Should GATE items gain an optional `[BLOCKED_BY: <reason>]` annotation? (HCD)
- Tripwire cadence: 2 cycles for all deferred tracks, or 1 for critical-path?
  (Ops — defaulted to 2 per sel-3 precedent; revisit at next consilium.)

## Task Findings (consolidated, highest-severity-merge)
- [critical] SUBJ-002 — interrupted phase write yields consensus over never-materialized engine state; mixed stale/fresh artifacts (Architect raised, R&S conceded at merge)
- [high] SUBJ-003 — registered-but-unenforced amendments: silent divergence approved-vs-operational (R&S, Architect)
- [high] SUBJ-003 — R#1 F1–F3 coherence defects propagate to all downstream consumers (Architect)
- [high] SUBJ-004 — indefinite fallback without tripwire = zombie-deferral disguised as validation readiness (Ops)
- [high] SUBJ-001 — four parallel finding-classes at intake crowd out new ideas (HCD; downgraded from critical, R1)
- [medium] SUBJ-001 — V1 selector slot must not burn budget on speculative gate analysis (Architect)
- [medium] SUBJ-002 — crash replay cost 30–60 min/session at current depth (Ops)
- [low] SUBJ-001 — manual fallback is human-mediated SPOF for all consistency checks (R&S, Project-Wide)

## Project-Wide Findings
- [x] BLG-sess-v3-opening-consilium-1 · [high] · Four finding-classes discussed in parallel overload solo operator at intake · why: High cognitive switching cost crowds out new-idea intake · APPROVE
- [x] BLG-sess-v3-opening-consilium-2 · [low] · Manual fallback makes consistency checks human-mediated single point of failure · why: Missed human check propagates silently across invariants · APPROVE
- [x] BLG-sess-v3-opening-consilium-3 · [medium] · Candidates requiring a new component are gate-blocking by default · why: Silent scope growth via new services breaks simplicity · APPROVE
- (4th mark — stagnation-tripwire-as-pattern [Ops] — DISMISS: kept local as WIP tripwire line, not promoted)
- Gate ledger: 4 marks received, 3 retained.

## Action Items
- [ ] AI-1 A-2 skeleton fix: skeleton enforces phase-transition structure; prerequisite of AI-2. `scope: task · subjects: SUBJ-002 · origin: sess-v3-opening-consilium/architect`
- [ ] AI-2 swi-1 crash-resume atomicity: WAL + atomic rename per phase in fallback artifact writing (prose contract + wrapper), sequenced after AI-1; Mode B dogfood sessions on draft. `scope: task · subjects: SUBJ-002 · origin: sess-v3-opening-consilium/architect,reliability-security`
- [ ] AI-3 R#1 F1–F3 skill-wrapper guard rails: brief-header `pin:` carrier, purpose-marker guard, pin-vs-brief coherence assertion (prose/wrapper, no code). `scope: task · subjects: SUBJ-003 · origin: sess-v3-opening-consilium/architect,reliability-security`
- [ ] AI-4 Register swi-3 core + BLG-sess-fix-4 as known-risk (deferred), re-verify via fresh v3-draft dogfood post-V3. `scope: task · subjects: SUBJ-003`
- [ ] AI-5 L31 manifest enrichment — deferred (default = deletion applies if dogfood shows no consumer). `scope: task · subjects: SUBJ-001`
- [ ] AI-6 Selector validation commitment: V2 = first fresh dogfood after substantive draft edits; V3 after V2 telemetry; A6 code rights only via V3. `scope: task · subjects: SUBJ-004`
- [ ] AI-7 Close BLG-sess-sel-1 (operator; A3 markers landed) as pre-finalization hygiene. `scope: task · subjects: SUBJ-003`
- [ ] AI-8 Record per-session fallback cost baseline at close (duration, touchpoints, replays), non-gating. `scope: task · subjects: SUBJ-001`
- [ ] AI-9 Schedule separate backlog-archaeology session after new-intake stabilizes. `scope: task · subjects: SUBJ-001`
- [ ] Four promoted project items (scope: project) — see Project-Wide Findings, extracted via `tools/extract_project_findings.py`; plus selector-evidence ledger entry. Provenance runs:
  - `scope: project · origin: sess-v3-opening-consilium/human-centric-designer · review: review-human-centric-designer · subjects: SUBJ-001 · severity: high · summary: Four finding-classes discussed in parallel overload solo operator at intake · impact: High cognitive switching cost crowds out new-idea intake · hash: sha256:4c5c4c077ffa9159de9f10b46a708a4ba11088127f5b7aa7d14cfd05c29e1502`
  - `scope: project · origin: sess-v3-opening-consilium/reliability-security-specialist · review: review-reliability-security · subjects: SUBJ-001 · severity: low · summary: Manual fallback makes consistency checks human-mediated single point of failure · impact: Missed human check propagates silently across invariants · hash: sha256:e130f32977d02785fba56daba3367838b70c7e5eb24e31c63aaceb2810d543dd`
  - `scope: project · origin: sess-v3-opening-consilium/architect · review: review-architect · subjects: SUBJ-001 · severity: medium · summary: Candidates requiring a new component are gate-blocking by default · impact: Silent scope growth via new services breaks simplicity · hash: sha256:ab80b76501bf08b5f951ccae16ef28a733c8b5beef010e311a8aada56bc82f0f`
  - `scope: project · origin: sess-v3-opening-consilium/orchestrator · review: review-operations-engineer · subjects: SUBJ-004 · severity: low · summary: Selector V1 validation evidence ledger (consilium 1/3, normal load) · impact: A6 code decision requires V1-V3 evidence chain · hash: sha256:d418a0f05cb1da11d4c704485673b6207c0adcda3c5649ffd922a6802e1030f7`

## Escalations
None. No blocked-in-scope / blocked-escalation at any round.

## Critical findings downgraded for invalid justification (transparency)
- HCD "four-class parallel overload" — critical → high (no concrete failure mode named at capture).

## A1 Validation Overlay — Selector V1 evidence
- Selector invocations this session: **2** (Layer 2, docs-only, `reveal_code=False`; audits: `selector-SEL-V1-001.md`, `selector-selector-call-sess-v3-opening-consilium.md`; first call returned empty message but wrote its audit — retry re-ran the query).
- Telemetry per call: call SEL-V1-001 — `tokens_used=4218`, `files_read=12`, `audits_written=1`, `manifest_sha256_verified=true (claimed)`; call selector-call-… — `tokens_used≈2900`, `files_read=14`, `audits_written=1`, `manifest_sha256_verified=true` with `manifest_sha256=N/A` (honest prose-mode declaration).
- Fact-attribution: all facts trace to sections verified present in the attributed files (Guarantees matrix, Crash Semantics, §5.5 Migration Protocol, Phase 5 Extension, Namespace Rule) — **wrong source attributed: 0**. Line-number citations approximate (drift, low severity).
- **Incidents: fabricated fact = 1** — audit `SEL-V1-001` records `manifest_sha256=8a7c4d2b…` not matching actual `d5e30bbf…` (sha256sum docs-manifest.yaml); placeholder-pattern hash, `manifest_sha256_verified=true` claim therefore false. Companion miscount: second audit claims 49 manifest entries (actual 38) while the first claims 38 (correct). Target was 0 → **V1 recorded PASS-with-defect**, defect registered for evidence chain, not silenced.
- Anomalies: budget overrun >8K tokens / >40 files — none (both calls within ceilings). Manifest drift between discover() and read — none observed (file stable). Unverified manifest_sha256 — yes, SEL-V1-001 (prose-mode call produced a hash value it could not have computed; violates spec §Guarantee classes anti-fabrication mandate, LLM SELF-MONITORED layer).
- Intermediate status: **validation 1/3 — baseline cleanliness NOT clean** (1 fabricated integrity field). Per operator Q5: V1 certifies baseline only; A6 code rights require V3 regardless; the hash-fabrication defect must be addressed (guard in skill prose/roles) before or during V2.
- Registered: `BLG-sess-v3--4` (extract-tool-generated ID; task-brief's intended name `BLG-sess-selector-evidence` — naming note below) in `backlog/project-backlog.md` via `tools/extract_project_findings.py` (exit 0, no dedup candidates).
- Selector audit: `selector-SEL-V1-001.md`

### Backlog naming note (for operator)
Promoted entries received tool-derived IDs `BLG-sess-v3--1..4` (extract tool derives ID from first 8 chars of session ID). The task-brief expected ledger name `BLG-sess-selector-evidence`; renaming would require a manual backlog edit (prohibited for agents — sole-writer rule), so operator may reconcile via annotation or accept tool IDs.

---
Backlog visibility: active — BLG-sess-sel-1 critical/open; BLG-sess-sel-2 high/open; BLG-sess-sel-3 high/open; BLG-sess-swi-1/2/3 medium/open; BLG-sess-fix-1/2/4 medium/open; BLG-sess-fix-5/6/7 low/open; + 4 new from this session. Resolved since previous session: — none (2026-11-30 purge was pre-session).
