# Consensus Document — Principle Identifiers (name-only notation, both families removed)

## Provenance

- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** `ab9ae1f` (v0.6.1 fallback; `check_engine_sync.py`: OK)
- **status:** completed — awaiting operator step-5 Approve
- **date:** 2026-11-25
- **session-number:** sess-principle-identifiers
- **rounds:** Phase 2 (4 roles) → Round 1 (hybrid convergence) → **Round 2 (operator decision supersedes: name-only, both families removed)**. Final: HCD `agree`, Ops `agree (adapted)`, R&S `agree` with recorded dissent + mitigation accepted, Architect `concerns` (dissent recorded). Outcome: **consensus under operator authority (OP-1)**; dissent recorded per protocol.

## Operator directive (authoritative, supersedes Round-1 consensus)

Abbreviations are inconvenient for the human operator. **Remove both identifier families — CP-\* (never minted) and OP-\* — adopt name-only notation everywhere. D-a: positional tokens prohibited outright, including decorative parenthetical numbers.**

## Decision

1. **Uniform citation rule (SUBJ-002/006):** one normative line in `documentation-rules` §7: principles are cited by their **canonical bold name** from the governing document; **acronyms, positional numbers, and decorative parenthetical numbers are prohibited** in `docs/`, `draft/`, `WIP.md`, and new session briefs.
2. **Core Principles 1–6** (`project-concept` §Core Principles): cited by bold name (**Code over instruction**, **Dynamic scenario formation**, …). No CP-* aliases, no heading tags. RU cites RU canon verbatim («Код вместо инструкции», «Динамическое формирование сценария» — fixes the live «Код над инструкцией» paraphrase divergence).
3. **OP-1/OP-2/OP-3 → bold names** (`documenter-service/index.md` L19–21): **Instant operator approval**, **Maximum simplicity**, **Commit audit as primary error control**. No renaming (HCD: smoothing deferred under OP-2). RU forms: «Мгновенное утверждение оператором», «Максимальная простота», «Аудит коммитов как основной контроль ошибок» (RU mirror L19–21 verbatim; HCD's «Немедленное одобрение оператора» noted as alternative — RU mirror canon wins, §2.7 authority).
4. **History stays as-is:** `docs/en/archive/`, `sessions/*`, `CHANGELOGS/` past entries, `.engine/` keep original acronym/positional notation as observational records. Countermeasure against dual-state confusion (R&S): one preamble note in `documenter-service/index.md`: "Principles were historically abbreviated OP-1/OP-2/OP-3; archives and session records retain original nomenclature."
5. **Remediation of live artifacts** (SUBJ-003/005): positional OP-citations and principle citations rewritten to name form — see Action items.

## Dissent & accepted risks (recorded per protocol)

- **Architect / R&S dissent:** OP-* had no positional defect (meaning-bound, 3 constants, ~50 live citations); removal trades deterministic capture (`\bOP-\d\b` predicate, glossary rule-3 match) for ergonomics. Accepted under OP-1. Mitigations: glossary registration of all 9 names with context clauses; enforcement via AI-reserved rule-3 semantic checking; soak grep for regression.
- **Ops (accepted):** enforcement gap is real — "Maximum simplicity" collides with generic prose; multi-word matching has unacceptable FP rate. Name-citation compliance becomes review-time, not tool-time. Revisit machine alias (non-author-facing glossary field) after ≥5 real edits of soak — separate session, OP-2.
- **HCD:** line-width growth in dense contexts (tables, changelogs, Approval Cards) accepted as price; no symbol substitutes.

## Subject outcomes

| Subject | Outcome |
|---|---|
| SUBJ-001 canonical scheme | **Superseded by operator directive**: no CP-*; name-only |
| SUBJ-002 citation rule | Ratified — single §7 line covering both families; positional + acronym prohibited |
| SUBJ-003 remediation scope | Ratified — live docs + WIP; history immutable (unanimous, R&S critical stands) |
| SUBJ-004 glossary | Ratified 9 entries total: 6 principle names + 3 operator-principle names, re-keyed from the pending sess-glossary-update acronym form; merged changeset stands |
| SUBJ-005 OP-* de-acronymization | Ratified with recorded dissent; mechanics per Ops round-2 plan |
| SUBJ-006 uniform rule | Ratified 4/4 |

## Execution plan (Ops round-2, adopted)

**Commit A — Documentation Worker (docs/):**
- `docs/en+ru/glossary/index*.md`: +9 entries (6 principles under Interaction Protocol/new principles grouping with `[principles]` tag; 3 operator principles, re-keyed from OP-1/2/3 form, context clause "in the Documenter framework…" per Architect mitigation), + OP entries from sess-glossary-update merged; footer refresh (M1); bump 0.24.0→0.25.0.
- `docs/en+ru/documenter-service/index*.md`: L19–21 definition headers → bold names; all in-text `(OP-n)` → name citations; preamble history note; bump 1.5.0→**1.6.0 (minor)**. (Architect proposed major; moderator ruling: minor — notational, not restructuring.)
- `docs/en+ru/documenter-service/impl-guide*.md`: 4+4 citation rewrites; patch.
- `docs/en+ru/protocol-core/index*.md`: L34/36/116/154 OP citations + L40 «П1.6» → name; patch (0.8.0→0.8.1).
- `docs/en+ru/service-contract/error-management*.md`: L85/L114; patch.
- `docs/en+ru/operator-ingress/index*.md`: L121; patch. (Manifest status `draft`, not `archive` — R&S Q1 resolved: remediate, not exempt.)
- `docs/en+ru/project-reference/index*.md`: L15/L71 positional → name; RU paraphrase → «Код вместо инструкции»; patch.
- `docs/en+ru/documentation-rules/index*.md`: new §7 citation-rule line; bump 0.7.0→0.8.0 (minor).
- RU mirrors lockstep throughout (§3.3).

**Commit B — implementation files (prose-contract sync, AGENTS.md §1.7; direct per §1.6/1.9, not Documenter scope):**
- `AGENTS.md` (~9 hits), `.agents/skills/documentation/SKILL.md` (~6), `tools/README.md` (~3), `arbiter-gate-rules.md` (2), `switch-over-procedure.md` (3), `draft/index.md` L111 heading `### Operator Decision (OP-1)` → name form (check inbound anchor refs before rename), `WIP.md` items 1/5 → names.

**Exhaustiveness gate (R&S critical, mandatory pre-commit):**
```
grep -rnIE '\bOP-[123]\b|ОП-[123]|\bCP-[0-9]+\b|[Pp]rinciples? +[0-9]|[Pp]rinciple +[0-9]|#core-principles\) *[0-9]|П1\.[0-9]' \
  --include='*.md' docs/ draft/ WIP.md AGENTS.md tools/README.md .agents/ arbiter-gate-rules.md switch-over-procedure.md \
  | grep -v 'docs/en/archive\|docs/ru/archive\|historically\|Formerly\|sessions/'
```
Must return zero matches before commit; residuals individually justified in the commit message. Regression patterns stay in warn-only soak (hooks/pre-commit), no new `check_all.py` function (Ops, OP-2).

**Versioning:** content → changelog → manifest regen last (single-commit invariant per logical update; two commits, one Approval Card umbrella).

## Mechanical (no debate)

- M1: glossary alignment footer (carried from sess-glossary-update).
- M2: backtick-wrap bare `excluded_core_roles`/`operator_approval`, `execution-runtime/index.md` L40 (carried from sess-glossary-update SUBJ-003).
- M3: `documenter-service/index.md` preamble historical-nomenclature note (R&S).
- M4 (action item, NOT this changeset): `translation-project/contract.md` L102 references `check_drift.py --validate-glossary`, flag absent in tool — prose-contract divergence for a future session.

## Open questions resolved by moderator

- Glossary "Formerly abbreviated as" per-entry lines: rejected in favor of the single preamble note (M3) — OP-2.
- OP-name smoothing: deferred (HCD, OP-2).
- Session briefs citing OP-*: immutable history; new briefs use names.

## References

- `task-brief.md`; reviews `review-*.md`; `discussion-round-1-rs.md`, `discussion-round-2-hcd.md`, `discussion-round-2-ops.md` (round-1 other outputs and round-2 architect/rs in session records).
- Prior art: `sess-doc-consistency-review` (prose-contract divergence class), `sess-glossary-update` (merged, re-keyed).
