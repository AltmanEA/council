# Consensus Document — Operator Ingress Reconciliation (WIP Batch 1)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session-id: sess-operator-ingress-reconciliation
date: 2026-11-25
status: conditionally-resolved

## Decision and Rationale

Four Core roles reviewed the reconciliation of `docs/en/operator-ingress/index.md`
(207 content lines, mixed live MVP + dormant ADR-013 Tier 2+ content) over two
rounds. Converged changeset (executed by Documentation Worker after operator
approval; one atomic commit):

1. **Extract dormant block → `docs/en/archive/documenter-service/tier2-workflow.md`**
   (SUBJ-001, SUBJ-004). Scope of extraction:
   - four `documenter.*` rows from both verb tables (L62–65, L95–98);
   - §Documenter Integration section body (L194–198) → reduced to a one-line
     archival pointer;
   - §Security sentinel/overlay bullet (L75) → moved out; L74 reworded
     conditional ("At MVP, the Tier 2+ write branch is unreachable…") or
     absorbed per §Security live facts only;
   - L202 `documenter/corpus-audit/events.jsonl` null-session clause (no
     producer in *.py — Ops grep) → moved into tier2-workflow.md event
     history;
   - L210 Tier 2+ "implemented and dormant … activatable" assertions (critical,
     all roles) → live text rewritten to explicit deleted-history statement:
     Tier 2+ write machinery was deleted 2026-11-19 (consensus
     `sess-documenter-concept-revision`); no activation path.
   - Frontmatter of new file: `id: documenter-service-tier2-workflow`,
     `Version: 0.1.0`, `Status: archive`, `Abstraction: protocol`,
     `allow_non_index_paths: true`, SUPERSEDED banner + tombstone sentence
     pattern per `approval-surface.md`; `references: [operator-ingress]`
     allowed (bidirectional ok).
   - Same changeset updates Contents line of
     `docs/en/archive/documenter-service/index.md` (tombstone rule; Architect
     low + Ops confirmed).

2. **Condensed live structure (SUBJ-002).** Post-extraction ≈176 content lines
   (Ops measured; buffer ~24) — §7.3 satisfied, no fallback Condense needed
   (Ops withdrew concern after math). Additional agreed condensation:
   deduplicate red ⚠ banner to ONE instance at §Transport; other spots get
   plain-text "(MCP unregistered — see §Transport)". Optional (recommended):
   merge §Escalation Model + §Escalation Presentation for extra buffer.

3. **Single verb table (SUBJ-003).** One registry `Verb | Caller Scope | Owner |
   Status` under Caller Identity section, council.* verbs only (6 rows).
   No fifth Notes column (unanimous); KD-1/CONFIG.001 inline in Status
   (`deferred (KD-1; CONFIG.001 …)`). `documenter.*` rows: full excision
   (majority Architect/Ops/HCD; R&S minority wanted one DELETED summary row —
   reservation recorded). One-line note under the table: legacy `documenter.*`
   verbs archived in tier2-workflow (SUPERSEDED), no live transport behavior.
   Owner column: dormant owner strings replaced (live council owners only).
   §Operator Verbs purpose-table merged into this registry (stub-swap record
   sentence retained, dormant verbs phrased historically).

4. **Comment-directive convention (SUBJ-002/006).** `<!-- STATUS: … -->`
   retained only where it names live p3 implementation state (Transport,
   Verbs); dormant annotation uses `<!-- DORMANT: rationale -->`. No tool
   parses either (check_all.py) except gen_manifest.py DORMANT awareness;
   no new audit noise.

5. **Cross-reference hygiene (SUBJ-001, R&S high).** L34 normative identity
   sentence: remove archive filesystem path/hyperlink; plain-text statement
   that `documenter.approve` was part of the deleted service. L216 stays
   (active thin-loop `documenter-service/index.md` — correct). L217–218
   archive refs: keep one combined tombstone pointer line (SUPERSEDED,
   archived), no imperative tone. After edits: grep for `approval-surface`,
   `mvp-contract`, `dual interlock`, `sentinel`, `Tier 2` in live doc —
   zero live-tone hits.

