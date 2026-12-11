# Consensus Document — Documentation Redesign: Spec + Guide Model

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-27
session-id: sess-doc-redesign-spec-guide
analyzer_enabled: false

## Decision

**ADOPT WITH AMENDMENTS.** The Spec + Guide two-type documentation model is
adopted, replacing the 1:1 EN↔RU translation model. The proposal's four-changeset
migration plan (A→B→C→D) is **rejected as sequenced** and replaced by the amended
migration protocol and commit sequence below. Adoption is conditional on all
C-section amendments; execution requires operator step-(5) approval per AGENTS.md §2
through the Documentation Worker.

Final statuses: Architect — agree (conditional wording tweak, accepted);
RelSec — agree; HCD — agree; Ops — agree. No escalations sustained.

## Rationale (condensed)

- Diagnosis upheld unanimously: 1:1 translation drift is structural, not
  operational; RU suspension is a symptom. One document type cannot serve both
  AI-formal and human-narrative audiences.
- Language=audience coupling (spec=EN, guide=RU) accepted as coherent with the
  authority model, provided guides carry pinned `spec_refs` freshness anchors.
- Translation Project retirement accepted: gates lose no safety property once
  (i) guides are derivative-by-declaration (not parity-enforced) and (ii) an
  advisory staleness signal replaces parity checks.

## Amended Target Model (C-1 … C-10)

**C-1. Two-type model.** Spec (`docs/spec/`, EN, source of truth, strict SemVer
per content-rules §7.5) and Guide (`docs/guide/`, RU, derivative, relaxed
versioning: patch=edit, minor=new scenarios, no major). Each document is
`index.md` inside `<id>/`; multi-file spec exceptions preserved. Landing
`index.md` for each tree.

**C-2. Manifest schema.** Single `docs-manifest.yaml`; mandatory `type:
spec|guide`; remove `has_translation`, `no_auto_translation`; language determined
by tree (not frontmatter); `spec_refs` (array of `{id, version}` pinned pairs) on
guide docs; `abstraction` remains spec-only. `gen_manifest.py` must reject
duplicate `(type, id)` tuples at generation time (hard error); duplicate ids
across trees permitted only as explicit spec-guide pairs. No separate
`namespace`/`display_type` fields — one `type:` field serves machine uniqueness
and human labeling.

**C-3. Versioning regimes.** `classify_bump.py`: spec docs keep strict
classification and the escalation-rate gate unchanged; guide docs are exempt from
automatic bump classification — operator assigns guide version manually (skip
result with note). New §7.8 "Versioning Regimes" in documentation-rules.

**C-4. Cross-reference resolver.** Resolver scopes by `type:` — guide→spec and
guide→guide resolved via manifest lookup on the respective subtree; spec→guide
avoided (single prose-pointer exception). Prose contracts (SKILL.md,
tools/README.md) updated atomically with implementation (AGENTS.md §1.7
prose-contract sync).

**C-5. Staleness signal.** Advisory `check_all.py` finding when a guide's pinned
`spec_refs[].version` is older than the referenced spec's current version
(`stale_warning`, non-gating, exit-code semantics unchanged). Reader-facing
banner rendering is post-MVP, out of Documenter scope.

**C-6. Glossary.** Stays a spec doc at `docs/spec/glossary/`; entries keep
`**Term** (RU equivalent) — definition` grammar; RU equivalents are the sole
terminology source for guides. Manual RU accuracy review tracked as a WIP task
(no pipeline post-retirement).

**C-7. Translation machinery retirement.** Archive-not-delete:
`tools/check_drift.py`, `translation_status.py`, `sync_translator.sh` and their
dead tests → `tools/archive/` (tools/archive/ created in the cleanup commit);
`defaults/translation.lock` → `defaults/archive/`; `docs/spec/translation-project/`
(incl. contract.md) → spec archive; translation provenance
(`documenter/artifacts/translation/`) remains git-tracked, disposition noted in
the migration summary. SKILL.md loses create_ru workflow, `has_translation`
handling, Translation Project invocation; dispatch-table rows removed atomically
with tool archival.

**C-8. Migration Protocol (new normative section in documentation-rules).**
Combined wording (Architect principle + RelSec protocol), final form:

> *Atomicity principle.* When migrating document layout, declaration and
> implementation must occur atomically: at the moment of commit N+1, the
> filesystem must match what commit N declared.
> *Protocol.* When a single-commit migration is impractical (diff beyond the
> reviewability bound ≈1500 lines), a structural migration SHALL execute as a
> sequence of commits, each satisfying the atomicity principle above, within a
> single operator session under a frozen window: no council sessions may start
> between migration commits. Before each commit: `check_all.py` with zero
> critical findings, `gen_manifest.py` non-empty output, engine sync clean. On
> any failure: abort remaining commits, `git revert` to pre-migration HEAD; no
> retry within the same window. Window closed by a marker commit titled
> `[migration] COMPLETE`.

