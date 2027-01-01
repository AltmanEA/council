# Operator Ingress & Escalation
<!-- @id: D-TKM576ZS5Z | @annotation: Operator ingress surface: MCP transport entry, pre-check gate, escalation model, presentation and resume binding | @version: 1 | @status: archive | @changelog: archived v0.x remnant (Tier-A H4 disposition) -->

id: operator-ingress
Version: 1.5.0
Status: archive
Abstraction: protocol
references: [service-contract, execution-runtime]
changelog-path: CHANGELOGS/operator-ingress.changes.md

---

> Formerly "Operator Surface" — renamed per ADR-018 (Council session sess-term-operator-surface, 2026-11-18). Tool verbs (council.*, documenter.*), event names, wire strings and environment variables are unchanged code-level identifiers; the sentinel path was later renamed documenter/.operator_ingress_ready per ADR-019; "Operator Surface" in earlier ADR text (ADR-013/015/016) denotes this same component.

## Scope
<!-- @id: E-9KC8CGKC9X | @annotation: Boundary of the operator-facing surface: what it owns and what Layers 0 and 1 keep -->

Defines the single MVP transport, caller identity, operator verbs, the `pre_check` gate, escalation delivery and resume, Documenter invocation, and event delivery. Artifact fields are in `service-contract/index.md`; runtime semantics are in `execution-runtime/index.md`.

## Transport and Entry Point
<!-- @id: E-XXTX0ENMMF | @annotation: Local stdio transport assumptions and the process entry point -->

<!-- STATUS: stdio transport implemented (p3 MVP); MCP registration is an operator act (AGENTS.md §1.7). -->

<span style="color:red;font-weight:bold">⚠ MCP UNREGISTERED — stdio ONLY</span> This section describes the transport contract; the MCP server is not registered in the workspace configuration (operator decision). Sessions run in fallback mode per `AGENTS.md` §1.7 until a Moderator adapter is available.

MVP ships one transport: MCP over stdio. Operator Ingress (formerly Operator Surface) is an adapter in Layer 2: it authenticates the caller, validates input, and calls Layer 1. It contains no protocol logic and no LLM invocation. CLI and REST remain deferred adapters over the same library functions.

## Caller Identity and Authorization
<!-- @id: E-BRCXMMGBS3 | @annotation: Caller classes, deny-by-default authorization, and the exclusive operator-identity rule -->

Three caller classes: `operator`, `agent`, `service`.

- AuthN: local stdio process plus `COUNCIL_OPERATOR_ID` and `COUNCIL_OPERATOR_TOKEN` from the environment. The surface verifies the token and never forwards it to Layer 1.
- AuthZ is deny-by-default. Auth failures (unknown caller, missing/invalid/revoked credential, expired token) are rejected per the AUTH.* error codes in `operator-ingress/index.md` §Caller Identity and Authorization; structural schema violations remain `VAL.001`.
- `operator_id` is a human principal. Agent principals MUST NOT approve Documenter writes or resolve escalations at MVP.
- Operator identity is defined **exclusively** in this section. The `operator_id` that resolves escalations (§Resolution Binding and Resume) and approved Documenter writes (the `documenter.approve` verb of the service deleted on 2026-11-19) is the same human principal, valid cross-document. No other document may define or extend who counts as an operator.

#### Authentication (MVP)

Three caller classes are recognized:

| Class | Credential type | Scope | Verification |
|-------|----------------|-------|--------------|
| `Operator` | Session-bound signed token | Per-session, operator-identified by `op-...` prefix (format `^op-[a-z0-9][a-z0-9-]{2,63}$`) | Signature verified by shared auth module within Layer 2 |
| `Agent` | Session-scoped signed token with role claim | Bound to session_id and role_id | Signature + role membership checked on ingress |
| `Service` | HMAC-signed service account credential | Bound to service name and permitted operations | Pre-registered in policy config; HMAC verified on ingress |

