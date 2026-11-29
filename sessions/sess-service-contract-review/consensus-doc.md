# Consensus Document — Service Contract Review

## Provenance

- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** `ab9ae1f` (v1.6.1 fallback)
- **pin:** `draft-freeze-1`
- **status:** completed
- **date:** 2026-11-25
- **session-number:** Service Contract Review
- **rounds:** Phase 1–3 (full review) → DR1 → operator decisions D1–D11 → **repeat ratification round** (4/4 roles)

## Session Execution Summary

Eight canonical subjects (SUBJ-001 through SUBJ-008) reviewed across Protocol Core v0.6.0 and Project Concept v0.4.0 revisions. One discussion round reached convergence; operator issued binding decisions D1–D11; a repeat ratification round with all four Core roles (plus Operations Engineer) confirmed them. Final role statuses: Architect `agree`, R&S `concerns`, HCD `concerns`, Ops `agree`. No escalation triggered.

---

## Decision

The service contract (v0.3.2) is ratified for revision across all 8 subjects, executed as **clean breaks** under the pinned-engine / draft-branch / no-external-consumers posture. The 4th `escalation_reason` value is added directly to the frozen enum (with atomic propagation to the active `protocol-core`); the `configuration_source` field is redefined; `escalation_detail` is dropped; capability-lifecycle wire impact is fully deferred.

## Rationale

- Clean-break premise (pinned engine, draft-branch edits, no live rollout, no external consumers) structurally eliminates every VAL.001/VAL.002 mixed-version risk raised in the first round.
- The 4th escalation reason legitimately arose from the v2 protocol rework and simply had not propagated everywhere; completing propagation is correct, not a breaking novelty.
- Spec-only closure of the pre-check gate is legitimate under the operator's AI-first principle ("everything first via AI instructions"); consolidated spec-pins give human-monitorability until Layer 0 is coded.
- Redefining `configuration_source` decouples the manifest from the deleted catalog era while preserving a single-glance forensic signal complementary to `ca-run.jsonl` traces.

## Subject Outcomes

| Subject ID | Outcome | Summary Rationale | Impact Classification |
|------------|---------|-------------------|----------------------|
| SUBJ-001 | Ratified — add `invalid-scenario-preview` as 4th enum value; atomic propagation to protocol-core; **drop `escalation_detail`** | 4/4 ratify enum; `escalation_detail` dropped 3-1 (Architect dissent logged) | enum extension + cross-doc atomic edit |
| SUBJ-002 | Ratified — add `phase_id: 0` (Pre-Phase 0), infrastructure-only, stripped from operator view | additive enum value; rendering-layer enforcement required | additive enum value |
| SUBJ-003 | Ratified — rename `locked_roles` → `excluded_core_roles`, always-present array, clean break; add `VAL.006` | removes naming ambiguity + absent-vs-empty redundancy | mechanical rename + lockstep updates |
| SUBJ-004 | Ratified — unified Blocking Event Remediation Map, row-per-action, row 3 = real `invalid-scenario-preview` | single authoritative triage table | additive table |
| SUBJ-005 | **Deferred post-MVP** (operator chose option A); HCD dissent logged | no wire impact now | scope reduction |
| SUBJ-006 | Ratified — spec-only closure with 8 consolidated spec-pins | monitorable via AI-instruction traces pre-Layer-0 | additive event schemas |
| SUBJ-007 | Ratified — purge v0.x vestiges; keep one-line `documenter.override_gate` event stub + note | runbook correctness | mechanical removal + ru-link scan |
| SUBJ-008 | Ratified — add `raised_by_system` (string\|null), conditional `raised_by_role`, `sys-*` namespace, Ingress label lookup | distinguishes automated vs human escalations | additive fields |
| SUBJ-009 (D9) | Ratified — redefine `configuration_source` → `{auto_generated, operator_edited, mixed}` | 4/4 role consensus on option B | enum redefinition |

## Conflicts & Operator Decisions

- **SUBJ-001 `escalation_detail`:** Architect argued *keep* (diagnostic provenance for the 4th reason); R&S, HCD, Ops argued *drop* (redundant with structured `reason`, schema purity, diagnostics belong in CA-2 trace / event `payload`). Resolved **3-1 DROP**; Architect reservation recorded. Operator confirmed DROP.
- **SUBJ-005 capability-status visibility:** Architect, R&S, Ops ratified defer; HCD **dissented**, wanting a display-only `capability_status: draft|tried|code` tag now (zero runtime cost, restores trust calibration). Operator chose **option A — full defer**, HCD dissent recorded as transparency.
- **SUBJ-002 (first round):** HCD initially preferred Option B (no `phase_id: 0`); after R&S's challenge that transparency collapses three distinct states, HCD withdrew and converged on adding `0`.

