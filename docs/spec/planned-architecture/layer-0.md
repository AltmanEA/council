# Layer 0 — Protocol Enforcement
<!-- @id: D-FNWBA9R3JS | @annotation: Layer 0 protocol-enforcement contract: pure-Python deterministic functions, boundary rules, ADR-001 invariants | @version: 1 | @status: draft | @changelog: applied a1-d-fnwba9r3js -->

id: planned-architecture-layer-0
Version: 0.2.6
Status: draft
Abstraction: protocol
allow_non_index_paths: true
changelog-path: CHANGELOGS/planned-architecture.changes.md

---

## Purpose
<!-- @id: E-HR0WH9W1ZM | @annotation: Zero-framework-dependency deterministic enforcement, testable by direct import -->

Deterministic enforcement of all protocol rules. Zero framework dependencies. Pure Python functions. Testable by direct import.

## Interface Contract
<!-- @id: E-NK54SDJ27N | @annotation: The four public Layer 0 functions and their return-type contracts -->

```python
def evaluate_consensus(role_statuses: list[dict]) -> ConsensusVerdict
def validate_subject_references(subjects: list[dict], text: str) -> list[ValidationResult]
def extract_role_status(review_text: str) -> RoleStatus | InvalidFormat
def check_justification_format(finding: dict) -> FormatValid | FormatInvalid
```

### extract_role_status() — Signature & Return Type
<!-- @id: E-GS3632T3YZ | @annotation: Role-status extraction signature and the no-default-on-invalid-format rule -->

```python
def extract_role_status(review_text: str) -> RoleStatus | InvalidFormat
```

Returns a `RoleStatus` with `extraction = parsed` on success, or an `InvalidFormat` artifact when parsing fails. Consumers MUST NOT default to any status from an invalid-format response; see §InvalidFormat Policy for session handling. Layer 1 passes this return type directly to the consensus computation pipeline.

### InvalidFormat
<!-- @id: E-406291Z0MM | @annotation: Unparseable-review artifact: required fields and blocked-escalation consequence -->

Produced by Layer 0 `extract_role_status()` when the review text cannot be parsed (status enum unrecognizable, required fields absent). Consumers MUST NOT infer a default status; the session enters `blocked-escalation` with `escalation_reason = information-gap`.

| Field | Type | Required | Rule |
|-------|------|----------|------|
| `error_code` | string | yes | Always `invalid-format` |
| `raw_text_hash` | string | yes | `sha256` of the original review text submitted by the role |
| `parse_attempted` | boolean | yes | `true` — indicates an attempt was made and failed |
| `role_id` | string \| null | no | If known from the envelope context; absent if the review itself is malformed |
| `session_id` | string \| null | no | If known from the envelope context; absent if the review itself is malformed |

## Boundary Rules
<!-- @id: E-SMCRN9S3AD | @annotation: Layer 0 reachable only through Layer 1; framework imports forbidden at this layer -->

- Only called by Layer 1 (role execution). Never directly accessed by Layer 2 (Operator Ingress tools). If Layer 2 needs protocol behavior, it calls through Layer 1.
- No framework imports allowed at this layer. No LangChain, no LangGraph, no FastAPI, no SQLite dependencies.

## Invariants (ADR-001: Structural assertions + property-based tests)
<!-- @id: E-S1WXYZQPVV | @annotation: Assertion/property-test invariant table: core roles, escalation integrity, consensus immutability, justification, severity, stance -->

All enforced via explicit `assert` statements and Hypothesis property tests. No LLM participates in safety verification.

| Invariant | Description |
|-----------|-------------|
| Core role presence | All Core-tier roles are active by default; exclusion requires `excluded_core_roles` + `operator_approval: true` in SessionManifest (service-contract §SessionManifest). Missing Core role without approval is a blocking error (PROT.001). |
| Escalation integrity | Escalation paths cannot be removed or weakened by any parameter |
| Consensus immutability | Consensus computation logic cannot be overridden by scenario configuration |
| Justification enforcement | Critical finding justification validation always runs regardless of task complexity |
| Severity blocking rule | Only medium and above can contribute to blocking a task |
| Stance structural check | Disagreement detection uses machine-readable stance fields, not textual interpretation |

## Persistence
<!-- @id: E-TFESFAJMNE | @annotation: Per-phase JSON files under sessions/<id>/: no shared state, no ACID, no SQLite, no pickles -->

Phase state serialized as individual JSON files in `sessions/<id>/`. No shared state between sessions. Short-lived tasks only — no ACID required. No SQLite. No pickled checkpoints. Plain JSON with sorted keys on write.
