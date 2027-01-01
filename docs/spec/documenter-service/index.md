# Documenter
<!-- @id: D-3X7SBBD68K | @annotation: Documenter specification: three operator principles, approval loop, audit-engine contract, accepted risks, surviving tooling | @version: 2 | @status: active | @changelog: applied debt-a2-v2-D-3X7SBBD68K -->

id: documenter-service
Version: 2.3.1
Status: active
Abstraction: conceptual
allow_non_index_paths: true
changelog-path: CHANGELOGS/documenter-service.changes.md

---

## Migration note (v2.0.0)
<!-- @id: E-55WTZYB0NV | @annotation: Spec+Guide adoption; translation machinery and the v0.x suite retired; archives are history, not authority -->

This version adopts the Spec + Guide documentation model (consensus `sess-doc-redesign-spec-guide`, 2026-11-27): specs under `docs/spec/` (English, authoritative), guides under `docs/guide/` (Russian, derivative). The 1:1 EN↔RU translation machinery — the external Translation Project, `has_translation` manifest fields, RU synchronization, and the Phase 4 translation write-gates — was retired with that consensus and is history; the retired contract lives under `docs/spec/archive/translation-project/`. The v0.x Documenter suite (trust tiers, policy engine, dual interlock, approval surface, consent terminal, pre-audit gate, hash store, intent records) was abolished on 2026-11-19 by consensus `sess-documenter-concept-revision` (operator decision) and archived under `docs/spec/archive/documenter-service/`. This document is the whole system; the legacy archives are history, not authority.

## Principles (normative)
<!-- @id: E-YJ13HG6DTR | @annotation: Canonical sole home of the three operator principles plus the evolution stance; other documents reference by bold name only -->
> **Canonical home (sole owner).** This section and §Operating model below are the single authoritative source for the three operator principles, the approval loop, the approve grammar, the single-commit invariant, and the never-gating rule. Every other document (`AGENTS.md`, `documentation-rules`, the Documentation Worker skill) references these by canonical bold name (`docs/spec/documentation-rules/index.md` §7.7) and a pointer — never by restating the body (consensus `sess-fix-doctrine-duplication`, BLG-sess-doc-7).

- **Instant operator approval.** A single operator may approve any documentation edit at any moment. No waiting, no gating: no tiers, policy gates, interlocks, readiness sentinels, out-of-band approval flows, or blocking pre-checks. The approval act is one conversation turn: the operator answers a proposed changeset under the closed answer grammar of `docs/spec/documentation-rules/index.md` §6.1.
- **Maximum simplicity.** Every retained mechanism must justify its existence; the default is deletion. There is no fixed numeric ceiling on tooling: the operator judges complexity at approval time under **Instant operator approval**.
- **Commit audit as primary error control.** Errors are controlled after the fact: commits are audited against the documentation rules, and a bad commit is reverted with git. Audit never blocks any action.

Historical note: before consensus `sess-principle-identifiers` (2026-11-25) the three operator principles were abbreviated OP-1/OP-2/OP-3; archives, session records, and changelogs retain that nomenclature as observational history. Citations of principles now use the canonical bold name form only (`docs/spec/documentation-rules/index.md` §7.7).
- **Evolution stance.** Deterministic actions (fully specified by inputs and rules, no judgment involved) should eventually be delegated to scripts under `tools/`, dispatched by the skill under an operator-approved changeset; scripts never hold independent write authority. Prefer displacement — replacing, not adding — when promoting a script; this is a recommendation, not a requirement, and the operator judges each case at approval. This stance does not authorize new approval gates, new tools, or new state files. Deferred items are recorded in the producing session's consensus document; the detailed design is deferred to a future separate session.


## Operating model
<!-- @id: E-PGDT6AVZNA | @annotation: The five-step approval loop: propose bundle, advisory audit, operator approve, one atomic commit, on-demand post-commit audit -->

The loop per change:

1. An agent (or the operator) proposes a changeset; the Documentation Worker skill prepares it and bundles **all files of one logical update into one changeset**; after the operator's approval answer the primary agent lands that changeset as **exactly one commit** (the single-commit invariant — the foundation that keeps revert a viable recovery). The skill itself never runs `git`.
2. The agent runs the audit tool on the change (advisory pre-commit pass). The result is merged into the approval summary: **silent when clean**; findings appear as a short list with one-line fix hints. The audit never blocks — findings inform the operator, the operator decides.
3. The operator reviews the summary (affected files, change category, line delta, mechanical/semantic flag) and answers under the closed answer grammar owned by `docs/spec/documentation-rules/index.md` §6.1: `одобрено` for a mechanical change; a **semantic** change (substantive rewrite of meaning) requires `одобрено: <object>` naming its object in simple words (e.g. `одобрено: переписывание раздела Safety`) — no hashes or paths are requested in the operator's answer; the internal digest and preconditions are held by the write mechanics. During the dual-lexicon transition a reply in the legacy `approve` wording is re-asked in plain words and is never interpreted as consent by itself. The agent proposes the mechanical/semantic classification; the operator may override it.
4. The Documentation Worker skill writes the files (its dispatches to `tools/` keep the order: document content → changelog → manifest); the primary agent then commits the assembled bundle as one atomic commit and reports its hash.
5. Later, on demand, the operator runs the audit over recent commits; on a bad commit the operator reverts it. The revert decision is entirely the operator's judgment.