## Per-Subject Proposed Edits

**SUBJ-001** — `docs/en/service-contract/index.md` §Frozen Enumerations: `escalation_reason` → append `invalid-scenario-preview`. Add glossary-label line `invalid scenario preview` → `invalid-scenario-preview`. **Atomic co-commit required** with `docs/en/protocol-core/index.md` §Outcome-to-Transition table (add the 4th reason) and §Escalation Reasons prose — verify via `tools/check_all.py` (prose-contract sync, AGENTS.md §1.7). Do **not** add `escalation_detail`.

**SUBJ-002** — §Frozen Enumerations `phase_id` row: prepend `0` (`pre-task-analysis`, infrastructure-only). Pin `SessionManifest.current_phase` range to `0`–`5`; runtime MUST NOT treat `0` as equivalent to `1`. Operator Ingress strips `phase_id: 0` from all user-visible timelines/status.

**SUBJ-003** — Rename `locked_roles` → `excluded_core_roles` everywhere (SessionManifest table, `active_roles` derivation rule, and the `operator_approval` cross-reference: "must be false or absent when `excluded_core_roles` is empty"). Always-present array; empty = all Core roles active; remove absent-vs-empty dual language. Add `VAL.006` ("`excluded_core_roles` entries must match defined Core tier role IDs") at manifest-creation validation. Changelog note: applies to **new sessions only**; hash chain intact because hashes bind serialized content, not key names.

**SUBJ-004** — New "Blocking Event Remediation Map" (Cause | Escalation Reason | Error Code | Operator Action), **one row per remediation action** (group shared-action causes; split a row when two codes require different actions). Row 3 = `invalid-scenario-preview` → operator action: review scenario preview, reject, resubmit; system falls back to full Core.

**SUBJ-005** — No edits. Capability-lifecycle wire representation deferred post-MVP.

**SUBJ-006** — Spec-pins (consolidated, all required):
1. Input artifact = CA-2 output `core_locked` + the three locked Core role identifiers.
2. Deterministic machine-readable predicate over locked Core role IDs and unauthorized-role exclusion.
3. Failure disposition: fallback to full Core, reject analyzer output, escalation reason per invariant.
4. Mandatory CA-run trace (full CA-2 input/output hash, override flag, path taken).
5. Trigger causality table: high/critical finding → `precheck.failed`; none → `precheck.passed`; Documenter unreachable → `precheck.unavailable`; operator override → `precheck.overridden {reason, override_count}`.
6. Event ordering: `precheck.passed`/`precheck.unavailable` MUST precede `session.phase-changed` (phase ≥ 2); `precheck.failed` blocks until override or retry success.
7. `max_overrides_per_session` cap (numeric, with default).
8. One-line human-readable operator narrative per pre-check event (Operator Ingress spec).

**SUBJ-007** — Remove `documenter_policy.yml` from Configuration Precedence; replace `documenter.override_gate()` with `council.override_precheck` in `PROT.GATE.001`; remove the deprecated Documenter Error Category → Registry mapping table (the golden-fixture matrix already serves validation). Keep a one-line note on any surviving `documenter.override_gate` event-type stub explaining why it remains until the Moderator handles the transition. After purge, grep `docs/ru/` for orphan cross-references.

**SUBJ-008** — EscalationRecord: add `raised_by_system` (string | null, no); make `raised_by_role` conditionally required (required unless `raised_by_system` is non-null) and reflect this in the table's Required column. Document the `sys-*` prefix in §Common Conventions. **Normative Operator Ingress requirement:** render human-readable labels from `sys-*` via a lookup table (e.g., `sys-ca2-invariant-check` → "CA-2 Role Analyzer (pre-check)"); never expose raw machine identifiers.

**SUBJ-009 (D9)** — Redefine `configuration_source` enum → `auto_generated` | `operator_edited` | `mixed`. Forensic note: `ca-run.jsonl` proves *what happened during agent execution*; `configuration_source` proves *who authorized the final config shape* — complementary, not duplicative.

## Reservations

