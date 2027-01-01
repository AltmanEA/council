# Cross-Service Artifact & Event Contract
<!-- @id: D-NE7MC66854 | @annotation: Cross-service artifact and event contract: field-level schemas, canonical envelope, frozen enums, error-code registry pointers | @version: 1 | @status: draft | @changelog: applied d-d-1-d-ne7mc66854 -->

id: service-contract
Version: 0.12.1
Status: draft
Abstraction: format
references: [service-contract-error-management]
allow_non_index_paths: true
changelog-path: CHANGELOGS/service-contract.changes.md

---

## Scope
<!-- @id: E-H4AQQX95T0 | @annotation: Field-level schemas for boundary-crossing artifacts only; full JSON Schema, migration chains and provider payloads excluded -->

Field-level schemas for artifacts that cross a service boundary, the canonical event envelope, frozen enumerations, and the error-code registry. Only fields that a protocol rule reads or the Operator Ingress renders are specified; prose remains authoritative for everything else.

Non-goals: full JSON Schema for every artifact, a schema migration chain, and provider-specific payloads (`SUBJ-006`, deferred).

## Common Conventions
<!-- @id: E-C5NJXM73JD | @annotation: JSON/encoding, schema_version, timestamp and hash formats, unknown-field rejection, null semantics, identifier patterns -->

- UTF-8 JSON objects, `snake_case` keys, no duplicate keys.
- `schema_version`: integer, currently `1`; required on `SessionManifest` and `EventEnvelope`, inherited by embedded artifacts.
- Timestamps: ISO 8601 UTC with `Z` (`2026-11-08T15:00:00Z`). Hashes: `sha256:<64 lowercase hex>`.
- Unknown fields: producers MUST NOT emit them; consumers MUST reject them (`VAL.001`).
- `null` means "explicitly no value". An absent required field is invalid, not null. Mandatory for `stance`.
- Identifiers: `session_id` `^sess-[a-z0-9][a-z0-9-]{2,63}$`; `subject_id` `^SUBJ-[0-9]{3}$`; `escalation_id` `^esc-[a-z0-9][a-z0-9-]{2,63}$`; `event_id` `^evt-[a-z0-9][a-z0-9-]{2,63}$`; `review_id` `^rev-[a-z0-9][a-z0-9-]{2,63}$`; `audit_id` UUIDv4; `operator_id` `^op-[a-z0-9][a-z0-9-]{2,63}$`.
- Escalation origin: human escalations name a role catalog ID in `raised_by_role`; automated escalations set `raised_by_system` to a `sys-*` identifier (`^sys-[a-z0-9][a-z0-9-]{2,63}$`, e.g. `sys-ca2-invariant-check`). Exactly one of the two is present.

## Frozen Enumerations
<!-- @id: E-7BMRPMT0HH | @annotation: Wire enums (severity, stance, role_status, escalation_reason, phase_id, session_mode) with glossary-label mapping -->

Wire values are lowercase kebab-case; display strings are localized by the Operator Ingress and never stored.

| Enum | Values |
|------|--------|
| `severity` | `low`, `medium`, `high`, `critical` |
| `stance` | `support`, `oppose`, `null` |
| `role_status` | `agree`, `concerns`, `blocked-in-scope`, `blocked-escalation` |
| `escalation_reason` | `information-gap`, `irresolvable-conflict`, `risk-threshold-breach`, `invalid-scenario-preview`, `infrastructure-error` |
| `phase_id` | `0` pre-task-analysis (infrastructure-only), `1` submission, `2` individual review, `3` discussion, `4` consensus check, `5` resolution |
| `session_mode` | `fallback`, `moderator` |

Glossary labels map to wire values: `information gap` → `information-gap`, `irresolvable conflict` → `irresolvable-conflict`, `risk threshold breach` → `risk-threshold-breach`, `invalid scenario preview` → `invalid-scenario-preview`, `infrastructure error` → `infrastructure-error`. The latter is raised only by deterministic system checks (`EscalationRecord.raised_by_system`): lock contention, hang, overload, filesystem fault, external-service loss. It is not structurally extractable from role review text (see §RoleReview, §RoleStatus); model failures as content or semantics remain outside this class.

