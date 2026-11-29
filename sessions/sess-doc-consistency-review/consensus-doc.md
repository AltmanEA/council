# Consensus Document — Consistency Review of v2-Updated Documents

## Provenance

- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** `ab9ae1f` (v0.6.1 fallback)
- **status:** completed — awaiting operator decisions D-a/D-b (SUBJ-002, SUBJ-004) and step-5 Approve
- **date:** 2026-11-25
- **session-number:** Consistency Review of v2-Updated Documents
- **rounds:** Phase 1–3 (full review, 4 roles) → discussion round; final statuses A `agree`, R&S `agree`, HCD `concerns`, Ops `agree`. Outcome: `conditional`. No escalations.

## Decision

The documents updated in commits 64e60ca..affae96 are structurally aligned with project-concept v0.4.0 (Principles 5/6) **with remediations**, not rewrites. All five contested subjects resolved to converged remediations except two enumeration choices that require binding operator decisions (D-a SUBJ-002, D-b SUBJ-004). Mechanical sync defects (stale `locked_roles`, EN/RU version skew, dead references, typo) are executed as lockstep fixes — several are incomplete executions of already-ratified decisions (D3, D7) from `sess-service-contract-review`.

## Rationale

- The prior consensus (`sess-service-contract-review`, SUBJ-001..009, decisions D1–D11) is ratified; what was found is mostly **prose-contract divergence** (AGENTS.md §1.7) — committed text not fully implementing ratified decisions — which is a documentation defect class, not a reopening.
- Clean-break posture (pinned engine, no external consumers) makes atomic purge/remap safe.
- OP-2/OP-3 forbid resurrecting a gating Documenter: the pre-check contract must describe the two checks that actually exist (CA-2 invariant = blocking; `check_all.py` audit = advisory observability).

## Subject Outcomes

| Subject | Outcome | Impact |
|---------|---------|--------|
| SUBJ-001 pre-phase ownership | Ratified 4/4 — scenario L28 → "Declares roles and parameters; inherits pre-phases from protocol-core (see §Scenario vs Protocol Core)"; L16 precision sentence ("may reference pre-phases declared by the protocol but do not define new ones") | mechanical correction |
| SUBJ-002 missing-Core escalation reason | **Operator decision D-a** (options below). 3 roles converge on explicit decision-tree/anti-"appropriate reason" rule; disagreement is only on the reason label mapping | enum semantics edit |
| SUBJ-003 pre-check gate ghost Documenter | Ratified 4/4 — two-check architecture canonical sentence; `precheck.unavailable` removed from blocking ordering/pin 5, kept `[DORMANT — no live producer]` stub; PROT.008 deprecated-with-note; pin 8 narrative names the actual checker | semantic edit, 3 files |
| SUBJ-004 stale event enum | Ratified in substance: add `precheck.running`; D7 note for `documenter.override_gate`; **operator decision D-b** on purge vs `[HISTORICAL]` for `notice.documenter_tier2_interlock`, `notice.quick_review_disabled`; purge `notice.activation_active/invalid` in operator-ingress | enum edit |
| SUBJ-005 glossary coverage | Ratified 4/4 — new "Service Agents" subheading: Service Agent, Context Collector (CA-1), Task Analyzer (CA-2), Scenario Preview; "Locked-Core Invariant" under Interaction Protocol; capability statuses stay anchored in protocol-core; interim maturity signal: CA-2 output narrative one-line `[draft]/[tried]/[code]` per invoked capability (no schema change; HCD wire-field dissent stays on record) | additive glossary |
| Mechanical | (M1) `locked_roles`→`excluded_core_roles` in 6 files: scenario EN+RU, execution-runtime EN+RU, planned-architecture/layer-0 EN+RU; (M2) project-reference RU version sync 0.4.0-draft→0.5.0-draft; (M3) define `protocol.max_discussion_rounds` (default **3**) in `defaults/policy.yaml` + protocol-core "Protocol Defaults" subsection, fix scenario L49 reference EN+RU; (M4) execution-runtime typo `percheck failed`→`precheck.failed`; (M5) `session-complexity-threshold.md` reference resolves only under `draft/` — reword protocol-core CA-2 row to cite it as a draft-workspace artifact | mechanical |

