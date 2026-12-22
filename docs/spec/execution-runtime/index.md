# Execution Runtime & Session Lifecycle
<!-- @id: D-VXTXVE5QXZ | @annotation: Layer-1 Execution Runtime spec: control plane, phase machine, persistence, escalation routing | @version: 1 | @status: draft | @changelog: applied p1-card2-5QXZ -->

id: execution-runtime
Version: 0.9.0
Status: draft
Abstraction: protocol
references: [service-contract, operator-ingress]
changelog-path: CHANGELOGS/execution-runtime.changes.md

---

## Scope
<!-- @id: E-07R3W8SVDJ | @annotation: Module boundary of Layer 1: what it owns and what Layers 0 and 2 keep -->

Defines Layer 1 as the Execution Runtime: module boundaries, the deterministic control plane, the phase state machine, artifact assembly, session persistence, escalation routing, and the namespace rule between fallback and code Moderator. Artifact fields are defined in `service-contract/index.md`; operator delivery is defined in `archive/operator-ingress/index.md` (SUPERSEDED, archived).

## Layer 1 Boundaries
<!-- @id: E-8J3EXV5YAA | @annotation: Boundaries of Layer 1 and the ports it exposes upward and downward -->

Layer 1 is the Execution Runtime. It contains a deterministic Moderator and non-deterministic execution units (Role Agents and Auxiliary Agents). Layer 2 is External Interfaces / Adapters; it calls Layer 1 and never calls Layer 0. The Layer 0 rule is unchanged: only Layer 1 calls Layer 0.

| Module | Responsibility | May import |
|--------|----------------|------------|
| `orchestrator/` | Phase state machine, Moderator, consensus and escalation routing | `agents/`, `scenario/`, `persistence/`, Layer 0 |
| `agents/` | Role Agents, Auxiliary Agents, `RoleAgentFactory`, `get_model()` | `scenario/`, Layer 0 parser types |
| `scenario/` | `ScenarioLoader`, scenario validation | Layer 0 catalog types |
| `persistence/` | Manifest, phase files, atomic writes, locks | — |

Import rules: `orchestrator/` may import the other modules; `agents/` MUST NOT import `orchestrator/`; only `agents/` may call `get_model()`; `orchestrator/` MUST NOT import it directly; Layer 1 MUST NOT import Layer 2.

## Deterministic Control Plane
<!-- @id: E-TT8J1W0Q9X | @annotation: The no-LLM control plane: which decisions are deterministic and why -->

Moderator control flow and every phase, consensus, and escalation decision are deterministic functions of validated role outputs. No LLM participates in control flow or safety verification. The Moderator may read free text only for display; it never interprets it to make a decision. Scenario loading falls back to `default-council-session` (see `scenario/default-council-session.yaml`) when no explicit `scenario_id` is provided in the session manifest.

## Phase State Machine
<!-- @id: E-4H4AQ357T8 | @annotation: Phase state machine: transitions and the role statuses driving them -->

States: `1` task submission, `2` individual review, `3` discussion, `4` consensus check, `5` resolution, plus `awaiting-operator`, `resolved`, `failed`.

| From | To | Guard |
|------|----|-------|
| 1 | 2 | Task validated; scenario loaded; `excluded_core_roles` resolved against `operator_approval` per `service-contract/index.md` §Session Manifest |
| 0 → awaiting-operator | Pre-Phase 0 step 4 approved and the bound scenario sets `enable_clarification_pass: true` (and the session is not Simple/meta — session economy skips the pass) | The CA-3 clarification gate opens: role signals collected, `ca3-clarify.jsonl` persisted, ≤5 questions presented; `pending_operator_action = "CA-3 clarification questions"` disambiguates this context from escalation. On synthesis failure the same state carries `pending_operator_action = "CA-3 unavailable — ACCEPT raw signals / ABORT pass"` |
| awaiting-operator | 1 | Clarification gate: operator answers received → answers merged into the brief (`brief_version++`, brief archive write, one-line merge confirmation) → `resume_phase: 1`; or `ACCEPT`/`ABORT` decision on a failed pass recorded (`clari_pass_skipped`). Shares the `awaiting-operator` value with escalation; no new state |
| 2 | 3 | Every active role has `RoleStatus` with `extraction = parsed` |
| 2 | awaiting-operator | Any `invalid-format` status or missing Core role |
| 3 | 4 | Round limit reached, or no new `blocked-in-scope` |
| 3 | 3 | At least one `blocked-in-scope` and targeted-round budget remains |
| 4 | 5 | Per protocol-core §Outcome-to-Transition table: `consensus` or `conditional` → Phase 5 |
| 4 | 3 | Per protocol-core §Outcome-to-Transition table: `no-consensus` with remaining budget → re-enter Phase 3; decrements `no_consensus_budget`. |
| 4 | awaiting-operator | Per protocol-core §Outcome-to-Transition table: `blocked-escalation`; OR `no-consensus` with exhausted budget (`no_consensus_budget` reaches zero → `blocked-escalation` with `escalation_reason = information-gap`) → `awaiting-operator` |
| 5 | resolved | Final artifact persisted; manifest updated last |
| awaiting-operator | `resume_phase` | Operator resolution bound to `escalation_id` |
| N → N+1 | Mandatory at phase boundaries per layer definition. Fails fast when the CA-2 locked-core invariant pre-check fails (`precheck.failed`). Predicate unable to execute → override permitted via council.override_precheck (`precheck.overridden` event). Override recorded in manifest as pre_check_override; permits exactly one transition after which another pass or new override required. |
| any | failed | Unrecoverable IO or protocol violation |