## Artifact Schemas
<!-- @id: E-JG4MMX1EQC | @annotation: Grouping section for the per-artifact field tables below -->

### Finding
<!-- @id: E-Y1DMF33S9Z | @annotation: Finding fields: subject reference, severity, stance, summary caps, critical justification rule, evidence redaction -->

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `subject_id` | string | yes | Must exist in the session subject list |
| `severity` | enum | yes | |
| `stance` | enum \| null | yes | `null` when not addressing a proposed decision |
| `summary` | string | yes | 1–500 chars; no secrets or full document text |
| `justification` | string \| null | conditional | Required for `critical`; names a failure mode or attack and references `subject_id` |
| `recommendation` | string \| null | no | Operator-facing action |
| `evidence_ref` | string \| null | no | Artifact path or hash; redacted |

### InvalidFormat
<!-- @id: E-WCDV67KJW1 | @annotation: Unparseable-review artifact fields; no default status, session enters blocked-escalation information-gap -->

Produced by Layer 0 `extract_role_status()` when the review text cannot be parsed (status enum unrecognizable, required fields absent). Consumers MUST NOT infer a default status; the session enters `blocked-escalation` with `escalation_reason = information-gap`.

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `error_code` | string | yes | Always `invalid-format` |
| `raw_text_hash` | string | yes | `sha256` of the original review text submitted by the role |
| `parse_attempted` | boolean | yes | `true` — indicates an attempt was made and failed |
| `role_id` | string \| null | no | If known from the envelope context; absent if the review itself is malformed |
| `session_id` | string \| null | no | If known from the envelope context; absent if the review itself is malformed |

### RoleReview
<!-- @id: E-D343Z9WR6V | @annotation: Review fields: identity, phase/round, position summary, findings, status, plus material_questions indices for the Clarification Round -->

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `escalation_reason` | enum \| null | no | Required when status = `blocked-escalation`; one of: information-gap, irresolvable-conflict, risk-threshold-breach, invalid-scenario-preview. Otherwise null. Extracted structurally from the review text via Layer 0 `extract_role_status()`. |
| `review_id` | string | yes | Identifier format |
| `session_id` | string | yes | |
| `role_id` | string | yes | Must exist in the role catalog |
| `phase_id` | integer | yes | `2` or `3` |
| `round` | integer | yes | `0` for individual review |
| `summary_position` | string | yes | 1–2000 chars |
| `findings` | Finding[] | yes | May be empty |
| `status` | enum | yes | `role_status` |

The review also carries `recommended_actions` and `open_questions` (string arrays, possibly empty), and `material_questions` (integer array, possibly empty): 0-based indices into `open_questions` whose answer could change the role's position. Materiality is promoted by the role, never assumed (default empty). Consumed by the Clarification Round (`protocol-core` §Phase 5 Extension).

### RoleStatus
<!-- @id: E-YJ5CPJ6KGG | @annotation: Layer-0 extracted status record; declared status untrusted until present; extraction enum parsed or invalid-format -->

Produced by Layer 0 `extract_role_status()`; the review's declared status is not trusted until it appears here.

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `role_id` | string | yes | Must exist in the role catalog |
| `status` | enum | yes | `role_status` (`agree`, `concerns`, `blocked-in-scope`, `blocked-escalation`) |
| `phase_id` | integer | yes | Phase producing this status |
| `source_review_id` | string | yes | Identifier of the review this status derives from |
| `escalation_reason` | enum \| null | conditional | Required when status = `blocked-escalation`; one of `information-gap`, `irresolvable-conflict`, `risk-threshold-breach`, `invalid-scenario-preview`. Null otherwise. Extracted structurally from the review, never inferred from free text. |
| `extraction` | enum | yes | `parsed` or `invalid-format` |

