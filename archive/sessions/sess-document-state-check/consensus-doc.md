# Consensus Document — Document State Check and Planning of Further Edits

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session-id: sess-document-state-check
date: 2026-11-25
status: conditionally-resolved

## Decision and Rationale

The corpus was assessed via the deterministic baseline (`check_all.py`,
manifest `--check`, targeted greps) and reviewed by all four Core roles over
two rounds. Agreed state classification and edit plan:

1. **operator-ingress (SUBJ-003) — dominant defect, agreed fix.** The
   document (220 lines) mixes live MVP transport spec with dormant ADR-013
   Tier 2+ `documenter.*` content whose canonical owners are archived
   (service deleted 2026-11-19). All roles converge on the failure mode:
   *actionability misattribution* — agents following cross-refs load
   superseded contracts as live instructions. Agreed remedy: extract dormant
   content to `archive/documenter-service/tier2-workflow.md` (destination
   chosen over `archive/operator-ingress/` — the content is Documenter
   approval/gate-override logic, the existing archive subtree owns that
   history); condense the live document to ≤200 content lines
   (documentation-rules §7.3); consolidate the duplicated verb tables into a
   single source of truth (Verb | Caller Scope | Owner | Status).

2. **Broken manifest cross-ref (SUBJ-004).** `execution-runtime` manifest
   entry references `operator-surface` (manifest L162), which resolves to
   nothing (renamed to `operator-ingress`). Genuine defect, independent of
   implementation-file exemption; fix in manifest via owner document's
   references array.

3. **Baseline audit noise (SUBJ-004).** The 4 HIGH `fallback/index.md`
   missing-reference findings are permanent noise: the target is a frozen
   implementation file outside `docs/` by design. Agreed: tooling fix in
   `check_all.py` rule-4 — references resolving through `_impl_files()` are
   capped at LOW `exempt-reference`; real broken links remain visible.
   Vendor patch drift (`translate.sh`, unrecorded) upgraded to HIGH by
   convergence (R&S+Ops): no rollback audit trail; record immediately with
   `tools/record_vendor_patch.py`.

4. **Stale prose-contract WIP task (SUBJ-005).** `check_drift.py` DOES
   implement `--validate-glossary` (L771); the round-1 brief's contrary data
   point and the standing WIP task «check_drift --validate-glossary flag
   missing» are stale. Close the task as resolved/obsolete. Related:
   `check_parity.py` is listed in AGENTS.md §1.7 but absent from `tools/` —
   prose-contract violation to fix (remove listing or build tool; root cause
   per git history in a follow-up).

5. **Metadata hygiene (SUBJ-001/005).** Normalize `project-reference`
   `Version: 0.5.1-draft` → `0.5.1` (lifecycle belongs in Status only).
   Missing `Last Modified` is expected behavior (rules deprecate the field;
   engine docs are generated) — closed, no action. RU parity gap
   operator-ingress EN 1.3.2 / RU 1.3.1 added to the plan.

6. **WIP plan shape (SUBJ-002).** Compromise (HCD granularity + Ops batching):
   top-level WIP items are doc-group approval batches; each carries a
   numbered checklist of independently pluggable sub-items, per AGENTS.md
   §1.9 permitted content.

## Subjects with outcomes

- SUBJ-001: agreed — state classification adopted (aligned / pending /
  dormant / defect); version normalization and frontmatter items enter plan.
- SUBJ-002: agreed — batched plan with enumerated sub-items (§6 above).
- SUBJ-003: agreed — extract-to-archive + condense + verb-table
  consolidation; highest priority.
- SUBJ-004: agreed — exempt-impl-file rule fix, manifest cross-ref fix,
  vendor patch recording, RU parity entry.
- SUBJ-005: conditionally agreed — exit-code formatting fix (LOW), stale WIP
  closure, `id:` frontmatter left to operator decision (see Open Questions).

## Role reservations tied to subjects

- **Architect** (status: concerns): rates the size breach HIGH, not CRITICAL
  — marginal excess (~9 content lines), curable by Condense without split;
  nonetheless endorses dormant extraction. Prefers section-scoped machine-
  readable markers (`<!-- DORMANT: rationale -->` comment directives,
  already parsed) over any new frontmatter schema.
- **R&S**: wanted frontmatter-level dormant markers; superseded by the
  Architect/HCD compromise (comment directives; no schema change). Wants
  check_all.py crash codes separated from severity codes (exit 3/4) —
  deferred as low urgency given advisory-only status.
- **HCD**: withdrew `lifecycle:` frontmatter proposal; downgraded
  Last Modified to low (expected absence).

## Open Questions

1. `id:` frontmatter field: authoritative required field or drift? Which
   two docs are canonical? → operator decision required before the metadata
   batch runs.
2. Extracted `tier2-workflow.md`: own `id` or live under the
   `documenter-service` archive multi-doc arrangement → decided at execution
   session by Documenter Worker with operator approval.
3. RU parity work: same batch as operator-ingress split or separate batch
   (translator dependency) → operator preference.

## Action items (land as WIP.md plan; see proposed changeset)

1. Record vendor patch (`record_vendor_patch.py`) — tooling, immediate.
2. Batch: operator-ingress reconciliation (extract dormant →
   archive/documenter-service/tier2-workflow.md; condense ≤200; single verb
   table; then RU sync 1.3.1→matching).
3. Batch: cross-ref and audit-hygiene (manifest `operator-surface` →
   `operator-ingress`; check_all.py rule-4 `_impl_files()` LOW cap;
   check_drift.py usage line `ERROR:` prefix).
4. Batch: metadata normalization (project-reference Version strip;
   `id:` field policy after operator decision).
5. WIP cleanup: close stale «check_drift --validate-glossary» task;
   reconcile AGENTS.md §1.7 vs `check_parity.py` absence.

## References to escalations

None. No role escalated; one conditional disagreement (size severity)
resolved in round 2 by Architect's self-downgrade.

## Critical findings downgraded for invalid justification (transparency)

- Architect R1 CRITICAL (§7.3 breach) → HIGH after verification (marginal
  overflow; failure mode cognitive, not silent).
- R&S R1 HIGH «check_drift exit 0 on usage» → withdrawn (measurement was a
  pipe artifact; actual exit 2).
- R&S R1 MEDIUM fallback-refs finding → withdrawn (Ops' exemption design).
- HCD R1 `lifecycle:` frontmatter proposal → withdrawn after Architect's
  schema-conflation argument.
