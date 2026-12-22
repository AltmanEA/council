# Error Management & Policy
<!-- @id: D-1737QJ8J0T | @annotation: Error management: code registry, critical-finding validation, remediation and gate contracts | @version: 1 | @status: archive | @changelog: archived v0.x remnant (Tier-A H4 disposition) -->

id: service-contract-error-management
Version: 0.6.0
Status: archive
Abstraction: format
allow_non_index_paths: true
changelog-path: CHANGELOGS/service-contract.changes.md

---

## Error Code Registry
<!-- @id: E-R57B59M914 | @annotation: Registry of error codes with categories and fixed wire values -->

| Code | Meaning | Operator action |
|------|---------|-----------------|
| `VAL.001` | Schema or unknown-field violation | Fix request |
| `VAL.002` | Unknown enum value | Fix request |
| `VAL.003` | Missing required field | Fix request |
| `VAL.004` | Trust floor mismatch | Retry at or above the derived floor |
| `VAL.005` | Audit token missing, stale, or out of scope | Re-run `audit()` |
| `VAL.006` | `excluded_core_roles` entry not a defined Core tier role ID | Fix configuration |
| `PROT.001` | Missing Core role (detected by CA-2 invariant check, manifest validation, or direct inspection) | Escalate |
| `PROT.002` | Invalid role status format | Escalate |
| `PROT.003` | Consensus rule violation | Escalate |
| `PROT.004` | Invalid phase transition | Retry; escalate if persistent |
| `PROT.005` | Blocking finding present | Resolve finding, re-audit |
| `PROT.006` | Operator approval timed out | Resume or cancel |
| `PROT.007` | Pre-check integrity gate failed | Block execution; run audit or request override |
| `MODEL.001` | Provider rate limit | Retry |
| `MODEL.002` | Provider authentication failure | Fix configuration |
| `MODEL.003` | Provider timeout | Retry |
| `IO.001` | Atomic write failed | Retry |
| `IO.002` | Manifest hash chain broken | Escalate |
| `IO.003` | Session lock held | Wait, then retry |
| `IO.004` | Delegated skill failure | Inspect trace, retry |
| `CONFIG.001` | Missing API key | Fix configuration |
| `CONFIG.002` | Invalid scenario or conflicting configuration | Fix configuration |
| `AUTH.001` | Expired credential | Fix request |
| `AUTH.002` | Invalid signature / tampered token | Fix credential |
| `AUTH.003` | Unrecognized caller class | Fix MCP or integration config |
| `AUTH.004` | Revoked credential | Re-authenticate |
| `PROT.GATE.001` | Pre-check or pre-audit gate failure requiring override | Record override via `council.override_precheck(reason, operator_id)` and re-attempt |
| `PROT.008` | Pre-check deterministc-predicate implementation fault (check could not execute) | Block transition; request `council.override_precheck` |
| `VAL.amendment_contradiction` | Clarification Round: a role flags that an authoritative operator answer contradicts the verdict on a named subject (`protocol-core` §Phase 5 Extension step 5) | Targeted learning-round retry on that subject; if unresolved, archived as `notice.contradiction_unresolved` |
| `VAL.supplement_scope_widened` | Clarification Round: an operator answer introduced subjects outside the session scope — informational flag, never a block | None required; learning round escalates to all active roles and the footer logs the added/removed subjects |
| `IO.999` | Unhandled exception during delegate() execution | Capture post-mortem trace (the trace procedure lived in the superseded v0.x Safety Protocol, now in the archive), escalate |

Note: `PROT.008` formerly read "Pre-check integrity gate unavailable (Documenter unreachable)". After the Documenter v1.5 reconstruction the Documenter-audit leg of the gate no longer gates (see §Pre-Check Gate Specification); the code is retained for registry continuity and redefined for implementation-level predicate faults.

Documenter mapping: `hash_mismatch` → `IO.002`; `trust_mismatch` → `VAL.004`; `audit_mismatch` → `VAL.005`; `blocking_finding` → `PROT.005`; `skill_failure` → `IO.004`; `operator_timeout` → `PROT.006`; `gate_failure` → `PROT.GATE.001`; `unknown` → `IO.999`.

## Configuration Precedence
<!-- @id: E-VFFQ035ZFK | @annotation: Precedence order for error-handling configuration sources -->

Highest to lowest: (1) explicit MCP request value; (2) scenario file (including service-agent parameters); (3) `defaults/policy.yaml`; (4) built-in safe defaults. The former `documenter_policy.yml` precedence level was removed with the Documenter v1.5 reconstruction (no Documenter policy file exists). No external schema-mapper file is shipped at MVP — `schema_versions.json` mentioned in prior drafts is explicitly reserved but non-runtime per ADR-005 (§Schema Versioning). A conflict between scenario and policy on a safety parameter is `CONFIG.002`, never a silent winner.