| Role | Reservation | Linked Subject |
|------|-------------|----------------|
| Architect | Retain `escalation_detail` for 4th-reason diagnostics — dissent, lost 3-1 | SUBJ-001 |
| Architect / R&S | Confirm clean-break migration step on rename; document that hashes bind content, not key names (chain not retroactively broken) | SUBJ-003 |
| Human-Centric Designer | **Dissent stands**: blind defer leaves operators unable to calibrate trust without draft-vs-code signal | SUBJ-005 |
| R&S | Spec-only gate is a known-process weakness; log explicit trigger condition for Layer 0 coding (before first `[code]` promotion of CA-2 evaluation) | SUBJ-006 |
| HCD | Lock the pre-check narrative template in the same changeset; codify `sys-*` label lookup normatively in `operator-ingress` | SUBJ-006 / SUBJ-008 |
| Architect / Ops | Track spec-ambiguity vs genuine-violation failure rate as a post-MVP feedback loop; pre-check latency (`gate_duration_ms`) recommended in payloads | SUBJ-006 |
| Ops | If Layer 1 later adds non-Documenter readiness probes, reserve `precheck.completed` as a generic alias then (not now) | SUBJ-002 / SUBJ-006 |

## Open Questions

— None — (all first-round open questions resolved by operator decisions D9–D11; see Subject Outcomes and Conflicts).

## Action Items

| # | Action | Responsible | Priority |
|---|--------|-------------|----------|
| A1 | Atomic commit: `escalation_reason` 4th value + protocol-core §Outcome-to-Transition + glossary label; drop `escalation_detail`; verify via `check_all.py` | Architect | Critical |
| A2 | Add `phase_id: 0`, update `current_phase` range, strip phase 0 in Ingress | Architect | Medium |
| A3 | Rename `locked_roles` → `excluded_core_roles` (lockstep `active_roles` + `operator_approval`); add `VAL.006`; changelog clean-break note | Operations Engineer | High |
| A4 | Draft Blocking Event Remediation Map (row-per-action) | Reliability & Security | High |
| A5 | Author the 8 consolidated pre-check spec-pins | Operations Engineer | High |
| A6 | Purge v0.x vestiges + `council.override_precheck` standardization + `docs/ru/` orphan-link scan | Reliability & Security | Critical |
| A7 | EscalationRecord `raised_by_system` + conditional `raised_by_role` + `sys-*` conventions + Ingress label lookup | Architect | Medium |
| A8 | Redefine `configuration_source` → `{auto_generated, operator_edited, mixed}` | Human-Centric Designer | Medium |
| A9 | Log Layer-0 coding trigger condition for CA-2 gate as tracked open item | Operations Engineer | Medium |
| A10 | Defer capability-lifecycle wire changes; optionally queue lightweight draft-vs-code report post-MVP | Architect | Low |

## Escalation References

— None — (no subject reached `blocked-escalation`; final statuses `agree`/`concerns` only).

## Downgraded Critical Findings

— None — (no critical findings were downgraded for invalid justification; the one Critical on SUBJ-001 was *resolved* by the operator's enum decision, not downgraded).

## Migration Impact Assessment

| Layer | Consumers Affected | Changes Required |
|-------|-------------------|------------------|
| Layer 0 (parsers, validators) | `escalation_reason` parser (accept 4th value); `phase_id` parser (accept `0`); manifest parser (`excluded_core_roles` + `VAL.006`); EscalationRecord validator (`raised_by_system`, conditional `raised_by_role`) | Accept new enum values + renamed field + new conditional; no mixed-version risk (pinned engine) |
| Layer 1 (producers) | Scenario loader emits `excluded_core_roles` (always present); persistence handles `raised_by_system`; pre-check gate emits structured `precheck.*` payloads; CA-2 writes `sys-*` escalation origin | Emission-logic updates; producer notice that `raised_by_role` is now conditional (else `VAL.003`) |
| Layer 2 (Operator Ingress) | Strip `phase_id: 0` from views; render `sys-*` human labels via lookup; pre-check one-line narratives; remediation-map display | Rendering-layer changes (no schema change) |
| Translation mirror (`docs/ru/`) | `excluded_core_roles` ("Исключённые базовые роли"), new enum values, `configuration_source` values, remediation map; `sys-*` kept as wire with localized display strings | Retranslate after EN lands; full-dictionary scan for renamed term + orphan links |

## Open Questions for Operator

— None — (both items raised for sign-off were resolved in this round: SUBJ-005 → option A defer; `escalation_detail` → confirmed DROP).
