# Task Brief — Consistency Review of v2-Updated Documents

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-25

## Task

Check the documents updated in the last commits (protocol-core v0.7.0, service-contract v0.4.0 + error-management v0.4.0, scenario v0.3.0, project-reference v0.5.0-draft, glossary v0.23.0) for consistency with the updated concept project-concept v0.4.0 (Principles 5 "Code over instruction", 6 "Dynamic scenario formation"). Escalate contested semantic conflicts to the council.

## Context

- Repository root: /home/pn/projects/council-dev. Authoritative docs: docs/en/. Consensus history: sessions/sess-service-contract-review/consensus-doc.md (decisions D1–D11, SUBJ-001..009), sessions/sess-v2-dev-principles/.
- Mechanical defects found by the primary agent (already scheduled, NOT for debate): stale `locked_roles` in scenario §Constraints r.4; EN/RU version mismatch of project-reference; broken reference `session-complexity-threshold.md` (exists only in draft/); undefined `protocol.max_discussion_rounds` default.
- Governance constraints: AGENTS.md §1.5 (OP-1/OP-2/OP-3 — Documenter is a thin concept, no policy engine, audit is advisory never gating); fallback/ and .engine/ are frozen.

## Subject list

- SUBJ-001: Pre-phase ownership conflict. scenario/index.md L16 says scenarios "do not add preparatory pre-phases: Pre-Phase 0 is provided exclusively by the protocol via CA-1/CA-2", but its own Model Hierarchy table L28 says Scenario "declares roles, parameters, and pre-phases"; protocol-core L107/L139 says the Scenario artifact declares/includes "pre-phases" and "optionally defines pre-phases". Which is authoritative: are scenarios allowed to declare pre-phases at all, and who owns Pre-Phase 0?
- SUBJ-002: Missing Core role escalation reason. service-contract §InvalidFormat Policy, error-management §Blocking Event Remediation Map and golden fixture map "missing Core role" to escalation_reason = `risk-threshold-breach` (PROT.001), while that reason is defined (protocol-core, glossary) as a critical-risk safety veto raised by a role. protocol-core Outcome-to-Transition table says "Missing Core role ... routes to blocked-escalation with the appropriate reason, checked independently of this table". Is `risk-threshold-breach` the right reason for a configuration/manifest integrity failure, or does the reason set need a different mapping (e.g. information-gap, a new reason, or a non-escalation `failed` state)?
- SUBJ-003: Pre-check gate vs deleted Documenter + contradictory dispositions. error-management Pre-Check Gate spec-pins 5–8 and PROT.008 define `precheck.unavailable` as "Documenter unreachable": pin 6 says `precheck.unavailable` MUST precede phase-changed (i.e. continue), PROT.008 says "Block transition; request council.override_precheck", operator-ingress says timeout → auto-continue but unreachable → requires override. Documenter service was deleted (OP-2, AGENTS.md §1.5: audit engine check_all.py is advisory, never gating). What entity does the runtime pre-check gate actually audit now, and what is the single correct disposition on unavailability/failure?
- SUBJ-004: v0.x vestiges in frozen event enum. service-contract event_type enum still contains `notice.documenter_tier2_interlock` (Trust Tier model was deleted in v1.5), `documenter.override_gate` (SUBJ-007 of the service-contract review said: keep as one-line stub WITH an explanatory note — note absent), `notice.quick_review_disabled`; operator-ingress emits `notice.activation_active`/`notice.activation_invalid` (activation overlay = v0.x historical) and `precheck.running` which is not in the enum at all. Which event types stay, which are purged, and does the enum need `precheck.running`?
- SUBJ-005: Glossary coverage gap for Principle 6 concepts. protocol-core/service-agents introduce "Service Agent" (CA-1/CA-2), "scenario preview", "locked-core invariant", "Capability Lifecycle" statuses [draft]/[tried]/[code] as protocol-level vocabulary, but the glossary (v0.23.0) defines none of them; glossary has only Auxiliary Agent and Subagent, which are different concepts. Which terms are controlled (operator-facing) and which remain tooling-internal?

## Constraints

- Do not propose edits to fallback/, .engine/, draft/ (frozen).
- Respect OP-1/OP-2/OP-3 and the clean-break posture (no external consumers).
- Proposals must cite file+section. Output format per fallback engine: Summary Position / Key Findings [severity] (subject refs) / Recommendations / Open Questions / Status / Escalation Reason.
