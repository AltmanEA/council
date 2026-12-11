# Consensus Document — Pre-Council Grill (Hybrid A+): Implementation Design

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session-id: sess-pre-council-grill-impl
date: 2026-11-26
status: resolved-conditional

## Decision and Rationale

The Council converged (3× `agree`, 1× `concerns` resolved by operator ruling) on the
implementation design for the Pre-Council Grill (Hybrid A+), continuing consensus
`sess-pre-council-grill-v2`.

### D1. CA-3 contract and artifact schema (SUBJ-001)

- Canonical CA-3 artifact: `sessions/<id>/service-agents/ca3-clarify.jsonl` (path already
  fixed in `protocol-core` §Service Agents — no rename). Single consolidated file, O(1)
  in role count, write-once append semantics, records with monotonically increasing
  `sequence_id` (per session, starting at 1):
  - `{type: "signal_input", origin_role, text, sequence_id, timestamp}` — each role
    concern (≤`clarification_concern_max` per role);
  - `{type: "synthesized_question", question_id, text, priority: high|medium|low,
    origin_role: [roles], sequence_id, timestamp}` — ≤`clarification_question_max`;
  - `{type: "answer_merge", brief_snapshot_hash, sequence_id, timestamp}` — written at
    brief amendment.
- `brief_snapshot_hash` = `sha256(task-brief.md)` at merge time, recorded in
  `answer_merge` and carried on all records of the pass; re-validated at the start of
  every Phase 1 role invocation; mismatch → `PROT.003` brief-chain flag, session held
  for operator resolution. (R&S HIGH, closed.)
- Role-signal solicitation: one single-pass invocation per active role,
  ≤2 bullet concerns, brief alone as input; no cross-role deliberation; the orchestrator
  prefixes collection with the framing line `[SIGNAL GATHERING — single-pass, not a
  re-review]` (HCD). Signals are inputs, not position statements.
- Synthesized questions persisted to `ca3-clarify.jsonl` BEFORE presentation to the
  operator; on resume the persisted set is re-presented verbatim, never regenerated
  (HCD/R&S — non-determinism trust guard).
- CA-3 runs only after scenario preview approval (Pre-Phase 0 step 4) and only when the
  bound scenario sets `enable_clarification_pass: true` (default `false`); Simple/meta
  tasks skip unconditionally (session economy).
- Operator answers arrive as one batched numbered reply; `DISMISS: <n>` (pre-council
  sense) = question n is not merged into the brief; answered questions merge as brief v2.

### D2. Operator-facing presentation (SUBJ-001/004)

- One batched block, format adopted verbatim from the Phase 5 Extension checklist:
  `- [ ] Q<n> [<Full Role Name(s)>]: <text> · why: <one-line decision driver>` plus the
  `DISMISS: <n>` instruction line. Full role names in tags; all contributing roles
  listed on multi-origin questions (HCD R3/R4).
- After answers: one-line merge confirmation before Phase 1 opens, e.g.
  `Brief v2: <k> answers merged, <m> dismissed → Phase 1` (HCD).
- `enable_clarification_pass` stays in the bound scenario definition (configuration),
  not the step-4 preview (HCD R5).

### D3. Orchestration flow — Moderator mode (SUBJ-002)

- No new phase states. The pass is a guarded pre-1 gate in the state machine:
  after step-4 approval, when the pass is active, `phase_state = awaiting-operator`
  with `pending_operator_action: "CA-3 clarification questions"` disambiguating it from
  escalation context (Architect/Ops/HCD). `resume_phase: 1`.
- Manifest progress marker: `pre_phase_0: {state: pending|complete, completed_at,
  brief_version_before}`. Crash-resume rules (`execution-runtime` §Crash Semantics):
  - `pre_phase_0.state == complete` → skip the whole pre-phase block;
  - signals present, `ca3-clarify.jsonl` absent/corrupt → re-collect nothing, re-run
    synthesis only;
  - `ca3-clarify.jsonl` present (presented flag) → re-present persisted questions.
- Deterministic durable write order: signals → synthesis → operator answers →
  brief amendment batch → manifest (`brief_version++`, `pre_phase_0.state = complete`).
- **CA-3 failure policy (operator ruling, see R1):** on synthesis failure
  (LLM outage/timeout/prompt violation) the pass does NOT silently proceed. The
  orchestrator presents the raw role signals in the same block under a labeled
  fallback section with a one-time decision: `ACCEPT` (raw signals recorded into
  `ca3-clarify.jsonl` as informational context; brief unchanged; manifest
  `clari_pass_skipped: true` + `skip_reason: synthesis_failed`) or `ABORT`
  (skip pass entirely, brief unchanged). In Moderator mode this is
  `awaiting-operator` + `pending_operator_action: "CA-3 unavailable — ACCEPT raw signals / ABORT pass"`;
  an `EscalationRecord`, where written, carries frozen-enum
  `escalation_reason: information-gap` with precise cause in event payload detail
  (no enum extension). No verbatim-proceed-without-operator vector exists.

### D4. Brief versioning (SUBJ-003)