Only `orchestrator/` advances a phase. The operator never edits phase state directly; resolution arrives through the Operator Ingress (formerly Operator Surface). The `SUBJ-007` quick-review upgrade hook is reserved but not implemented at MVP.

## Role Status Handling
<!-- @id: E-QZWNPERSFN | @annotation: Mapping from role status values to state transitions and escalation triggers -->

`extract_role_status()` is the only source of truth for consensus. An `invalid-format` extraction is a blocking protocol error: the session enters `blocked-escalation` with `escalation_reason = information-gap` produced structurally by the extraction pipeline, the raw review is preserved, and the role is never counted as `agree`. A critical finding with invalid justification follows the same non-rejection principle (per `archive/service-contract/error-management.md` §Critical Finding Validation Process; SUPERSEDED, archived): it is downgraded to `high` with the original text preserved, rather than causing an outright review rejection. A missing Core role is `blocked-escalation` with `escalation_reason = risk-threshold-breach`. Core-role presence is checked on every path, not only before simplification. The pre_check gate operates independently of role status extraction but must succeed before any protocol advancement.

## Artifact Assembly Order
<!-- @id: E-0WWC8Z2F95 | @annotation: Fixed order in which session artifacts are assembled at resolution -->

1. Pre-Phase 0 (clarification pass only, when active): persist `ca3-clarify.jsonl` role signals (`signal_input` records) before invoking CA-3 synthesis; persist synthesized questions (`synthesized_question` records) before operator presentation; on answer merge write the brief archive copy first (fsync), then atomically overwrite `task-brief.md`, then update the manifest (`brief_version++`, `pre_phase_0.state = complete`).
2. Phase 2: persist one `RoleReview` per active role.
3. Phase 3: persist one `RoleReview` per active role per round.
4. Phase 4: persist `ConsensusVerdict`.
5. Phase 5: persist the consensus document or `EscalationRecord`.
6. Update `manifest.json` last.
7. Emit events only after the durable write succeeds.

A failed step aborts the remaining steps. The session remains at the last complete phase boundary.

## Escalation Routing
<!-- @id: E-TFPSM5MX97 | @annotation: Routing of escalations to the operator per escalation reason -->

Escalation is stop-and-resume. The runtime writes an `EscalationRecord`, sets `phase_state = awaiting-operator`, emits `escalation.opened`, and returns control to the operator. No blocking stdin or background waiter at MVP: the runtime checks `timeout_at` on each subsequent session invocation. When the current time exceeds `timeout_at`, the runtime automatically applies the `fallback_strategy` defined in the `EscalationRecord` and transitions the phase forward. On manual invocation before timeout, the Operator Ingress owns the clock; the operator can also override via explicit approval.

Resume requires an authenticated resolution bound to `escalation_id` and `operator_id`. On resume, the runtime applies the decision, sets `current_phase = resume_phase`, records the resolution in the escalation record and event log, and continues. A rejected or superseded escalation follows its `fallback_strategy`.

## Session Directory Contract
<!-- @id: E-QFGJZZWVPN | @annotation: File layout contract of a session directory: which files exist when -->

