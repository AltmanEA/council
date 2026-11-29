# Consensus Document — Planned Architecture Alignment with project-concept v0.4.0

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session: sess-planned-architecture-alignment
date: 2026-11-25
WIP item: 9 (Bring docs in line with project-concept v0.4.0 — planned-architecture)

## Decision and Rationale

`docs/en/planned-architecture/` (index v0.6.0, layer-1 v0.2.4, layer-2 v0.5.0, decisions)
is structurally coherent with project-concept v0.4.0 but contains three defect classes
found unanimously by all four roles: (a) "live-falsehood" prose asserting deleted
pre-2026-11-19 components as current architecture; (b) ScenarioLoader vocabulary
contradicting **Dynamic scenario formation**; (c) absence of Service Agents and the
capability-maturity link. Remedy follows **Maximum simplicity**: minimal corrective
edits to live prose, annotation (not rewrite) of ADR history, single cross-reference
sentences. No new components, modules, tiers, or services are created.

## Subject Outcomes

### SUBJ-001 — ScenarioLoader / catalog tension — AGREED (high)
- Replace layer-1.md §ScenarioLoader body (line 74):
  > Receives the scenario configuration produced by Pre-Phase 0 service agents (CA-2).
  > Validates that activated roles exist in the `protocol-core` registry before passing
  > to RoleAgentFactory. Falls back to tier-based defaults (Core set) when no CA-2
  > output is available. Scenario matching is a Layer 1 concern; Layer 2 only passes
  > the task and scenario identifier.
- Also update the Internal Modules table row `scenario/`: "scenario validation" stays;
  dependency "Layer 0 catalog types" → "Layer 0 validation types" (no catalog exists in
  layer-0.md — verified).
- index.md diagram line: `ScenarioLoader` → `ScenarioLoader (CA-2 input)`.
- index.md §Enhancements: "ScenarioLoader catalog" deferred item retained as history of
  a deferred option; no edit (future-tense deferral, not a live falsehood).

### SUBJ-002 — Capability Lifecycle / Code over instruction link — AGREED (medium)
- One sentence in index.md after the diagram block, before Layer Summary:
  > Every architectural element carries a maturity marker (`[draft]` / `[tried]` /
  > `[code]`) per `protocol-core` §Capability Lifecycle; the **Code over instruction**
  > principle governs conversion from prompt-contract to deterministic code.
- Rejected: duplicating the link into layer files (Maximum simplicity; project-reference
  remains the concept-level linking surface, this is the structural-level one).

### SUBJ-003 — Stale Documenter-era vocabulary — AGREED with reservations (critical)
Critical (R&S, upheld): live prose asserts non-existent endpoints; failure mode — an
implementer or agent invokes `documenter.*` MCP tools or a "Layer 1 execution port"
that do not exist, producing silent failure or hallucinated workarounds.

Corrections (live-falsehood prose — must change):
1. index.md Supporting Services table, Documenter row →
   `Documenter | Documentation audit and delegated writes via the Documentation Worker
   skill | Invoked by the primary agent through the skill; audit engine `tools/check_all.py`
   is read-only and advisory; no MCP interface`
   (Converged from R&S minimal + HCD approval-flow variant; keeps delegated-writes
   role, removes phantom Layer 2/Operator Ingress invocation and Layer 1 port.)
2. layer-2.md §Transport (lines 18–20): remove `audit`/`delegate` enumeration →
   > The Operator Ingress exposes MCP tools through which the operator interacts with
   > the Council runtime. Each tool validates input, authenticates the caller, and
   > calls Layer 1. No tool calls Layer 0 directly. Tool names and capabilities
   > reflect current MCP registrations; see workspace configuration.
3. layer-2.md §Supporting Services (line 79): remove "LLM-backed writes use a Layer 1
   execution port"; state Documenter is the Documentation Worker skill plus
   deterministic tools, spec `../documenter-service/index.md`.
4. layer-1.md §Auxiliary Agents: fix "first instance" chronology (Documentation Worker
   is a harness skill, not an instantiated Layer 1 worker) — fold into the same
   paragraph as the SUBJ-004 note.

History (annotation, not rewrite) — decisions/index.md, block after the ADR table
intro (line 17 area):
> **Supersession note:** ADR-011 through ADR-020 concern the pre-2026-11-19 Documenter
> machinery (trust tiers, documenter_policy.yml, Tier 2+ dual interlock, sentinel,
> documenter_service package, activation overlay, pre_check gate). That machinery was
> deleted in the 2026-11-19 reconstruction (consensus `sess-documenter-concept-revision`);
> these rows are preserved as historical record only and are not current architecture.
> Normative pointers into `archive/documenter-service/` refer to archived history.

