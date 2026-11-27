# Tier 2+ Approval Workflow — Legacy (SUPERSEDED)

id: documenter-service-tier2-workflow
Version: 0.1.0
Status: archive
Abstraction: protocol
allow_non_index_paths: true
references: [operator-ingress]
changelog-path: CHANGELOGS/documenter-service.changes.md

---

> SUPERSEDED — tombstone only. This document archives the operator-side Tier 2+ approval and gate-override workflow extracted from `docs/en/operator-ingress/index.md` v1.3.2 (consensus `sess-operator-ingress-reconciliation`, 2026-11-25). The Tier 2+ machinery it describes (the Documenter service, the ADR-013 dual interlock, the policy overlay and the `documenter/.operator_ingress_ready` sentinel) was **deleted on 2026-11-19** by consensus `sess-documenter-concept-revision`. Nothing here is executable, activatable, or current authority; see `docs/en/archive/documenter-service/index.md` for archive rules.

## Extracted Scope

Extracted verbatim from the live Operator Ingress specification (v1.3.2) sections: the `documenter.*` verb rows of both verb tables, the Documenter Integration section, the sentinel/overlay security bullet, the corpus-wide audit event path, and the Deferred section's Tier 2+ gating assertions.

## `documenter.*` Verb Registry (historical)

These verbs were served by the Documenter service behind the stdio transport and were removed with it on 2026-11-19. They are **not** MCP tools; no adapter exposes them.

| Verb | Operator | Agent | Service | Owner |
|------|----------|-------|---------|-------|
| `documenter.audit` | allow | allow (read-only) | allow (read-only) | `archive/documenter-service/mvp-contract.md` §4 — DORMANT (ADR-013) |
| `documenter.delegate` | allow (Tier 0–1 preview) | deny | deny | `archive/documenter-service/mvp-contract.md` §4 — DORMANT (ADR-013) |
| `documenter.approve` | allow (Tier 2+, implemented; policy-gated) | deny | deny | `archive/documenter-service/mvp-contract.md` §4 — DORMANT (ADR-013) |
| `documenter.override_gate` | allow + reason | deny | deny | `archive/documenter-service/mvp-contract.md` §4 — DORMANT (ADR-013) |

| Tool | Purpose (historical) |
|------|---------|
| `documenter.audit` | Run a read-only compliance scan; `pre_check=true` returns a gate verdict |
| `documenter.delegate` | Validate a change and return a diff preview; no writes at Tier 0–1 |
| `documenter.approve` | Out-of-band approval for Tier 2+ (implemented; policy-gated — see `archive/documenter-service/approval-surface.md`) |
| `documenter.override_gate` | Override a pre-check or audit-gate failure with a recorded reason and authenticated `operator_id`; emits `documenter.override_gate` event in the canonical envelope |

**Stub-swap record (historical).** Of the six deferred-tool envelopes drafted at implementation Step 2, five were superseded by real authenticated handlers in the MVP transport: `documenter.delegate`, `documenter.approve`, `council.resolve_escalation`, `council.override_precheck`, and `documenter.override_gate`. Their drafted CONFIG.001 texts remained the localization source for the withdrawn drafts.

## Documenter Integration (historical)

The operator-side Tier 2+ approval and gate-override workflow was specified in `archive/documenter-service/approval-surface.md`; the canonical approval contract and `documenter.*` event schemas are in `archive/documenter-service/mvp-contract.md` §4. The Tier 2+ write branch was implemented and dormant behind the ADR-013 dual interlock. With the 2026-11-19 revision this machinery no longer exists; there is no activation path.

## Sentinel and Policy Overlay (historical)

`documenter/.operator_ingress_ready` was a code consequence of a successful READY handshake; activation was exclusively a policy-file state act (ADR-016). Sentinel presence granted nothing. Under the overlay mechanism, policy readiness was determined by the overlay file's content (scope, `active_tier`, `briefing_ref`) merged into the effective policy at read-time while the sentinel remained the second interlock condition (ADR-013/ADR-016); the base policy file stayed at Tier 1 baseline. The Tier 2+ write branch was unreachable from the surface (ADR-013 dual interlock). `documenter.delegate` was preview-only; `documenter.override_gate` recorded the override event without invoking the Documenter port.

## Corpus-Wide Audit Event Path (historical)

Under the deleted Documenter service, `session_id = null` denoted a corpus-wide Documenter audit and events were appended to `documenter/corpus-audit/events.jsonl` under the same at-least-once delivery semantics as session events. No code in the current workspace produces this path.

## Tier 2+ Gating in the Deferred List (historical)

The live document's Deferred section formerly asserted: "Tier 2+ writes are not deferred but **gated**: the write branch is implemented and dormant behind the ADR-013 dual interlock, activatable by the operator out-of-session only." That state ended with the 2026-11-19 revision (consensus `sess-documenter-concept-revision`): the Documenter service was deleted; there is no dormant write branch, no dual interlock, and no activation path.