The Documentation Worker skill (`.agents/skills/documentation/SKILL.md`) remains the sole writer of `docs/`, `docs-manifest.yaml`, and `CHANGELOGS/`. There is no Documenter service, no MCP interface, and no intermediate authority between the proposal and the operator's yes.

### Complex edits
<!-- @id: E-016H4KVK23 | @annotation: Intermediate non-committed edits allowed before the final bundle; approval binds to the assembled card state -->

For complex updates spanning multiple steps, the skill may perform intermediate edits before assembling the final bundle. Intermediate states are not commits and do not violate the single-commit invariant (which applies only to the final commit). The operator's approval answer binds to the final assembled state on the Approval Card — the plan is agent-internal working context, never an approval object. The audit pass runs on the assembled bundle only. Intermediate files live in a session-scoped area outside the `docs/` tree; `sessions/` is gitignored by repository convention.

### Structural migrations
<!-- @id: E-MTVQC5ZV5W | @annotation: Large reorganizations follow documentation-rules §5.5 Migration Protocol: atomic declaration-plus-implementation under a frozen window -->
Large reorganizations (tree moves, type-model changes) follow the Migration Protocol in `docs/spec/documentation-rules/index.md` §5.5: atomic declaration-plus-implementation, or an equivalent sequence of commits inside one operator session under a frozen window with revert-on-failure. Migration steps are ordinary changesets for approval purposes.


## Archive
<!-- @id: E-3CD882Y26P | @annotation: Superseded-document convention: path prefix plus Status field, dual-layer recognition, read-only by discipline, never deleted -->
An archive is a folder holding superseded documents that no longer carry authority but are kept readable so the reasoning behind past decisions stays available. The convention is `docs/spec/archive/<id>/` (guides: `docs/guide/archive/<id>/`) with a root guard file `docs/spec/archive/index.md` stating the convention (history only, never authority; never delete — git history is the recovery path). The 2026-11-27 migration additionally parked the retired RU mirror tree at `docs/archive/ru-legacy/` with a provenance README; it is observational history, not a manifest-tracked corpus.

Archived documents keep `Status: archive` in their frontmatter and remain manifest-tracked, so agents discover them through the manifest (per `docs/spec/documentation-rules/index.md` §2.2) rather than by blind scanning. Recognition is dual-layer: the frontmatter `Status: archive` field is the truth the manifest prints, while the archive path prefix (`docs/spec/archive/`, `docs/guide/archive/`) is the marker the audit engine keys on. The two layers serve different purposes — discoverability and exclusion — and no consistency checker binds them (**Maximum simplicity**); a divergence between them is caught informally, never gated.

Archived documents are read-only by discipline, not by gate (**Instant operator approval**): the Documentation Worker skill treats an archive target as a non-edit and surfaces any write that would enter the archive on the Approval Card's `Archive:` line at the approve moment, while `git revert` (**Commit audit as primary error control**) recovers a mistake.


## Error control
<!-- @id: E-M7T5ND5B3G | @annotation: Grouping section: audit tool contract, git-revert recovery, and the accepted-risk register -->

### Audit tool
<!-- @id: E-Q38BQKKZMW | @annotation: check_all.py contract: read-only, never gating, four-check battery, informational exit codes, silent archive exclusion -->
`tools/check_all.py` is the only audit engine. It is read-only, deterministic, and never gates: no caller may block on it. It runs at two calling contexts — advisory pre-commit (mandatory, run by the agent, silent when clean) and post-commit (run by the operator **on demand**; e.g. before release points or whenever suspicion arises).

Check battery:

| Check | Scope | Detects |
|-------|-------|---------|
| Content compliance (rules 1–2, 4, 6, naming, schema per `docs/spec/documentation-rules/index.md` §8) | changed files | structure, changelog, cross-reference, line-count defects |
| Manifest consistency | whole tree | `docs-manifest.yaml` diverging from frontmatter truth |
| Guide staleness (`guide-stale`, advisory low) | whole tree | guide `spec_refs` pinned below the current version of the referenced spec |
| Controlled-file deletion | whole tree | deletion of manifest-tracked documents |