### ConsensusVerdict
<!-- @id: E-SEB6QPW0S1 | @annotation: Phase-4 verdict fields: outcome, per-role statuses, blocking/disagreement subjects, post-consensus questions, consensus_hash -->

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `session_id` | string | yes | |
| `phase_id` | integer | yes | `4` |
| `outcome` | enum | yes | `consensus`, `conditional`, `no-consensus`, `blocked-escalation` |
| `role_statuses` | RoleStatus[] | yes | One per active role; no omissions |
| `blocking_subjects` | string[] | yes | Subjects with a blocking status |
| `disagreement_subjects` | string[] | yes | Subjects with both `support` and `oppose` in the final round |
| `escalation_reason` | enum \| null | conditional | Required when `outcome = blocked-escalation` |
| `computed_at` | timestamp | yes | |
| `post_consensus_questions` | QuestionItem[] | yes | Empty array when none. Populated at resolution formation for `consensus`/`conditional` outcomes: deduplicated union of the roles' `material_questions`, `maxItems: 5`, operational cap 3. Rendered as the `## Post-Council Clarifications` checklist (`protocol-core` §Phase 5 Extension). |
| `consensus_hash` | string | yes | `sha256` of the canonical Consensus Document body; a consumer cross-checks the document's embedded `brief_version` against the manifest's current value — a mismatch marks the document superseded. |

### Consensus Document Structure
<!-- @id: E-7T79JZZEMZ | @annotation: Two-zone findings layout, BLG line format, footer backlog mention rule -->

Two-zone findings layout: `## Task Findings` (primary zone) and `## Project-Wide
Findings` (secondary zone; line format `BLG-… · [severity] · <summary ≤80> · why: <≤60>`);
hash/provenance fields never appear in the operator-facing block. Every Consensus
Document footer carries the one-line backlog mention (active `BLG-…` IDs +
resolved-since-last, or `— No cross-session findings.`).

### QuestionItem
<!-- @id: E-9PP0Y91F98 | @annotation: Post-consensus question fields with caps, one-line why requirement, state enum; hash-chained answer supplement -->

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `question_id` | string | yes | Unique within the verdict |
| `text` | string | yes | ≤200 chars; one concrete question |
| `origin_role` | string \| null | yes | Role catalog ID of the raising role; null when raised by system |
| `why` | string | yes | Non-empty one-line decision driver, ≤100 chars; bans pros/cons prose. Mandatory at schema level so an answer is always answerable-in-context |
| `options` | string[] \| null | no | Suggested answer alternatives, when enumerable |
| `state` | enum | yes | `pending` \| `answered` \| `dismissed` |

Answers are recorded in a hash-chained supplement artifact (`answers.md` in fallback mode) with `operator_id` per answer batch and a per-round `questionnaire_version` (monotonic per session), linked from `SessionManifest.artifacts`.

### Ca3ClarifyRecord
<!-- @id: E-NF9KDMPG4A | @annotation: Typed records of the single CA-3 jsonl artifact: sequence_id monotonicity, per-type required fields, brief_snapshot_hash chain -->

Typed records appended to the single CA-3 artifact `sessions/<session-id>/service-agents/ca3-clarify.jsonl` (`protocol-core` §Service Agents). Write-once append semantics; `sequence_id` is a monotonically increasing per-session integer starting at `1`; monotonicity is manually auditable in fallback mode, gap-validation deferred to the code-Moderator (advisory — `check_protocol.py` performs no `sequence_id` checks). One artifact per CA-3 run; role signals and synthesized questions share it.

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `type` | enum | yes | `signal_input` \| `synthesized_question` \| `answer_merge` |
| `sequence_id` | integer | yes | Monotonic per session, starts at `1`; no gaps or reversals |
| `timestamp` | timestamp | yes | ISO 8601 UTC |
| `origin_role` | string \| string[] | conditional | Role catalog ID(s). Single ID on `signal_input`; all contributing role IDs (array) on `synthesized_question`; absent on `answer_merge` |
| `text` | string | conditional | Required on `signal_input` (≤500 chars) and `synthesized_question` (≤200 chars, same cap as §QuestionItem) |
| `question_id` | string | conditional | Required on `synthesized_question`; format `Q<n>` |
| `priority` | enum | conditional | `high` \| `medium` \| `low`; required on `synthesized_question` |
| `brief_snapshot_hash` | string | conditional | Required on `answer_merge`: `sha256` of the task brief body at merge time; re-validated at each Phase 1 role invocation, mismatch is a `PROT.003` brief-chain failure |