**C-9. Migration sequence for THIS migration** (sequence-variant under C-8,
inside one operator session):
- **M1 (norms+tools, dual-aware):** documentation-rules (new §2 Layout, §3
  Language Policy, §7.8, Migration Protocol; RU workflow §3.2–3.3 removed),
  documenter-service (Translation Project/RU-sync/Phase-4 removed), AGENTS.md
  (`docs/en/`→`docs/spec/` refs), gen_manifest (type field, dual-root walk —
  default scan unchanged through M1, `(type,id)` uniqueness, non-empty guard,
  strict schema checks behind opt-in flag), check_all (drop EN↔RU parity,
  type-scoped resolver, staleness advisory), classify_bump (guide exemption),
  SKILL.md, tests.
- **M2 (structure+bridge+cleanup):** `git mv docs/en docs/spec`; `git mv docs/ru
  docs/archive/ru-legacy` (no date stamp; README provenance note added);
  manifest regen; bridge `docs/guide/index.md` + `docs/guide/getting-started/`
  stub (`status: draft`) — same commit as ru archival (HCD condition); archive
  translation-project docs, translation.lock, drift tools+tests, provenance
  disposition. (M2 may be split into two commits if diff exceeds the
  reviewability bound; window rule applies.)
- **M3 (guides):** session-scenarios, architecture-principles, operator-workflow,
  troubleshooting; Quick Reference guide deferred as post-migration minor bump.
- **Insertion point:** before v2 switch-over; no freeze tag active during the
  window (Ops constraint).

**C-10. Bridge stub minimum content** (HCD contract, enforced by review at M2):
purpose statement (what/why/timeline), navigation table with `[COMING]` markers,
pointer to `docs/spec/` and to glossary for RU readers, `status: draft`
frontmatter; guide/index crosswalk spec→guide ids deferred to M3.

## Subjects — Outcomes

| Subject | Outcome |
|---|---|
| SUBJ-001 two-tree layout | Agreed (C-1), with uniqueness guard C-2 |
| SUBJ-002 orthogonality/authority | Agreed, conditioned on C-5 freshness signal |
| SUBJ-003 manifest schema | Agreed (C-2); namespace/display_type fields rejected |
| SUBJ-004 translation retirement | Agreed (C-7), archive-not-delete |
| SUBJ-005 cross-ref model | Agreed (C-4), type-scoped resolver |
| SUBJ-006 bilingual glossary | Agreed (C-6); RU-review SLA = WIP task |
| SUBJ-007 migration | Original A→B→C→D rejected; C-8/C-9 adopted |
| SUBJ-008 two versioning regimes | Agreed (C-3), guide exempt from classify_bump |
| SUBJ-009 tooling/AGENTS.md | Agreed, prose-contract sync atomic (C-4, C-7, C-9) |

## Reservations

- **Architect**: Migration Protocol mechanics in normative rules trade doctrinal
  purity (invariant vs mechanics) for pragmatic safety; accepted. Wording tweak
  "SHALL execute as a sequence…" adopted.
- **Ops**: (1) dual-root walk needs defensive handling when a root lacks
  index.md; (2) escalation-rate gate now covers specs only — guide-version
  drift blind spot tracked as follow-up.
- **HCD**: conditions in C-10 are acceptance criteria for M2; if M3 slips beyond
  one development cycle, stub visibility (`status: draft` in advisory output)
  must be verified.
- **RelSec**: advisory "no retry within window" is binding on the operator
  executing the migration, though enforcement remains commit-audit + revert.

## Open Questions (non-blocking, tracked)

1. RU glossary-equivalent accuracy review — human SLA, WIP task (no pipeline).
2. `spec_refs` initial pinned values set at guide write time (M3).
3. External/CI consumers of `docs/en/` paths — inventory before M1 (expected
   none; internal workspace only).
4. Whether stale-guide warnings ever exceed advisory (post-MVP review).

## Action Items

- scope: task — execute M1→M2→M3 under the C-8 window after operator approval
  (Documentation Worker; each commit gets its own step-(5) approval or one
  bundled card naming the migration).
- scope: task — WIP entries for: M1/M2/M3 decomposition, glossary RU-review SLA,
  guide-version drift follow-up.
- scope: project — revisit staleness-signal strength (advisory→manifest-level)
  after first guide corpus matures.

## Downgraded Findings

None. All critical findings retained (id-collision, norm-physics gap, coverage
gap, routing break) and are closed by C-2, C-8/C-9, C-9/C-10, C-9 respectively.
