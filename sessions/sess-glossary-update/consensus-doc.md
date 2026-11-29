# Consensus Document — Glossary Update (WIP plan item 8)

## Provenance

- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** `ab9ae1f` (v0.6.1 fallback; `check_engine_sync.py`: OK)
- **status:** completed — awaiting operator step-5 Approve
- **date:** 2026-11-25
- **session-number:** sess-glossary-update
- **rounds:** Phase 1–3 (full review, 4 roles) → discussion round; final statuses A `agree`, R&S `agree`, HCD `agree`, Ops `agree`. Outcome: **consensus**. No escalations.

## Decision

Glossary v0.24.0 has five controlled-terminology gaps to close and four candidate classes to reject. Add **five new entries** — Capability Lifecycle, Pre-Phase 0, OP-1, OP-2, OP-3 — in the §4.2 grammar `**English** (Русский) — definition`. Exclude the SessionManifest wire fields (`excluded_core_roles`, `operator_approval`, `core_locked`) and the SUBJ-005 candidates (Protocol Defaults, Scenario Catalog, session economy). Refresh the stale alignment footer (mechanical). Glossary bumps minor 0.24.0 → 0.25.0 (structural additions); RU mirror synced in the same changeset per §3.3.

## Rationale

- §8 rule 3 (all domain terms exist in glossary) fires on terms cited by name across ≥2 docs whose meaning an operator must interpret: Capability Lifecycle (service-agent maturity notes the operator reads), Pre-Phase 0 (the operator's own approval gate, defined only inside other entries), OP-1/2/3 (normative governance shorthand used in previews and the approval circuit).
- Wire fields are schema identifiers, not operator vocabulary: they reach the operator only through Operator Ingress rendering (frozen-enumeration convention: display strings localized, wire values never stored). A glossary entry with a parenthesized RU equivalent would be actively harmful — `enforce_glossary` verbatim substitution could inject Cyrillic into JSON keys (VAL.001 on protected constructs). Mitigation lives in the translation pipeline (skip-patterns, consistent backticks), not the glossary.
- SUBJ-005 candidates fail the multi-use operator-facing threshold or duplicate existing anchors: Protocol Defaults duplicates the **Default** entry + self-describing § table; Scenario Catalog is subsumed by **Scenario** + protocol-core fallback clause; session economy is a single-file behavioral policy.
- Three separate OP entries follow the established glossary pattern (Information Gap / Irresolvable Conflict / Risk Threshold Breach are separate entries under Escalation): lookups are by specific abbreviation; separate entries isolate edit blast radius (single-commit invariant).

## Subject Outcomes

| Subject | Outcome | Impact |
|---------|---------|--------|
| SUBJ-001 Capability Lifecycle | Ratified 4/4 — add one-line pointer entry; statuses stay protocol-anchored (ratified, not reopened). RU: «Жизненный цикл возможностей» (plural, matches `docs/ru/protocol-core/index-RU.md` heading) | additive glossary |
| SUBJ-002 Pre-Phase 0 | Ratified 4/4 — add standalone entry; RU canonical «Префаза 0» (Architect dissent «Дофаза 0» recorded; RU mirror currently leaves the term untranslated, so this establishes the canon). Placement: Interaction Protocol section, after existing phase entries | additive glossary |
| SUBJ-003 wire fields | Ratified 4/4 — exclude all three. R&S conceded round-2: leakage path real only as a formatting defect (single bare occurrence: `execution-runtime/index.md` L40; R&S's other cited lines verified by moderator as already backticked), remediation = backticks + skip-patterns, NOT glossary entries | exclusion + mechanical fix |
| SUBJ-004 OP-1/OP-2/OP-3 | Ratified 4/4 — three separate entries, acronym-only bold form; RU «ОП-1/ОП-2/ОП-3» transliteration (proper-code convention; descriptive expansion in body per §4.2). Collective entry rejected (round-2 convergence: Ops reversed to separate). "Documenter approval circuit": N/A, prose only | additive glossary |
| SUBJ-005 | Ratified 4/4 — Protocol Defaults excluded (Ops+R&S conceded; **Default** entry suffices); Scenario Catalog excluded (R&S conceded; **Scenario** subsumes); session economy deferred/monitor | rejection |
| Mechanical | (M1) footer refresh: "Aligned … Glossary v0.20.0 … 2026-11-21" → post-bump version + date; (M2) wrap bare `excluded_core_roles` / `operator_approval` in backticks, `execution-runtime/index.md` L40 (EN+RU if mirrored) | mechanical |

## Proposed Entries (final text for changeset)

Under **Interaction Protocol** (after existing phase entries):

```markdown
**Pre-Phase 0** (Префаза 0) The operator-approved service-agent phase before Phase 1: CA-1 (Context Collector) gathers authoritative sources read-only, then CA-2 (Task Analyzer) selects and locks participant roles, producing the **Scenario Preview**. A deterministic pre-check validates role composition against the **Locked-Core Invariant**; failure falls back to full Core and escalates. Skipped entirely for Simple tasks (session economy). See also: `protocol-core/index.md`, §Pre-Phase 0.

**Capability Lifecycle** (Жизненный цикл возможностей) The progression model for protocol capabilities through stages `[draft]` (prompt-contract) → `[tried]` (≥3 consistent runs plus deterministic verification) → `[code]` (operator-approved deterministic implementation). Service agents carry one status per invoked capability; statuses are defined in `protocol-core/index.md`, §Capability Lifecycle.
```

Under **Tooling & Services** (Documenter cluster, after **Documenter** / **Documentation Worker**):

```markdown
**OP-1** (ОП-1) Instant operator approval: the operator may approve any documentation edit at any moment with a single conversational turn; no gates, tiers, or waiting. Defined in `documenter-service/index.md`, §Principles.

**OP-2** (ОП-2) Maximum simplicity: every retained mechanism must justify its existence; the default posture is deletion. No fixed numeric ceiling on tooling — the operator judges complexity at approval time. Defined in `documenter-service/index.md`, §Principles.

**OP-3** (ОП-3) Commit audit as primary error control: errors are handled after the fact — commits are audited against documentation rules (advisory, never blocking) and a bad commit is reverted with git. Defined in `documenter-service/index.md`, §Principles.
```

## Conflicts & Operator Decisions Required

— None. All five subjects converged to unanimous positions by end of Phase 3. Single recorded dissent (non-blocking): Architect preferred RU «Дофаза 0» for Pre-Phase 0; majority «Префаза 0» adopted.

## Reservations

| Role | Reservation | Subject |
|------|-------------|---------|
| R&S | Backtick-consistency must be enforced in source docs and wire identifiers documented as Translation Project skip-pattern tokens (changeset comment, not a glossary entry); re-evaluate SUBJ-003 if bare occurrences recur | SUBJ-003 |
| Architect | If a live translation pass ever shows glossary matching firing inside backticks, the defensive exclusion stands regardless | SUBJ-003 |
| HCD | OP collective-entry position withdrawn; if OP-4 emerges, revisit structure | SUBJ-004 |
| Ops | `session economy`: monitor usage; add if citations spread beyond protocol-core | SUBJ-005 |

## Action Items

| # | Action | Files |
|---|--------|-------|
| A1 | Add 5 entries (final text above), bump glossary 0.24.0→0.25.0 via Documentation Worker flow | docs/en/glossary/index.md |
| A2 | RU mirror sync (5 entries, Phase-4 gates: completeness, parity, EN-identity, glossary compliance) | docs/ru/glossary/index-RU.md |
| A3 | M1 footer refresh; changelog entry | glossary EN, CHANGELOGS/glossary.changes.md |
| A4 | M2 backticks at execution-runtime L40 | docs/en/execution-runtime/index.md (+RU if text present) |
| A5 | Regenerate manifest (`gen_manifest.py`), advisory `check_all.py`, glossary grammar pre-flight `check_drift.py --validate-glossary` | repo-wide |

## Escalation References

— None — (no `blocked-escalation` in any round).

## Downgraded Critical Findings

— None — (HCD round-1 `critical` on SUBJ-003 carried valid justification and was the *exclusion* decision itself; R&S `high` self-downgraded to concession in round 2 after the Cyrillic-substitution counter-argument — not moderator-downgraded).

## Moderator Corrections (transparency)

- R&S round-2 cited bare (unbackticked) occurrences at `protocol-core/index.md` L252 and `error-management.md` L107; moderator verification found both already backticked. The only bare occurrence in active docs is `execution-runtime/index.md` L40 (state-transition guard cell) — captured as M2.