### Action Item
<!-- @id: E-DBQK5WA7R6 | @annotation: Consensus Document action rows; scope project/task, origin traceability fields, Phase 5 promotion to backlog -->

Rows of the Consensus Document `## Action Items` section — the sole cross-session
carrier of project-wide concerns (consensus `sess-out-of-scope-findings-channel`):
`scope: project` items pass the Phase 5 promotion gate (`protocol-core` §Phase 5
Extension), appending to `backlog/project-backlog.md` via `tools/extract_project_findings.py`.
The Finding schema carries no project-wide field; roles mark concerns by prose only.

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `text` | string | yes | The action; one item per line |
| `scope` | enum | no | `task` \| `project`; default `task` |
| `origin_session` | string \| null | conditional | Required when `scope = project`; session whose review produced the finding |
| `origin_role` | string \| null | conditional | Required when `scope = project`; originating role catalog ID |
| `origin_review_id` | string \| null | conditional | Required when `scope = project`; closes the traceability chain |
| `justification_hash` | string \| null | conditional | Required when `scope = project`; `sha256` over the originating summary+justification at capture time (no backdating); audit-only, never rendered in the operator-facing Phase 5 block |

### ValidationResult
<!-- @id: E-7H6T8GPC3J | @annotation: Layer-0 validation record shape: check kind, subject, validity, VAL/PROT code, redacted message, severity -->

`{check: subject-reference|justification-format|status-extraction, subject_id: string|null, valid: boolean, code: VAL.*|PROT.*, message: string (redacted), severity: severity|null}` — `subject_id` and `severity` optional; the rest required.

### EscalationRecord
<!-- @id: E-E15CDAQEDY | @annotation: Escalation fields: origin role-or-system, reason, severity, blocker, positions, operator request, fallback, resume phase, resolution -->

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `escalation_id` | string | yes | Identifier format |
| `session_id` | string | yes | |
| `raised_by_role` | string \| null | conditional | Required when `raised_by_system` is absent/null; a role catalog ID. Null when `raised_by_system` is set. |
| `raised_by_system` | string \| null | no | `sys-*` identifier of the automated origin when the escalation was raised by a deterministic check rather than a human role. |
| `reason` | enum | yes | `escalation_reason` |
| `severity` | enum | yes | |
| `blocker` | string | yes | 1–2000 chars |
| `positions` | object[] | yes | `{role_id, stance, summary}` per side |
| `operator_request` | string | yes | One concrete decision or missing input |
| `fallback_strategy` | string | yes | What happens if the operator does not answer |
| `timeout_at` | timestamp \| null | yes | `null` when no deadline is set |
| `resolution` | object | yes | `{state: pending\|accepted\|rejected\|superseded\|expired, note, operator_id, resolved_at}` |
| `resume_phase` | integer | yes | Exact phase to resume |