Exit codes are informational metadata, never gating: `0` clean, `1` findings, `2` critical findings. Human-facing rendering: clean is silent; otherwise `⚠ findings: N` or `🚨 critical: N` plus one-line fix hints, grouped and severity-sorted. `--severity` sets the minimum **reported** severity (default `low`; `--strict` ≡ report everything); internal error and bad `--rule` tokens also exit `2` but are distinguished on output (`check_all: INTERNAL ERROR` / `ERROR:`), never by the `🚨` marker. (Implementation status: the frozen contract above is shipped in `tools/check_all.py` as of the Phase 0 rewrite; the pre-commit hook and prose contracts were synchronized in the same changeset.)

Documents under an archive path prefix are filtered out before every check pass: superseded documents are not held to the rules live documents follow. Every future member of the check battery MUST inherit this exclusion. The exclusion is silent in the rendering (the clean-is-silent contract above is untouched); archive transparency surfaces on the Approval Card instead.


### Recovery
<!-- @id: E-FV5KFP22VF | @annotation: git revert as the recovery path, viable because every logical update is exactly one atomic commit -->

`git revert` is the recovery path for any bad commit. Because every logical update is exactly one atomic commit, revert is always a viable single operation. If a logical update was split across commits (manual bypass), the audit warns heuristically and recovery needs manual triage.

### Accepted risks
<!-- @id: E-4WA49QXHE9 | @annotation: Seven knowingly accepted risks: semantic blindness, manual splits, approval fatigue, audit latency, guide staleness, abandoned intermediates, archive blind spot -->
These risks are knowingly accepted under **Commit audit as primary error control**:

1. **Semantic blindness.** Mechanical audit checks structure, not meaning; a wrong-but-well-formed edit passes audit. Defense: the operator's judgment at the approval moment (naming approvals for semantic changes).
2. **Manual commit splits.** Bypassing skill bundling degrades revert reliability; mitigated only by audit warnings.
3. **Approval fatigue.** The operator may rubber-stamp; mitigations are UX-shaped, never gates.
4. **Audit latency at scale.** Full-tree checks cost a few seconds; correctness outranks speed.
5. **Guide staleness.** A guide may lag the specs it derives from; the advisory `guide-stale` finding surfaces it, without enforcement. A stale guide never overrides its spec (`docs/spec/documentation-rules/index.md` §2.7 tier 1), so the failure mode is reader confusion, bounded by the freshness anchor.
6. **Abandoned intermediate work.** If an agent is interrupted during staged work, intermediate files may persist in git-ignored workspace areas. Nothing is committed; the committed state is unchanged. Cleanup is the operator's per the session workspace lifecycle. No recovery is needed.
7. **Archive blind spot.** Placing a live document under the archive path makes it audit-invisible (smuggling). Defense: the Approval Card `Archive:` line at the approve moment catches entries into the archive — the highest-risk instant — and `git revert` recovers. This is judgment-based control, not a gate (**Instant operator approval**).


## Surviving tooling
<!-- @id: E-S0KBV4HVRK | @annotation: Inventory delegated to the tools/README.md table; enumeration of v0-era removals -->

Retained tooling is enumerated by the canonical inventory — the `tools/README.md` tool table (sole owner of the tool list; the `tools-inventory` advisory in `check_all.py` keeps it disk-true, consensus `sess-fix-tool-inventories`). This spec does not restate the list. History of removals: archived with the 2026-11-27 Spec+Guide migration (consensus `sess-doc-redesign-spec-guide`): `tools/check_drift.py`, `tools/translation_status.py`, `tools/sync_translator.sh` and their tests (EN↔RU drift machinery); `defaults/translation.lock` → `defaults/archive/`. Deleted with the v0 design: the `documenter_service/` package, `documenter_policy.yml`, activation overlays, the operator-ingress readiness sentinel, consent terminals, intent records, hash stores, and audit registries.

## Legacy
<!-- @id: E-3FQV53ZCXG | @annotation: Pointer to the archived v0.x suite: history of why this simplicity was chosen -->

`docs/spec/archive/documenter-service/` (guard: `archive/documenter-service/index.md`) holds the superseded v0.x suite: primary spec (`spec-v0.md`), MVP contract/interfaces/data-models, policy reference, approval surface, configuration guide. Read them only as history of why this simplicity was chosen. Per-document `legacy/` folders were superseded by the Archive convention (§Archive); the v0.x suite was migrated under `docs/spec/archive/` on 2026-11-19 (sess-archive-design-2026-11-19).