```
sessions/<session_id>/
  manifest.json      # SessionManifest (service-contract)
  task.md            # operator-authored task brief
  phase-1.json       # one file per phase, overwritten atomically
  phase-2.json
  phase-3.json
  phase-4.json
  phase-5.json
  events.jsonl       # append-only event log
  .lock              # single-writer flock marker, always empty (see §Persistence Mechanics)
```

Each phase file is `{schema_version, phase_id, status: complete|partial, artifacts: string[], updated_at}`. Phase files hold session-local review text; `manifest.json` and `events.jsonl` hold only redacted summaries, hashes, and identifiers. Runtime state is local-only and MUST NOT be committed to git; only configuration and schemas are versioned.

## Session Manifest
<!-- @id: E-Q92SCEHWHF | @annotation: Session manifest fields and the lifecycle counters it carries -->

`manifest.json` follows `SessionManifest` in `service-contract/index.md`. Additional lifecycle rules:

- `manifest_hash` is `sha256` of canonical JSON (sorted keys, no whitespace) with `manifest_hash` omitted.
- `previous_manifest_hash` links each write to the prior manifest; the first write uses `null`.
- `role_agent_config` records the exact parameters used per role, satisfying ADR-002 provenance.
- `pending_operator_action` is the operator-facing projection of an open escalation.

## Persistence Mechanics
<!-- @id: E-5C4GS3CPT2 | @annotation: How phase state is persisted: separate files, fsync discipline -->

- Writes use temp file → `fsync` → atomic `rename`.
- Single-writer lock (stale-lock contract, consensus `sess-v3-d4-lock-contract`): the only locking mechanism is an exclusive advisory `flock(2)` on `.lock`; acquire and release are encapsulated in `persistence/` and invoked by `orchestrator/` at session start. `.lock` is an empty marker file: its content is intentionally ignored and writing to it is forbidden (locking operates via file descriptor, not content). A PID owner-marker is a rejected model (it reintroduces false staleness and PID-reuse races) and MUST NOT be used. No post-crash lock cleanup is defined: the kernel releases the flock when the owning process dies, by any cause. Lock acquisition blocks up to 30 seconds; on timeout the runtime stops and escalates through the standard escalation path — `EscalationRecord` with `raised_by_system`, `reason = infrastructure-error` (`service-contract` §Frozen Enumerations), `fallback_strategy = none`, `timeout_at = null` — plus an `escalation.opened` event; no dedicated lock-timeout event is introduced. The runtime MUST NOT wait longer, kill any process, release a foreign lock, or retry acquisition. The operator-facing message is self-contained and two-case: (a) held by another process — PID from `fuser sessions/<id>/.lock`, an instruction to verify the PID belongs to the code-moderator, and exit steps (no such process → restart; live second copy → stop it); (b) the lock cannot be created (permissions/filesystem) — an explicit notification, never silent degradation.
- Filesystem pre-flight: the Moderator refuses to start on a non-local filesystem (flock exclusivity is not guaranteed there). Permitted filesystems whitelist: ext4, xfs, btrfs, zfs; `EREMOTE`/`EXDEV` error codes surface as a diagnostic flag for remote-backed mounts (bind-mount/overlayfs), not as a separate blocker. **Conditional admission** (operator decision 2026-12-05, moderator-CLI cycle): filesystem types `v9fs`/`9p`/`virtiofs` are admitted only on a passing runtime durability probe executed at session start on the actual session root — the Persistence layer verifies that the primitives this contract depends on (fsync + `os.replace` round-trip, directory `fsync`, `flock` exclusivity) behave correctly there; any failed check, a probe error, or an absent probe yields refusal with the failing check named in the diagnostic. The WSL2/drvfs configuration the development workspace runs on (v9fs, `metadata`) passes the probe; other 9p/virtiofs deployments are not presumed safe and must pass the same probe to run. Fallback mode does not create `.lock` at all (orchestrator discipline; frozen ritual).
- Manifest writes are serialized and hash-chained. A broken chain is `IO.002`.
- Readers may inspect a session without the lock; they MUST tolerate a missing last phase file and fall back to the previous complete boundary.

## Crash Semantics
<!-- @id: E-4TQ2C5BDT5 | @annotation: Behavior on crash mid-phase: recovery rules and WAL semantics -->

MVP provides resume at phase boundaries, not mid-phase checkpoint (ADR-004 deferred).

1. On startup, validate the manifest hash chain.
2. Find the highest contiguous phase file with `status: complete`.
3. Discard leftover `.tmp` files.
4. Resume at that phase boundary; re-run the incomplete phase.
5. If the manifest is invalid, mark the session `failed`; the operator must start a new session.