Token structure: minimal JWT-like format `{alg, iss, sub, exp}`. Agent tokens include an additional `role` claim binding the principal to a specific role_id. Shared HMAC secret stored in `archive/documenter-service/policy-reference.md` §Field Reference (SUPERSEDED, archived) under `hmac_secret`, defaulting to operator-provided value at startup. Expired tokens produce `AUTH.001`. Malformed signatures produce `AUTH.002`. Unknown caller classes produce `AUTH.003`.

Error codes for auth failures:
- `AUTH.001` — Expired credential. Request the caller to obtain a fresh token.
- `AUTH.002` — Invalid signature or tampered token. Log and reject.
- `AUTH.003` — Unrecognized caller class. Verify MCP tool permissions or integration config.
- `AUTH.004` — Revoked credential (e.g., operator logout revokes all agent tokens from the session).

<!-- STATUS: stdio Tier 0-1 MVP implemented (p3 Steps 0-9); MCP unregistered — see §Transport; get_artifacts deferred (KD-1). See AGENTS.md §1.7 -->

| Verb | Caller Scope | Owner | Status |
|------|--------------|-------|--------|
| `council.submit_task` | operator only | `operator-surface` | active — creates a session from a task brief and scenario; returns `session_id` and initial status |
| `council.status` | operator; agent and service read-only | `operator-surface` | active — returns the operator status projection: where am I, what needs me, what changed |
| `council.list_sessions` | operator; agent and service read-only | `operator-surface` | active — lists sessions filtered by `phase_state` or `mode` |
| `council.get_artifacts` | deferred (CONFIG.001 envelope to every caller class) | `operator-surface` | deferred (roadmap KD-1) — retrieves phase files, consensus document, or escalation record |
| `council.resolve_escalation` | operator only | `operator-surface` | active — binds an authenticated decision to an `escalation_id` |
| `council.resolve_clarifications` | operator only | `operator-surface` | `[draft]` — records an authenticated batch of Clarification Round answers or dismissals for a session's `post_consensus_questions` (non-blocking; see §Clarification Presentation). Contract status per `protocol-core` §Capability Lifecycle |
| `council.override_precheck` | operator only, reason required | `operator-surface` | active — records an authenticated `pre_check` override with a reason |

This table is the single transport-level permission and verb registry owned by this document. Legacy `documenter.*` verbs (`audit`, `delegate`, `approve`, `override_gate`) were served by the Documenter service deleted on 2026-11-19; they are archived in `archive/documenter-service/tier2-workflow.md` (SUPERSEDED) and carry no live transport behavior.

**Stub-swap record (historical).** Of the six deferred-tool envelopes drafted at implementation Step 2, five were superseded by real authenticated handlers in the MVP transport: `council.resolve_escalation` and `council.override_precheck` among them, together with the then-live `documenter.*` handlers. Their drafted CONFIG.001 texts remain the localization source for the withdrawn drafts. `council.get_artifacts` continues to serve its drafted deferred envelope.

## Security and Threat Model (MVP)
<!-- @id: E-X0KNJSYKR6 | @annotation: MVP threat model with mitigations for the surface attack surface -->

<!-- STATUS: Describes the implemented MVP (p3 Steps 0-9, sess-operator-surface-split). -->