### SessionManifest
<!-- @id: E-RX97HWG3YE | @annotation: Session state record: identity, brief versioning and CA-3 chain, clarification lifecycle counters, roles, budget, phase state, artifacts, hash chain -->

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `schema_version` | integer | yes | `1` |
| `session_id` | string | yes | Identifier format |
| `mode` | enum | yes | `session_mode` |
| `scenario_id` | string | yes | |
| `task_ref` | string | yes | Relative path to the task brief |
| `brief_version` | integer | no | Version of the task brief currently bound to the session. Starts at `1`. Incremented when the **Task Clarifier** (CA-3) clarification pass merges operator answers into the brief (see `protocol-core` §Service Agents, §Pre-Phase 0 step 5) **and when the Clarification Round merges operator post-consensus answers into the brief** (`protocol-core` §Phase 5 Extension). Present whenever a clarification pass has run; `1` or absent means the brief is unchanged since submission. Roles at Phase 1 MUST be presented the current-version brief and may flag contradictions against prior versions. |
| `pre_phase_0` | object | no | Crash-resume progress marker for the Pre-Phase 0 block: `{state: pending\|complete, completed_at: timestamp, brief_version_before: integer}` (`execution-runtime` §Crash Semantics). `complete` means CA-2 through the CA-3 brief amendment (or its skip) finished; on resume the whole pre-phase block is skipped. Absent means the block has not run. |
| `clari_pass_skipped` | boolean | no | `true` when the CA-3 pass ran no synthesis (LLM failure with the operator choosing `ACCEPT` on raw signals; `protocol-core` §Service Agents). Paired with `skip_reason`. |
| `skip_reason` | string | conditional | Required when `clari_pass_skipped` is `true`; precise cause (`synthesis_failed` \| `llm_timeout` \| `prompt_violation` \| `economy_skip`). `economy_skip` records a planned CA-3 skip by session economy (consensus `sess-v3-win1-backlog`, BLG-sess-fix-5); no producer exists until the code-Moderator plans economy skips — the value is reserved so an unknown-token failure cannot appear later. |
| `supplement_rounds_used` | integer | no | Clarification Rounds executed post-resolution (see `protocol-core` §Phase 5 Extension). Absent/`0` before the first round. |
| `supplement_rounds_max` | integer | no | Hard bound on Clarification Rounds. Default **2** (one general learning round + one targeted contradiction retry). Enforced at tool/fallback level. |
| `learning_complete` | boolean | no | `true` once the Clarification Round cycle has closed (amendments applied or exhaustion reached). Absent/`false` while questions are open. Together with `supplement_rounds_used` this expresses the clarification lifecycle; no new `phase_state` value is introduced. |
| `questionnaire_version` | integer | no | Monotonic per-session counter of supplement answer batches. Starts at `1` on the first supplement write. Independent of `brief_version`; hash-chained alongside it. |
| `current_phase` | integer | yes | `0`–`5` (`0` = Pre-Phase 0, infrastructure-only; never presented to the operator) |
| `excluded_core_roles` | string[] | yes | Always present; empty array when all Core roles are active. Explicitly excluded Core role identifiers. Each entry must refer to a defined Core tier role ID (`VAL.006`). Used only when `operator_approval` is present. |
| `operator_approval` | boolean | no | `true` when Core role exclusions are deliberate and approved by the operator. Must be `false` or absent when `excluded_core_roles` is empty. If `true`, `excluded_core_roles` MUST not be empty. |
| `no_consensus_budget` | integer | yes | Maximum discussion rounds before budget exhaustion transitions 4→`awaiting-operator`. See protocol-core §Outcome-to-Transition table for semantics. Budget decrements per Phase 3 round; zero exhausts it and forces `blocked-escalation` on next Phase 4 evaluation. |
| `phase_state` | enum | yes | `active`, `awaiting-operator`, `resolved`, `failed` |
| `active_roles` | string[] | yes | Core roles unless listed in `excluded_core_roles` with `operator_approval: true`; see §InvalidFormat Policy for the full rule. |
| `pending_operator_action` | string \| null | yes | `null` when none |
| `configuration_source` | enum | yes | `auto_generated` (formed by service agents from the task brief), `operator_edited` (operator set or amended the configuration), `mixed` (both). Records who authorized the final config shape; independent of execution traces. |
| `role_agent_config` | object | yes | Per-role parameters actually used |
| `artifacts` | object | yes | Paths to phase files and final artifacts. The canonical current brief is always `task-brief.md`; prior versions are archived under `service-agents/brief-archive/v<N>.md` (audit/reconstruction only; chain integrity is carried by `brief_snapshot_hash`). In fallback mode the Clarification Round layout lives here: `answers.md` (hash-chained supplement), `task-brief-amended.md` (brief v2), `learning-round-<role>.md` per re-reviewed role, under `sessions/<session_id>/` (`protocol-core` §Phase 5 Extension) |
| `created_at` / `updated_at` | timestamp | yes | |
| `manifest_hash` | string | yes | Hash of canonical JSON without this field |
| `previous_manifest_hash` | string \| null | yes | Hash chain; `null` on first write |
| `pre_check_override` | string \| null | no | Reason recorded when `council.override_precheck` is invoked (operator verb). Empty or absent when no override was applied. Logged as a `precheck.overridden` event in the event log. |

## InvalidFormat Policy
<!-- @id: E-SW1QDMNAHX | @annotation: No-default rule on unparseable status, blocked-escalation routing, missing Core role as blocking protocol error -->