Re-running a phase invokes the LLM again and may produce different findings. The event log records the new attempt; the prior complete artifacts remain the evidence of record until the re-run commits.

Pre-Phase 0 clarification gate adds three resume rules, driven by `SessionManifest.pre_phase_0` (`service-contract` §SessionManifest) and the durable write order (§Artifact Assembly Order):

1. `pre_phase_0.state == complete` → skip the whole pre-phase block (no CA-2/CA-3 replay).
2. Role signals present but `ca3-clarify.jsonl` synthesized records missing or corrupt → re-collect nothing; re-run synthesis only.
3. Synthesized records present (already presented) → re-present the persisted questions verbatim; never regenerate (LLM non-determinism must not change a question set already shown to the operator). If the brief archive copy `brief-archive/v<N>.md` exists while `task-brief.md` still hashes to the pre-amend `brief_snapshot_hash`, the overwrite was interrupted — re-apply it deterministically.
4. **Corrupt-artifact guardrail (BLG-sess-fix-2, consensus `sess-v3-win1-backlog`; fixed in prose before the code read-path is activated):** every `ca3-clarify.jsonl` read at resume MUST validate each line as parseable JSON with a recognized `type` before use; a failing line is treated as corruption under rule 2 (re-run synthesis), NEVER skipped silently — the runtime MUST NOT proceed on partially-parsed clarify state. Fallback-mode sessions apply the equivalent human check (validate JSON before using the artifact).



## Namespace Rule
<!-- @id: E-F5TJG22ES8 | @annotation: Namespace separation between fallback mode and the code Moderator -->

Both modes share the session directory structure (`sessions/<session_id>/`) but differ in their internal artifacts:

- **Moderator mode:** Uses the canonical schema — `manifest.json` (SessionManifest), `phase-*.json` files, `events.jsonl`, and `.lock` (see §Session Directory Contract). All phases produce structured JSON artifacts.
- **Fallback mode (exempt):** Uses plain-text Markdown files (`task-brief.md`, `review-*.md`, `consensus-doc.md`). Fallback sessions do NOT require `SessionManifest` or structured phase files; they follow the layout defined in `fallback/index.md`, §Session workspace convention. This exemption exists because the code-based Moderator is not yet implemented (§1.5 Project Stage in AGENTS.md). When the Moderator is available, an adapter MAY translate fallback outputs into the canonical schema.

## Supporting Service Rule (D3)
<!-- @id: E-7RECE4RMM1 | @annotation: D3 ruling: Documenter is a Supporting Service, never a layer of the chain -->

Documenter, fallback mode, and JSON persistence are Supporting services outside the layer chain. Documenter is invoked by the Layer 2 Operator Ingress and uses a Layer 1 execution port for LLM-backed writes (Documentation Worker). Supporting services never call Layer 2 or Layer 0 directly. Layer 2 contains no direct LLM invocation.

## Operator Status Projection
<!-- @id: E-JV6C73VET6 | @annotation: Projection of operator-facing session status and where it renders -->

The runtime exposes a read-only projection answering three questions:

| Question | Fields |
|----------|--------|
| Where am I? | `session_id`, `mode`, `current_phase`, `phase_state` |
| What needs me? | `pending_operator_action`, open `escalation_id`, `resume_phase` |
| What changed since last look? | `last_event_id`, `changed_since_last_view`, `artifacts` |

A hash chain proves integrity, not comprehensibility. This projection is mandatory and is rendered by the Operator Ingress.

## Migration Path
<!-- @id: E-MT0GT42W8R | @annotation: Migration path from fallback mode to the code Moderator (deferred; D4 closed) -->

If orchestration outgrows Layer 1, extract an Orchestration Core behind Layer 1's public interface (variant B). The layer boundaries, the Layer 0 rule, and the session contract remain unchanged.

## Cross-References
<!-- @id: E-AN0SW2QZ65 | @annotation: Pointers to service-contract, operator-ingress, protocol-core for field-level detail -->

- `service-contract/index.md` — artifact and event schemas
- `archive/operator-ingress/index.md` — transport, identity, escalation delivery (SUPERSEDED, archived)
- `planned-architecture/layer-1.md` — architecture summary
- `planned-architecture/layer-0.md` — deterministic protocol functions
- `fallback/index.md` — manual fallback procedure