- Single canonical `sessions/<id>/task-brief.md` (always current version) + prior
  versions archived under `sessions/<id>/service-agents/brief-archive/v<N>.md`
  (audit/reconstruction only; chain integrity is carried by `brief_snapshot_hash`).
- Shared discipline with the post-council Clarification Round: `brief_version` in
  `SessionManifest` starts at 1 (original), increments monotonically on CA-3 pre-council
  merge (→2) and on post-council supplement merges (→3+). `task-brief-amended.md` remains
  the post-council supplement presentation file; canonical current brief is always
  `task-brief.md`.
- Atomic batch write for amendment: archive copy written and fsynced first, then
  `task-brief.md` temp→fsync→rename. Resume rule: if `brief-archive/v<N>.md` exists but
  `task-brief.md` still hashes to v(N) (i.e. `brief_snapshot_hash` matches pre-amend
  value), the overwrite was interrupted — re-apply deterministically (R&S mechanism
  objection closed by write ordering, no two-phase commit needed).
- Phase 1 roles MUST be presented the current-version brief; MAY flag contradictions
  against archived prior versions (already in `service-contract` §`brief_version`).

### D5. Fallback-mode Grill procedure (SUBJ-004, `draft/index.md`)

New subsection after the Pre-Phase 0 analyzer section, "Clarification Pass — Hybrid
Grill (CA-3)": procedure mirrors D1–D4 with the orchestrating agent acting as CA-3
under the `[draft]` prompt-contract (one short LLM pass, ~2K in / ~1K out):
skip guard (simple/meta early-return, recorded) → per-role single-pass subagents →
`ca3-clarify.jsonl` (signals + synthesis + answer_merge records, monotonic
`sequence_id`) → one batched ≤5-question block → answers → brief amendment batch with
archive → merge-confirmation line → Phase 1. Prohibited: role-to-role discussion,
second rounds, per-role signal files (signals live in the single jsonl). Trace:
`sessions/<id>/service-agents/ca-run.jsonl` append-only with monotonic sequence,
validated by `check_all.py` (advisory).

### D6. Propagation hygiene (SUBJ-005, same changeset)

- `execution-runtime`: pre-1 clarification gate row in §Phase State Machine; §Artifact
  Assembly Order gains the pre-phase writes; §Crash Semantics gains the pre-phase
  resume rules; CA-3 named where only CA-1/CA-2 appear.
- `planned-architecture/layer-1.md` §Auxiliary Agents note: CA-1, CA-2 → CA-1, CA-2, CA-3.
- `draft/session-task-brief-template.md`: gains `enable_clarification_pass` field
  (default `false`) if absent.
- Glossary: new term **Role Signal** (одиночный сигнал роли CA-3), distinguished from
  Phase 2 findings.

## Reservations

- **Architect (on D3 failure policy):** preferred deterministic pass-through (raw
  signals to Phase 1, no operator round-trip) — "infrastructure failure ≠ policy
  decision". Outvoted: fail-safe precedent (never default to proceed) and R&S risk
  category ownership favor the operator gate. Reservation recorded.
- **Ops (minor):** `ca-run.jsonl` partitioning deferred; revisit only on observed
  contention.

## Rejected / Deferred

- New `escalation_reason` enum value `service-unavailable` — rejected (frozen enum;
  cause carried in event payload detail).
- Merkle-root `brief_chain_root` — rejected for MVP (per-record `brief_snapshot_hash`
  suffices; **Maximum simplicity**).
- `ca3-synthesis.jsonl` renaming — rejected (canonical name `ca3-clarify.jsonl` fixed in
  `protocol-core`).
- `preceding_consensus_sha256` task-brief header binding (R&S MEDIUM) — **deferred**:
  general session-lineage concern, not Grill-specific; candidate for a dedicated session.
- Per-role `ca3-signals-<role>.md` files — rejected in favor of consolidated jsonl
  (O(1), single audit surface).

## Operator Decision Points

- **R1 (decided by operator at approval):** CA-3 failure policy = operator gate
  (ACCEPT raw signals / ABORT), not silent pass-through. Recorded as R&S-owned call.

## Action Items

1. `protocol-core` §Service Agents/§Pre-Phase 0: CA-3 mechanics (records, snapshot hash,
   failure gate, solicitation framing, DISMISS sense).
2. `service-contract`: `Ca3ClarifyRecord` record types; `pre_phase_0` manifest object;
   `clari_pass_skipped`/`skip_reason`.
3. `execution-runtime`: state-machine gate, artifact assembly, crash-resume rules,
   CA-3 name propagation.
4. `planned-architecture/layer-1.md`: CA-3 in service-agent note (patch).
5. `draft/index.md` + `draft/session-task-brief-template.md`: fallback Grill procedure
   and scenario field.
6. Glossary: Role Signal term.

## References

- Precedent: `sess-pre-council-grill-v2` (Hybrid A+), `sess-post-council-questionnaire-v2`
  (checklist format, `brief_version++`, hash-chained supplement).
- Reviews: `review-architect.md`, `review-rs.md`, `review-hcd.md`, `review-ops.md`;
  discussion round 1 in session directory.