- **Ingress.** The only entry point is the local stdio JSON-RPC server. Authentication is enforced before any verb route; unauthenticated requests receive AUTH.* envelopes and no verb executes. Only the `operator` caller class may exercise governance verbs; `agent` and `service` are denied by default per the permission table above. The HMAC secret comes from `COUNCIL_OPERATOR_SECRET` (fail-closed: missing or empty aborts startup).
- **No write path.** At MVP, the Tier 2+ write branch is unreachable from the surface. The policy overlay and sentinel mechanics that once gated it were deleted on 2026-11-19 and are documented in `archive/documenter-service/tier2-workflow.md` (SUPERSEDED).
- **Volatile state.** Escalation and approval registries are in-memory; they are lost on restart. The surface reports this through the advisory `notice.fallback-deferred` notice.
- **Degradation.** The pre_check gate evaluates the CA-2 locked-core invariant (gating) and surfaces audit observability; the removed Documenter service is not invoked. If the gating predicate cannot execute, the `unavailable` verdict is reserved-stub behavior (see §Verdict Logic and `error-management.md` `PROT.008`); `documenter.*` verbs return an honest IO.004 envelope naming `council.status` as the fallback action.
- **Crash integrity.** The session store silently skips malformed trailing lines on cold start and ignores stale intent records; roll-forward recovery is deferred (OD-3).
- **Out of MVP scope (threats accepted):** shared-secret rotation/revocation, replay protection, and state-root tamper resistance are deferred (see §Deferred).

## `pre_check` Gate
<!-- @id: E-5XSBMKD0HN | @annotation: Purpose and verdict contract of the pre_check gate -->

### Scope and Enforcement Point
<!-- @id: E-RCRZNGJEPW | @annotation: Where pre_check sits in the call path and what it enforces -->

The `pre_check` gate is a protocol-integrity control at phase boundaries. It runs the CA-2 locked-core invariant predicate (deterministic, gating) and surfaces documentation-audit results (advisory, observability-only) — see `service-contract/error-management.md` §Pre-Check Gate Specification for the canonical two-check model. The gate returns a verdict to the caller within the same invocation; no "Documenter" service entity is involved.

- **Target scope:** the CA-2 locked-role set for the current session (`target_id` from the active scenario); audit observability covers all manifest documents relevant to the session.
- **Enforcement point:** invoked at every phase boundary transition (`2 → 3`, `3 → 4`, `4 → 5`) before committing the new phase state in Layer 1.
- **Gated transitions:** `2 → 3` (discussion start), `3 → 4` (consensus check), `4 → 5` (resolution). Transition is permitted only when the verdict is `pass`.
- **Verdict handoff to Layer 1:** the surface writes the verdict result (pass/fail/reason) into the manifest field `pre_check_override` on override or emits a `precheck.failed` event; the runtime reads this field/event at the next boundary evaluation and either proceeds or blocks accordingly.

### Verdict Logic
<!-- @id: E-HPETF5ASM4 | @annotation: How pass, fail, and override verdicts are computed for pre_check -->

| Condition | Verdict | Action |
|-----------|---------|--------|
| CA-2 locked-core invariant passes (all `core_locked` roles present, no unauthorized roles) | `pass` | Proceed with transition |
| CA-2 locked-core invariant fails | `fail` | Block transition; fall back to full Core; emit `precheck.failed` event (escalation reason `invalid-scenario-preview`) |
| Gating predicate cannot execute (implementation fault) | `unavailable` | Reserved stub verdict — no live producer under the two-check model; see `error-management.md` `PROT.008` |

Documentation-audit (`check_all.py`) findings are advisory and never set this verdict; they are surfaced separately via `audit.*` observability events (**Maximum simplicity**, **Commit audit as primary error control**).

The gate timeout is a boot-time constant: default 5 seconds, overridable once at startup via the `PRE_CHECK_TIMEOUT` environment variable; it is immutable for the process lifetime. Exceeding the timeout produces the `unavailable` verdict. A `precheck.running` event is emitted when the gate starts, so observers can distinguish an in-progress check from a stalled surface. (Operator Ingress MVP plan p3, ADR-015.)

### Pre-Check Failure — Override Mode
<!-- @id: E-N4E21VPA83 | @annotation: Conditions and consequences of operator override after a failed pre-check -->

When the pre-check fails (`fail` verdict) or cannot complete (`unavailable` timeout verdict), the moderator MVP MUST NOT block indefinitely. An authenticated `council.override_precheck(reason, operator_id)` may proceed despite the failure:

