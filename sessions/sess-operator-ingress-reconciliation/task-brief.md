# Task Brief — Operator Ingress Reconciliation (WIP Batch 1)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-25
session-id: sess-operator-ingress-reconciliation

## Session Goal

Produce an approved changeset plan reconciling `docs/en/operator-ingress/index.md`
(220 lines, mixes live MVP transport spec with dormant ADR-013 Tier 2+
`documenter.*` content): agree (1) exact extraction boundary of dormant content
into `docs/en/archive/documenter-service/tier2-workflow.md`, (2) the condensed
live-document structure ≤200 content lines (§7.3), (3) the consolidated verb
table (Verb | Caller Scope | Owner | Status), (4) id/archive-arrangement of the
extracted file, (5) scope of the RU mirror sync (EN 1.3.2 / RU 1.3.1 gap).
No edits are made in this session — output is a changeset for operator approval.

## Focus Areas

- Which sections/lines of `docs/en/operator-ingress/index.md` are dormant
  (ADR-013 superseded: tier table, dual interlock, sentinel, approval/gate
  override semantics) vs live MVP (transport, authn, council.* verbs,
  pre_check gate, escalation, notices, events, errors).
- Cross-references INTO the live doc that name dormant content (L34,
  §Security bullets, verb-table rows, L97-98, L196-198, L210, L217-218) — what
  must be rewritten after extraction so no live text instructs agents to load
  superseded contracts as actionable.
- Shape of the single verb table: `documenter.*` rows currently duplicated
  (L54-65 permission table vs L87-98 tool table); target one registry with
  columns Verb | Caller Scope | Owner | Status.
- Destination doc: `archive/documenter-service/tier2-workflow.md` — own
  `id:` (`documenter-service-tier2-workflow`) vs multi-doc arrangement;
  frontmatter conventions per existing archive docs
  (`allow_non_index_paths: true`, `Status: archive`).
- RU mirror (`docs/ru/operator-ingress/index-RU.md`, 1.3.1): same-batch
  retranslation after EN lands, or follow-up translation-session item.
- §7.3 compliance counting: metadata lines excluded; what must be condensed
  if extraction alone is insufficient.

## Questionnaire per Role

**Architect:**
- Q1: Does the proposed extraction boundary preserve a coherent live scope
  (single transport/escalation contract) without orphaning live sections?
- Q2: Is `archive/documenter-service/tier2-workflow.md` the right home given
  the archive's tombstone rules (index.md rules 1-3), and what frontmatter/id
  should it carry?

**Reliability & Security Specialist:**
- Q1: After extraction, can any agent still load dormant Tier 2+ contracts as
  live instructions via remaining cross-refs (the actionability-misattribution
  failure mode from sess-document-state-check)?
- Q2: Does consolidating verb tables lose any permission-relevant information
  (deny/deferred distinctions, KD-1, stub-swap record)?

**Human-Centric Designer:**
- Q1: Is the condensed live doc still readable as one transport contract —
  where will operators look for approval workflow pointers?
- Q2: Are `<!-- STATUS: -->` / `<!-- DORMANT: -->` comment directives the
  right machine-readable markers post-extraction?

**Operations Engineer:**
- Q1: Does the changeset keep audit (`check_all.py`) clean — no broken refs,
  manifest refresh (`gen_manifest.py`), changelog entries per §7.6?
- Q2: Same-batch RU sync or separate item (translator dependency), and what
  version bump (minor per §7.5) for EN doc?

## Output Limits
- Maximum findings per role: 6
- Maximum recommendations per role: 4
- Maximum open questions per role: 3
- Total output: ~150 lines per role.

## Subject List
- SUBJ-001: extraction boundary — which content moves to tier2-workflow.md
- SUBJ-002: condensed live structure and §7.3 compliance
- SUBJ-003: consolidated verb table (Verb | Caller Scope | Owner | Status)
- SUBJ-004: destination doc placement and id/frontmatter
- SUBJ-005: RU mirror sync strategy (1.3.1 gap)
- SUBJ-006: versioning, changelog, manifest and audit mechanics of the changeset

## Additional Context / Constraints

- Authority: consensus `sess-document-state-check` (2026-11-25) decided
  extract → `archive/documenter-service/tier2-workflow.md`; WIP Batch 1
  wording is the requirement (id decision at execution; §7.3 ≤200 content
  lines; single verb table; `<!-- DORMANT: rationale -->` comment directives,
  no frontmatter schema change; then RU mirror sync).
- The Documenter service was deleted 2026-11-19 (consensus
  `sess-documenter-concept-revision`); `documenter.*` MCP tools do not exist.
  Live text that describes them as "implemented and dormant behind the
  ADR-013 dual interlock" describes deleted machinery and is itself a defect.
- The live MVP stdio implementation (p3) reportedly exists per STATUS
  comments; whether it still compiles is out of scope (docs reconciliation).
- Archive rules (`docs/en/archive/documenter-service/index.md`): SUPERSEDED
  tombstone, no execution, no deletion; new file must fit those rules and be
  listed in that index's Contents line.
- English authoritative first; RU is derivative (§3 language policy).
- All writes go through Documentation Worker after operator step-(5) approval;
  this session only produces the consensus/changeset proposal.