## Schema Versioning
<!-- @id: E-TV2VAWFYDX | @annotation: Versioning of artifact schemas and the migration stance -->

`schema_version` is reserved and fixed at `1` for MVP. Unknown versions are rejected with `VAL.001`. No migration chain ships at MVP; the field exists so a chain can be added without changing artifact identity. Any future migration MUST preserve the downgraded-critical transparency list. The file `schema_versions.json` referenced in prior drafts is **not shipped at MVP** — it is explicitly reserved (non-runtime) for a post-MVP migration decision per ADR-005. Producers MUST NOT emit events referencing it; consumers MUST ignore it if present.

## Critical Finding Validation Process
<!-- @id: E-5FXE0F8R8D | @annotation: Validation process for critical findings: justification check and automatic downgrade -->

Validation follows a strict three-phase pipeline. Each phase operates on the original text and its outputs feed into the next:

1. **Schema Acceptance.** The artifact structure is validated against the JSON schema only (required fields present, correct types, known field names). The `justification` field is NOT required at this stage regardless of severity; a missing justification does not block submission (`VAL.003` is not emitted for missing `justification`). An invalid schema blocks submission entirely (`VAL.001`).
2. **Protocol Downgrade.** If the finding has `severity = critical`, the moderator checks whether the justification passes format validation (non-empty string naming at least one concrete failure mode or attack scenario AND referencing at least one subject identifier from the task's subject list). Valid justification → severity stays `critical`. Invalid or missing justification → severity is downgraded to `high` for protocol purposes. The original finding object is preserved unchanged in the transparency record.
3. **Transparency Record.** Every critical-or-downgraded finding is logged with its original severity, effective severity (after downgrade), and validation result. This log appears in the resolution document and is visible to the operator. No modification of the original text occurs in phases 1 or 2.

### Golden Fixtures
<!-- @id: E-6Y96BWD28R | @annotation: Golden test fixtures defining canonical validation cases -->

Golden fixtures live in `tests/fixtures/contracts/golden_test_cases.yaml`. Each fixture defines a concrete payload for validation against the canonical schemas (`service-contract/index.md` §Artifact Schemas) and error codes (§Error Code Registry). Before Layer 0 is coded, populate the `input_payload` field with concrete JSON/YAML matching the artifact schema, and set `validation_codes` per the table below.

#### Fixture Test Matrix

| Fixture ID | Expected Outcome | validation_codes |
|-----------|------------------|------------------|
| `critical-without-justification` | Severity downgraded from `critical` to `high`; transparency record created; original text preserved | `[VAL.001]` (schema acceptance passes — justification no longer required at MVP) |
| `absent_vs_null_stance` | Distinct interpretation: absent = subject not addressed by role; null = role addressed subject but has no stance | `[VAL.003]` |
| `support_oppose_disagreement` | Disagreement detected; `ConsensusVerdict.outcome = no-consensus` | `[PROT.003]` |
| `invalid_format_status` | extraction = `invalid-format` → session enters `blocked-escalation` with `information-gap` | `[PROT.002]` |
| `missing_core_role` | Missing Core role → `blocked-escalation` with `risk-threshold-breach` | `[PROT.001]` |
| `manifest_hash_break` | Hash chain integrity check fails | `[IO.002]` |
| `documenter_error_category_mapping` | Every Documenter error_category maps deterministically to one registry code | See mapping table below |

#### Documenter Error Category → Registry Mapping (DEPRECATED — superseded by Documenter v1.5)

> **Deprecated:** the Documenter service and its `error_category` field were deleted in the 2026-11-19 v1.5 reconstruction (**Maximum simplicity**). No live producer emits these categories. The table is retained only as the historical Layer 0 mapping target for the `documenter_error_category_mapping` golden fixture; the deterministic registry codes above and `tools/check_all.py` are authoritative.

| error_category | Registry code | Description |
|---------------|--------------|-------------|
| `hash_mismatch` | `IO.002` | Manifest hash chain broken |
| `trust_mismatch` | `VAL.004` | Trust floor mismatch |
| `audit_mismatch` | `VAL.005` | Audit token missing/expired/out-of-scope |
| `blocking_finding` | `PROT.005` | Blocking finding present |
| `skill_failure` | `IO.004` | Delegated skill failure |
| `operator_timeout` | `PROT.006` | Operator approval timed out |
| `gate_failure` | `PROT.GATE.001` | Pre-check/pre-audit gate failure requiring override |
| `unknown` | `IO.999` | Unhandled exception during delegate() execution |

Each entry must be validated by injecting the corresponding error_category into a documenter event and verifying the emitted registry code matches exactly. Duplicate mappings are prohibited.

## Blocking Event Remediation Map
<!-- @id: E-Y44R16EE7B | @annotation: Remediation map for blocking events with the required operator response -->

One row per remediation action. Causes that share the same operator action collapse into one row; split a row when two codes require different actions.

| Cause | Escalation Reason | Error Code | Operator Action |
|-------|-------------------|------------|-----------------|
| Review text cannot be parsed by `extract_role_status()` | `information-gap` | `PROT.002` | Supply interpretation or re-run the role |
| Missing Core role in `active_roles` (applies universally, regardless of detection mechanism) | `risk-threshold-breach` | `PROT.001` | Assign the required role, or set `excluded_core_roles` + `operator_approval: true` |
| CA-2 deterministic invariant check fails on scenario preview | `invalid-scenario-preview` | `PROT.GATE.001` | Review the scenario preview, reject it, resubmit; system falls back to full Core |

## Pre-Check Gate Specification (AI-instruction contract)
<!-- @id: E-MK5HGFAZKZ | @annotation: AI-instruction contract for pre-check gate behavior -->

Until Layer 0 is coded, the pre-check is enforced by instruction-level contract under the "everything first via AI instructions" principle. These pins are mandatory; when Layer 0 is coded they become assert/check calls verbatim (tracked obligation — see consensus `sess-service-contract-review`).

**Canonical two-check model.** The pre-check consists of two independent checks. (1) The **CA-2 locked-core invariant** (pins 1–4): a deterministic, machine-readable predicate on role IDs — it is the only gating check; failure falls back to full Core and escalates with `invalid-scenario-preview`. (2) The **documentation audit** (`tools/check_all.py`): advisory and observability-only — it never gates a phase transition (**Maximum simplicity**, **Commit audit as primary error control**: audit findings are informational; revert, not gating, is the error-control path). Both checks feed observability events; only check 1 gates transitions. There is no "Documenter" gate entity.

1. **Input.** Check 1 operates on the CA-2 output artifact: presence of `core_locked` and the three locked Core role identifiers.
2. **Deterministic predicate.** Every element of `role_catalog.core_locked` appears in the CA-2 locked set, and no unauthorized role (outside the registry) appears. The predicate is a machine-readable list of role IDs, not free text.
3. **Failure disposition.** On fail: fall back to full Core, reject the analyzer output, and escalate with `escalation_reason = invalid-scenario-preview`.
4. **Trace.** Record the full CA-2 input/output hash, the operator-override flag, and which path was taken.
5. **Trigger causality.** Check 1 passes → `precheck.passed`; check 1 fails → `precheck.failed`; check 1 cannot execute (implementation fault) → `precheck.unavailable` reserved stub (no live producer under the current model; see `PROT.008`); operator invokes `council.override_precheck` → `precheck.overridden` with payload `{reason: string, override_count: integer}`. Check 2 (audit) results are recorded as `audit.*` observability events and emit no `precheck.*` events.
6. **Event ordering.** `precheck.passed` MUST precede `session.phase-changed` for any transition into phase ≥ 2; `precheck.failed` blocks until `precheck.overridden` or a retry succeeds. Audit (check 2) results never impose ordering.
7. **Override cap.** `max_overrides_per_session` (numeric, default `1`): once exceeded, the next transition requires a fresh `precheck.passed`.
8. **Operator narrative.** Each `precheck.*` event carries a one-line human-readable summary naming the actual checker (e.g. "CA-2 role composition validated: 3/3 core roles present, 0 unauthorized roles detected"), rendered by Operator Ingress.

## Content Precedence (schema-level only)
<!-- @id: E-T3EKSFEG8H | @annotation: Content precedence at schema level for conflicting field values -->

Schema-level conflicts only (fields, enumerations, error codes, event schemas); documentation precedence lives in `documentation-rules` §2.7.

## Cross-References
<!-- @id: E-VBCN5WBRQE | @annotation: Pointers to service-contract, protocol-core, operator-ingress for code definitions -->

- `index.md` — main artifact & event schemas
- `planned-architecture/layer-0.md` — functions consuming these schemas
- `planned-architecture/layer-1.md` — producers of role artifacts
- `execution-runtime/index.md` — phase and persistence semantics
- `operator-ingress/index.md` — rendering and escalation delivery
- `archive/documenter-service/configuration-guide.md` — Documenter event payloads (SUPERSEDED, archived)