- The override records `reason` (free text explaining why the gate was bypassed).
- The override is written to the manifest via the `pre_check_override` field.
- A `precheck.overridden` event is emitted synchronously during the override invocation.
- The override permits exactly one subsequent phase transition without a fresh pre-check. After that transition, the next boundary requires another pass or a new override.
- An override never bypasses Core-role presence, consensus rules, or escalation integrity gates.

## Escalation Model
<!-- @id: E-KGD00Q19S7 | @annotation: Escalation lifecycle states and transitions originating in Layer 1 -->

Escalation is stop-and-resume. The runtime writes an `EscalationRecord`, sets `phase_state = awaiting-operator`, emits `escalation.opened`, and returns. The session is durable; the operator resolves it in a later invocation or lets `timeout_at` trigger automatic application of `fallback_strategy`.

- No blocking stdin and no background waiter.
- `timeout_at` is enforced by the runtime: when current time exceeds `timeout_at`, the `fallback_strategy` from the `EscalationRecord` is applied automatically without further operator input (see `execution-runtime/index.md` §Escalation Routing).
- The surface renders `timeout_at` as a visible deadline so the operator can make an informed decision before automatic resolution.
- The fallback strategy is applied automatically at timeout; prior to that, the operator may accept or reject the request at any time.

## Escalation Presentation
<!-- @id: E-7CZZW8WTCW | @annotation: How escalations render to the operator (Russian projection rules) -->

The operator must see, in one view:

1. Conflicting positions side by side: role, stance, and summary per subject.
2. The concrete request: one decision or one missing input.
3. Fallback consequences: what happens if no answer is given.
4. Deadline: `timeout_at` or an explicit "no deadline".
5. Resume point: the exact `resume_phase`.
6. Evidence links: artifacts and event IDs supporting the request.

The view is a projection of `EscalationRecord`; it never paraphrases the request through an LLM.

## Escalation State Machine
<!-- @id: E-WQ3Q98XR0C | @annotation: State machine of an escalation including resume bindings -->

| From | To | Condition |
|------|----|-----------|
| `pending` | `accepted` | Authenticated operator accepts the request or supplies the missing input |
| `pending` | `rejected` | Authenticated operator rejects the request; fallback applies |
| `pending` | `superseded` | A newer escalation replaces this one before resolution |
| `pending` | `expired` | Operator explicitly marks it expired; never automatic |
| `accepted` / `rejected` | — | Terminal; resolution is immutable once written |

Every transition records `operator_id`, `resolved_at`, and an optional note. A resolution without a matching `escalation_id` is `VAL.003`.

## Resolution Binding and Resume
<!-- @id: E-1DX75FRS0H | @annotation: Binding an operator resolution to an escalation and the resume path -->

`council.resolve_escalation` requires `{session_id, escalation_id, decision, note, operator_id}`. The surface verifies that the caller is an operator and that the escalation is `pending`.

- The decision is bound to `escalation_id`; it cannot be applied to another escalation or session.
- `resume_phase` defaults to the record's value. An explicit override requires a reason and is recorded.
- `resume_context` carries `{phase_id, subject_ids, artifacts, operator_note}` for partial continuation; absent fields mean "resume with existing artifacts".
- On success, the runtime applies the decision, updates the record, emits `escalation.resolved`, and continues from `resume_phase`.

## Clarification Presentation
<!-- @id: E-HC3XT1X7KM | @annotation: Rendering of clarification questions and answers to the operator -->

The Clarification Round (`protocol-core` §Phase 5 Extension) is **not an escalation**: it does not park the session (`phase_state` stays `resolved`), does not carry `timeout_at` or `fallback_strategy`, and is NOT rendered through the §Escalation Presentation view. `council.resolve_clarifications` requires `{session_id, answers: [{question_id, answer | DISMISS}], operator_id}`; the surface verifies the caller is an operator and that each `question_id` belongs to the session's `post_consensus_questions`. The view renders the checklist (question text, one-line `why`, origin role, options) with the status label `Resolved (clarifications pending)`; answers are written to the hash-chained supplement and the brief is amended (`brief_version++`). Learning-phase output is rendered as the one-page delta view only. `questionnaire.*` events and the footer log are the audit trail.