### SUBJ-004 — Service Agents vs Auxiliary Agents — AGREED (medium)
- Rejected (HCD, supported by Architect): new `service_agents/` module row — Service
  Agents are Pre-Phase 0, outside Layer 1's phase pipeline; a module row would create
  a false boundary (**Maximum simplicity**).
- Adopted: note appended to layer-1.md §Auxiliary Agents:
  > Note: Service Agents (CA-1, CA-2) operate at Pre-Phase 0, outside the Layer 1
  > phase execution pipeline. They produce the **Scenario Preview** artifact that
  > Layer 1 receives as validated input; they are distinct from Auxiliary Agents.
  > See `protocol-core` §Service Agents.
- council-distribution.md: no edit (R&S downgraded sub-finding to low; Ops withdrew
  after consensus that CA artifacts are session-local ephemera correctly omitted from
  the Core/Templates classification).

### SUBJ-005 — Operational Modes wording — AGREED (low; Ops escalation withdrawn)
- Rationale: future-tense expectation-setting inconsistent with AGENTS.md §1.8
  switch-over procedure; cognitive, not operational risk. All roles converged on the
  Ops-anchored replacement:
  > The code-based Moderator, once implemented through the seven-step switch-over
  > procedure (AGENTS.md §1.8), will replace fallback as the default mode. Fallback is
  > frozen and remains the working mode for development until then.
  (Name-only citation of the switch-over procedure; no acronym citations.)

## Reservations

- HCD: the Supporting Services row wording should stay within §7.7 name-only citation
  norms — satisfied (no OP-* acronyms used in any accepted text).
- Ops (withdrawn escalation, recorded): if the switch-over procedure is never executed,
  the future-tense sentence should be revisited — tracked here as a reservation.
- Architect: ADR range numbering ("ADR-011 through ADR-020") must be revisited if new
  ADRs are added — noted.

## Open Questions

- None blocking. RU mirror sync of touched files (`planned-architecture/*`,
  `operator-ingress/index.md`) handled by Documentation Worker translation workflow
  (documentation-rules §3.3); full document-state check is WIP item 10.

## Action Items (Documentation Worker changeset, pending operator step-5 Approve)

1. index.md: Supporting Services Documenter row (SUBJ-003.1); diagram `ScenarioLoader
   (CA-2 input)`; Capability Lifecycle sentence (SUBJ-002); Operational Modes sentence
   (SUBJ-005). Version bump 0.6.0 → 0.6.1.
2. layer-1.md: §ScenarioLoader rewrite + module-table dependency wording (SUBJ-001);
   §Auxiliary Agents combined note (SUBJ-003.4 + SUBJ-004). Version bump 0.2.4 → 0.2.5.
3. layer-2.md: Transport paragraph (SUBJ-003.2); Supporting Services paragraph
   (SUBJ-003.3). Version bump 0.5.0 → 0.5.1.
4. decisions/index.md: supersession note block (SUBJ-003 history). Version bump
   0.6.0 → 0.6.1.
5. operator-ingress/index.md: cross-reference line 216 "trust tiers" → "Documenter
   operating model (post-2026-11-19 thin approval loop)" (mechanical, Architect).
   Version bump 1.3.1 → 1.3.2.
6. RU mirrors of touched files via translation workflow (may lag to WIP item 10 check).

## Deferred to WIP item 10 (document state check)

- Full reconciliation of `docs/en/operator-ingress/index.md` (mixed live/dormant
  status: pre_check gate, documenter.* verbs, sentinel prose) — all four roles
  confirmed out of scope here (high severity, wrong scope).
- Whole-corpus document state check and further edit planning.

## Escalations Resolved En Route

- Ops initial `blocked-escalation` (risk-threshold-breach) on SUBJ-005 withdrawn in
  the discussion round after a concrete replacement sentence was agreed.

## Critical Findings Downgraded for Invalid Justification

- None. The single critical finding (R&S, SUBJ-003) carried a concrete failure-mode
  justification and was upheld.

## Consensus Status

Conditionally resolved: all four roles `concerns`, no blocks; disagreements
(annotation sufficiency, SUBJ-005 classification, Service-Agent module row) resolved
via discussion round.