## Conflicts & Operator Decisions Required

**D-a (SUBJ-002) — escalation reason for missing Core role.** All roles agree the Outcome-to-Transition phrase "the appropriate reason" must be replaced by an explicit deterministic rule. Three mappings remain on the table:

- **Option A (Architect):** path-independent — all missing-Core outcomes → `risk-threshold-breach` ("reason describes the outcome, not the detector"); explicit rule text in protocol-core note + remediation-map row 2 + PROT.001.
- **Option B (Ops + R&S, majority):** path-dependent routing — CA-2 invariant fail → `invalid-scenario-preview`; direct-manifest/validator detection → `information-gap` (repairable config error, request names missing role IDs); operator-approved exclusion path keeps `risk-threshold-breach` + clarifying note. No new enum values.
- **Option C (HCD):** new reason `configuration-integrity-failure` propagated atomically (enum + glossary + all docs + operator-ingress); rejected by 3 roles as disproportionate enum proliferation.

Recommendation (moderator): **Option B** — majority, zero new wire values, distinguishes detector semantics the operator must act on differently; satisfies R&S determinism requirement and HCD's "prose must say what actually happened" (request text names the missing role).

**D-b (SUBJ-004) — stale event types.** Architect+HCD: purge `notice.documenter_tier2_interlock`, `notice.quick_review_disabled` now (matches ratified D7 "purge v0.x vestiges"; no live producers; clean-break precedent). Ops+R&S: keep with `[HISTORICAL — no producer emits]` notes until Moderator build. Recommendation (moderator): **purge** — consistent with ratified D7 and the no-external-consumers premise under which R&S's parser-compatibility concern does not apply.

## Reservations

| Role | Reservation | Subject |
|------|-------------|---------|
| HCD | Wire-level `capability_status` deferment dissent stands (from sess-service-contract-review); accepted interim = CA-2 narrative maturity line | SUBJ-005 |
| HCD | If SUBJ-002 resolves to Option A, the "keep + note" is acceptable **only** if the clarifying prose is normative Escalation Record text, not a parenthetical | SUBJ-002 |
| R&S | Layer-0 coding trigger for CA-2 gate stays a tracked open item (carried from prior session); post-MVP reassessment of Option B if external manifest producers emerge | SUBJ-002/003 |
| Architect | `precheck.unavailable` retained as reserved stub (for future readiness-probe expansion), not purged | SUBJ-003 |

## Action Items

| # | Action | Files |
|---|--------|-------|
| A1 | SUBJ-001 L28/L16 merged text | scenario EN+RU |
| A2 | Per chosen D-a option: replace "appropriate reason" + remediation-map row 2 + (if B) decision-tree wording | protocol-core, service-contract, error-management (+RU) |
| A3 | SUBJ-003 canonical two-check sentence; pin 5/6 restructure; `precheck.unavailable` [DORMANT]; PROT.008 deprecation note; pin 8 narrative rewrite | error-management, operator-ingress (+RU) |
| A4 | Enum: add `precheck.running`; D7 note `documenter.override_gate`; apply chosen D-b; operator-ingress purge `notice.activation_*` | service-contract, operator-ingress (+RU) |
| A5 | Glossary: Service Agent / Context Collector / Task Analyzer / Scenario Preview / Locked-Core Invariant; bump via Documentation Worker flow | glossary EN+RU |
| A6 | Mechanical M1–M5 | 6+ files per table |
| A7 | Run `tools/check_all.py` advisory audit; verify RU mirrors with `check_parity.py` | repo-wide |

## Escalation References

— None — (no `blocked-escalation`; contested enum choices routed to operator as ordinary step-5 decisions, not protocol escalations).

## Downgraded Critical Findings

— None — (R&S critical on SUBJ-002 carried valid justification and was self-downgraded to high by the role in Phase 3 after convergence, not downgraded by the moderator).