`extract_role_status()` returns `RoleStatus.extraction = invalid-format` when the status cannot be parsed unambiguously. The runtime MUST NOT default to `agree` or `concerns`. The session enters `blocked-escalation` with `escalation_reason = information-gap`; the raw review text is preserved, and the role is not counted as agreeing. The operator may resume after supplying an interpretation or re-running the role.

A missing Core role is a blocking protocol error, not a simplification: `blocked-escalation` with `escalation_reason = risk-threshold-breach`.

## Event Envelope
<!-- @id: E-6NNDBZA727 | @annotation: Canonical envelope for all services including Documenter events: actor, event types, redaction, stub notes -->

One envelope for all services. Documenter's `documenter.issue` and `documenter.approval` are event types inside this envelope, not a separate contract.

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `schema_version` | integer | yes | `1` |
| `event_id` | string | yes | Unique; idempotency key |
| `event_type` | enum | yes | `session.phase-changed`, `role.review-completed`, `consensus.computed`, `escalation.opened`, `escalation.resolved`, `documenter.issue`, `documenter.approval`, `documenter.override_gate`, `notice.simplification-applied`, `notice.fallback-deferred`, `notice.contradiction_unresolved`, `questionnaire.answers-received`, `questionnaire.clarification-complete`, `precheck.running`, `precheck.passed`, `precheck.failed`, `precheck.overridden`, `precheck.unavailable` |
| `emitted_at` | timestamp | yes | |
| `session_id` | string \| null | yes | Mandatory for session-specific events; nullable (`null`) only for corpus-wide Documenter audits that scan across all sessions. |
| `phase_id` | integer \| null | yes | |
| `actor` | object | yes | `{kind: operator\|agent\|service, id}` |
| `severity` | enum \| null | yes | |
| `payload` | object | yes | Type-specific; redacted |
| `causation_id` / `correlation_id` | string \| null | yes | Cause event and protocol round |
| `caller_class` | string \| null | no | When present, echoes the auth layer's caller class resolution (`operator`, `agent`, or `service`). Set by Layer 2 ingress before events flow to Layer 1; omitted when auth is not applicable to this event source (e.g., internal Layer 1 transitions). |

Actor carries two distinct fields: `actor.kind` is the caller class (`operator`, `agent`, or `service`); `actor.id` is the principal identifier (e.g. `op-...` for operators, UUID for agents). The envelope also implicitly records the auth layer's validation result via `severity` when an auth-related event is emitted (see AUTH.* error codes below).

Stub note (D7): `documenter.override_gate` is retained as a dormant stub only — the Documenter service was deleted in the v1.5 reconstruction and no live producer emits this event; the operational path is `council.override_precheck` with `precheck.overridden`. The entry persists solely for replay compatibility with archived session event logs. `precheck.unavailable` likewise has no live producer under the current two-check pre-check model (see `../archive/service-contract/error-management.md` §Pre-Check Gate Specification); it is retained as a reserved stub for a future readiness probe.

Redaction rule: manifests and events MUST NOT contain secrets, full prompts, or document text. Hashes, identifiers, counts, and short summaries are allowed.

## Error Management
<!-- @id: E-KHVNQ3PMCS | @annotation: Pointer section: codes, precedence, schema versioning, golden fixtures live in error-management.md -->

Error codes, configuration precedence, schema versioning, critical finding validation, and golden fixtures are in `../archive/service-contract/error-management.md` (archived v0.x remnant, history only).

## Cross-References
<!-- @id: E-BYP915Q48N | @annotation: Pointers to error-management, layers, execution runtime, operator ingress, archived configuration guide -->

- `archive/service-contract/error-management.md` — error codes, config, validation process, golden fixtures (SUPERSEDED, archived)
- `planned-architecture/layer-0.md` — functions consuming these schemas
- `planned-architecture/layer-1.md` — producers of role artifacts
- `execution-runtime/index.md` — phase and persistence semantics
- `archive/operator-ingress/index.md` — rendering and escalation delivery (SUPERSEDED, archived)
- `archive/documenter-service/configuration-guide.md` — Documenter event payloads (SUPERSEDED, archived)