6. **RU sync (SUBJ-005).** Deferred to an immediate follow-up sub-item within
   WIP Batch 1 (majority; EN-authoritative-first). In-file one-line staleness
   note added to RU header in EN changeset (HCD, adopted; R&S visibility
   condition): `> Примечание: перевод устарел — сверяется с EN 1.4.0.`
   (final wording at execution). Frontmatter-stub variant rejected (path
   parsing risk). RU retranslation target 1.4.0 in follow-up session via
   techdoc-translator.

7. **Versioning/changelog/manifest mechanics (SUBJ-006).** EN 1.3.2 → **1.4.0**
   (minor, structural, §7.5); changelog entry in
   `CHANGELOGS/operator-ingress.changes.md`; archive file entry in
   `CHANGELOGS/documenter-service.changes.md`; `gen_manifest.py` regeneration
   (sole manifest writer) adds tier2-workflow entry; advisory
   `check_all.py` run pre-commit — expected: no new findings (4 pre-existing
   HIGH `fallback/index.md` are WIP Batch 2 scope, not blockers).

## Subjects with outcomes

- SUBJ-001: agreed — extraction scope as item 1; cross-ref hygiene item 5.
- SUBJ-002: agreed — ~176 lines post-extraction; single banner; DORMANT/STATUS split.
- SUBJ-003: agreed — 4-column single council.* registry; full row excision;
  inline Status encoding.
- SUBJ-004: agreed — id `documenter-service-tier2-workflow`, archive frontmatter
  per approval-surface pattern, Contents line + manifest in same changeset.
- SUBJ-005: conditionally agreed — deferred RU sync + in-file staleness note.
- SUBJ-006: agreed — minor bump 1.4.0, shared changelog paths, gen_manifest step.

## Role reservations tied to subjects

- **R&S** (agree): minority on SUBJ-003 — wanted one DELETED summary row for
  audit signal; accepts note-line compromise. Condition: cross-ref hygiene must
  land atomically with extraction, not deferred.
- **HCD** (concerns): Doc Worker must remove *all* dormant hyperlinks from
  normative paragraphs (not only bulk-extract); verify no empty-section
  artifact remains after row excision (§Documenter Integration reduced to
  pointer, not deleted header with no body).
- **Ops** (agree): verify final content-line count before commit; changelogs
  on both shared paths; manifest regeneration included.

## Open Questions

1. Exact wording of the RU staleness note and the single `<!-- DORMANT: -->`
   rationales → at execution by Documentation Worker.
2. Whether §Escalation Model/Presentation merge happens now (buffer already
   sufficient) → operator preference; default: yes (cheap, improves scan).

## Action items

1. Documentation Worker session: execute changeset items 1–5, 7 (EN only +
   RU staleness note), after operator step-(5) approval of this card.
2. WIP.md: mark Batch 1 EN sub-item done on landing; RU sync stays as
   sub-item [ ] until retranslation session.
3. Follow-up session: RU retranslation of operator-ingress 1.4.0 via
   techdoc-translator (sub-item of Batch 1).

## References to escalations

None. No role blocked; single minority preference (summary row) resolved by
majority with recorded reservation.

## Critical findings downgraded for invalid justification (transparency)

- HCD R1 critical «banner overload» → high after R&S/Architect showed
  extraction absorbs most banner carriers (residual is layout friction).
- R&S R1 high «L216 ambiguity» → withdrawn (Architect: target is active spec).
- Ops R1 critical «§7.3 tight margin» → withdrawn after refined math (~176).
- R&S R1 position «rows kept with [DELETED]» → revised to extraction+summary
  row in R2, then to majority full-excision with recorded reservation.