## Notices
<!-- @id: E-JYAG81C9FP | @annotation: Informational notices requiring no operator response and their presentation -->

The surface MUST show operator-visible notices when any of the following occurs:

- A simplification was applied to the protocol parameters.
- A fallback was deferred or is advisory only.
- A `pre_check` override was recorded.

Notices map to the following event types in the canonical envelope: `notice.simplification-applied`, `notice.fallback-deferred`. Pre-check events use `precheck.running`, `precheck.passed`, `precheck.failed`, and `precheck.overridden` (`precheck.unavailable` is a reserved stub with no live producer). All appear in `council.status` and are persisted as append-only events. The complete notice-to-event mapping:

| Notice Condition | Event Type |
|------------------|------------|
| Simplification applied to protocol parameters | `notice.simplification-applied` |
| Fallback deferred or advisory only | `notice.fallback-deferred` |
| `pre_check` override recorded | `precheck.overridden` |

## Documenter Integration
<!-- @id: E-ECPEWERF7C | @annotation: Historical documenter-verb exposure at the surface (verbs deleted 2026-11-19) -->

<!-- DORMANT: Tier 2+ approval and gate-override workflow deleted 2026-11-19 (consensus sess-documenter-concept-revision); history archived -->

The Tier 2+ approval and gate-override workflow was deleted on 2026-11-19 together with the Documenter service; its former specification is archived in `archive/documenter-service/tier2-workflow.md` (SUPERSEDED). No activation path exists.

## Event Delivery
<!-- @id: E-Z1RY8270SM | @annotation: Delivery of session events to the operator view -->

Events are appended to `sessions/<session_id>/events.jsonl` in the canonical envelope. This is the **single storage location** for all event data corpus-wide; no other location is valid. Events follow at-least-once delivery semantics; consumers deduplicate by `event_id`.

## Error Handling
<!-- @id: E-RHWB3G6NRM | @annotation: Error codes surfaced to operators and the retry posture -->

Errors use the registry in `service-contract/index.md` and are localized by the Layer 2 lookup table. Responses contain a code, a localized message, and an operator action. Stack traces, raw provider payloads, and secrets are never returned to the operator.

## Deferred
<!-- @id: E-J900M5KDP3 | @annotation: Explicitly deferred capabilities with their reopen triggers -->

Deferred items (A10, p2 roadmap; source: p3 impl-plan out-of-scope list): crash-recovery roll-forward (OD-3); full error taxonomy; Typer CLI and REST transport; parallel mode and distributed locking; automatic escalation expiry; mid-phase checkpoint/resume (ADR-004); shared-secret rotation and revocation (roadmap SUBJ-003); Agent and Service caller classes; real Layer 1 / Moderator adapters; `council.get_artifacts` (the sole remaining deferred surface tool, roadmap KD-1). Tier 2+ writes are neither deferred nor gated: the write branch was **deleted** on 2026-11-19 (consensus `sess-documenter-concept-revision`) — there is no dormant code, no activation path; former mechanics are archived in `archive/documenter-service/tier2-workflow.md` (SUPERSEDED).

## Cross-References
<!-- @id: E-WVZZQFBH1J | @annotation: Pointers to service-contract and protocol-core for wire-level definitions -->

- `service-contract/index.md` — artifact, event, and error schemas
- `execution-runtime/index.md` — phase machine, persistence, escalation routing
- `documenter-service/index.md` — Documenter operating model (post-2026-11-19 thin approval loop)
- `archive/documenter-service/tier2-workflow.md` — archived Tier 2+ approval and override workflow, verb registry, sentinel/overlay mechanics (SUPERSEDED, archived)
- `planned-architecture/layer-2.md` — adapter responsibilities
- `fallback/index.md` — manual fallback workflow
