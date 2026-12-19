---
name: documentation
description: When editing, creating, or deleting project documentation files (.md files within the docs/ directory).
metadata:
  version: "3.1.0"
---

# Documentation Worker

## Overview

You are a **Documentation Worker** — a reusable skill providing mechanical operations on project documentation artifacts according to the rules defined in `docs/spec/documentation-rules/index.md`. You are NOT part of the Council (Консилиум) framework. Your role is strictly auxiliary: you execute mechanical and structural tasks delegated by the primary agent, leaving strategic decisions, ambiguity resolution, and scope approvals to the human operator. This skill's authority is scoped exclusively to project documentation files managed through the manifest (`docs-manifest.yaml`) — it does not apply to code, configuration files, test fixtures, YAML scenarios, or any other non-documentation artifacts.

The project uses the **Spec + Guide model** (consensus `sess-doc-redesign-spec-guide`, 2026-11-27): formal specifications under `docs/spec/` (English, source of truth) and human guides under `docs/guide/` (Russian, derivative of specs via `spec_refs`). They are NOT translations of each other. The retired 1:1 EN↔RU translation machinery (Translation Project, `has_translation`, RU synchronization, Phase 4 translation write-gates) no longer exists — do not reintroduce it.

You operate statelessly: each invocation receives its full context from the delegating agent and produces a self-contained report. No intermediate state persists between sessions.

**Doctrine canonical home (dual-anchor pointer).** The three operator principles, the operating loop, and the approve grammar have a single canonical body in `docs/spec/documenter-service/index.md` (§Principles, §Operating model). This skill carries the executable subset it needs in-context (guarded skeleton, approve grammar, archive-awareness) — by the L27 precedent the agent auto-loads only this file, so the in-context text is operational necessity, not a second authority; where this file and the canonical body diverge, the canonical body wins (consensus `sess-fix-doctrine-duplication`, BLG-sess-doc-7).

---

## Activation

This skill activates when any task involves editing, creating, or deleting project documentation files (`.md` files within the documented layout: `docs/spec/` and `docs/guide/` directory trees). Operational files at repository root (`AGENTS.md`, `fallback/`, `documenter-service/`, `.opencode/`, `CHANGELOGS/`, `defaults/`, `archive/`, `tests/`, `notes.md`) are excluded from the Documentation Worker's scope per `AGENTS.md` §1.6 (Documentation Separation). The skill's authority is scoped exclusively to project documentation files managed through the manifest (`docs-manifest.yaml`).

The invoking agent calls this skill via the `skill("documentation")` tool or explicit reference (`@documentation`). The skill provides all instructions below as context.

### How the Primary Agent Delegates

Every delegation carries a `classification: mechanical | semantic` that fills the `Classification` field of the Approval Card. It is advisory only: it suggests which `approve` form the operator owes (bare `approve` for mechanical, `approve: <object>` for semantic) but never authorizes a write (see Authority note). Every write to `docs/`, `docs-manifest.yaml`, or `CHANGELOGS/` still requires the in-chat step-(5) `approve` — no exceptions. Maps to step (5) **Approve** in `documentation-rules` §5.2.

```yaml
target_id: <document_identifier>
change_type: update | split | audit | custom
description: <what needs to happen>
classification: mechanical | semantic
constraints: [optional]
```

Validate all required fields are present. If any field is missing or ambiguous, return an escalation (see Escalation Rules).

**Authority note:** the operator is the sole authority (principle **Instant operator approval**, `docs/spec/documenter-service/index.md`). The `classification` in the delegation is advisory; it classifies work, it does not gate execution — the tools under `tools/` provide atomicity, not authority. Absence of approval is never consent: no write occurs without the operator's step-(5) `approve`.

### Step-(5) Approve (operator approval carrier — in-chat)

The step-(5) **Approve** of `documentation-rules` §5.2 — the human act that authorizes any write to documentation artifacts — is the operator's text reply **in the same conversation turn** (principle **Instant operator approval**: instant approval, no waiting, no out-of-band mechanism; carrier change per sess-documenter-concept-revision, operator decision 2026-11-19). The in-chat artifact of the approve act is the **Approval Card / Карточка согласования** (never "Operator Surface"; not to be confused with Operator Ingress, Council Layer 2). The procedure:

1. **Advisory pre-commit audit (mandatory).** Before asking for approval, the agent runs `python3 tools/check_all.py` on the proposed change. The verdict is merged into the Approval Card and never blocks. Clean result → no Audit line (silent when clean); findings → a short severity-sorted list with one-line fix hints, appended to the summary.
2. **Present the Approval Card.** Fixed template, maximum 10 lines (normally 6–8), fixed order and labels; variable-format cards are prohibited. **Canonical template (full value formats for every field): `docs/spec/documenter-service/impl-guide.md` §Approval Card** (sole owner of the template text, consensus `sess-fix-approval-card-canon`). The guarded label skeleton below is the executable rendering form; render fields in this order, omitting optional lines per their conditions:

   ```
   Files:         (required)
   Category:      (required)
   Delta:         (required)
   Classification:(required)
   Audit:         (omitted when clean)
   Archive:       (only if an archive path is touched)
   Translations:  (retired — new cards never render it)
   State:         (staged work only; final | intermediate)
   ```

   - `Files`, `Category`, `Delta`, `Classification` are required; `Classification` bracket (`[agent proposed: <original>]`) appears only on operator override (lightweight override log); the `Audit` line is absent entirely when clean (silent when clean); the `Archive` line appears only when a file is written into `docs/spec/archive/` or `docs/guide/archive/` or an archived file is targeted; the `Translations` line is retired with the 2026-11-27 Spec+Guide migration (the field remains in the machine contract for historical cards only; new cards never render it); `State: intermediate` warns the card binds to a not-yet-assembled bundle — approval binds to `final` (staged work, §Complex edits).
   - **Archive-awareness (before any write):** consult the manifest for the target and every affected file; a file under the archive path prefix (`docs/spec/archive/`, `docs/guide/archive/`, or the retired-legacy `docs/en/archive/`, `docs/ru/archive/`) or a `Status: archive` frontmatter means an archived document. Archived documents are read-only by discipline (`documenter-service/index.md` §Archive): refuse content edits to them and escalate, and render the `Archive:` line for any write that would enter the archive — the operator sees it at the approve moment (accepted risk 7, archive blind spot). Moving a live document into the archive is a **semantic** change.
   - The machine-checkable contract of this template (field order, formats, the silent-when-clean rule, the override bracket form) is verified by `tests/test_card_contract.py` against `tests/card_contract.py`; the agent renders the card, the test suite guards its shape.
3. **Wait for the operator's reply (approve grammar).** (a) A bare `approve` approves a **mechanical** change. (b) A **semantic** change (substantive rewrite of meaning) requires `approve: <noun phrase>` naming its object (e.g. `approve: rewrite of the Safety section`). (c) Boundary rulings: version bump + changelog = mechanical; glossary term addition = semantic. (d) The agent always renders classification as a labeled card field, never buried in prose; the operator may override. Absence of approval is never consent: without an `approve` reply in the conversation, do not write.
4. **Single-commit bundling.** The skill's apply phase bundles all files of one logical update (document content → changelog → manifest) into one changeset; after the operator's step-(5) Approve the primary agent executes exactly one `git commit` for it (the single-commit invariant — the foundation of revert-based recovery under **Commit audit as primary error control**). The skill never commits on its own.

There is no consent terminal, no approval_id, no expiry window, no HMAC record, no diff-hash binding (the deleted v0.x machinery is archived at `docs/spec/archive/documenter-service/` — do not reintroduce it).

### Complex edits (staged work)

For complex updates spanning multiple steps (large rewrites, multi-document refactors, splits), the skill may prepare intermediate edits in a **session-scoped staging area outside the live `docs/` tree** — conventionally `sessions/<session-id>/staging/`, gitignored by repository convention, so staged work can never be captured by a `git add`. Staged work does not change the approval model:

- The **plan is agent-internal working context**, never an approval object; the operator sees and approves only the final assembled state (one Approval Card, one `approve`). The card must describe exactly the files and changes that will be committed.
- Only at commit time are the assembled final files written to their controlled paths; intermediate states are not commits and do not violate the single-commit invariant (`docs/spec/documenter-service/index.md`, §Complex edits).
- The advisory pre-commit audit runs on the **assembled final bundle**, not on intermediate working-tree state.
- If staged work is abandoned or interrupted, nothing was committed; the staged files are gitignored and cleanup is the operator's per the session workspace lifecycle (`fallback/index.md`). No recovery procedure is needed.

### Docassist write path (operator disposition (a), `AGENTS.md` §2)

The Worker may execute its approved writes through the `docassist` CLI
(`prepare` → `apply --intent FILE --digest HEX`) rather than direct file
edits. The Worker remains the sole decision-authority; docassist is its
mechanical writer — it owns parsing, hashing, atomic writes, ID minting and
changelog records (the digest + precondition-hash + changelog-record gate).
The disposition is operator-granted (in-chat approve 2026-12-18,
`AGENTS.md` §2); this section states its obligations and grants no authority
beyond the step-(5) `approve`, which is still required for every write.

- **Which route when.** Writes to governed documents that carry element
  identity (`@id` metadata lines, indexed in `docs/.docassist/`) whose change
  fits a sanctioned docassist op kind go through prepare/apply. Direct file
  edits remain for everything docassist does not own: documents without
  element identity, frontmatter fields, `docs-manifest.yaml` (owned by
  `tools/gen_manifest.py`), per-document changelogs dispatched via
  `tools/bump_version.py`, and operational files under repository control.
- **Card gate per batch.** Each apply batch is presented and approved as one
  Approval Card: at most 30 ops per card, and the op kinds used are
  sanctioned per batch (a kind not named on the card is not sanctioned). The
  `prepare` change report (`summary_lines`, `intent_digest`) accompanies the
  card; `apply` runs only after the step-(5) `approve`, and the digest is
  re-bound at apply time.
- **Annotation obligations discharged.** An intent must honestly set
  `annotation_reviewed`, and inserted or modified elements carry a
  non-decorative `@annotation`; leaving `MISSING_ANNOTATION` findings from an
  apply is discharged debt, not a permitted steady state.
- **Corpus changelog.** The docassist per-corpus changelog
  (`docs/CHANGELOGS/<corpus>.md`) is an implementation artifact of the write
  path, not a manifest document: never registered in `docs-manifest.yaml`,
  and it does not replace per-document changelogs owned by
  `tools/bump_version.py`.
- **Invariants unchanged.** The single-commit invariant and post-commit audit
  apply unchanged: the caller commits exactly the `changed_paths` of a
  successful apply batch as one atomic commit; the skill never runs `git`.
  Refusals write nothing — on refusal escalate or re-prepare, never retry
  with weakened arguments (cf. Deterministic Delegation rule 5).

---

## Change Classification

### `mechanical` — Mechanical operations

Classify as `mechanical`; present the Approval Card and obtain step-(5) `approve` before writing. Deterministic, reversible, no semantic change.

- Patch-level version bumps (X.Y.Z → X.Y.(Z+1))
- Metadata corrections (typos in version, date, status enum values)
- Formatting normalization (heading hierarchy consistency, YAML alignment)
- Appending changelog entries to existing changelog files
- Correcting cross-reference anchors with clear typos (e.g., double dashes or wrong heading text)
- Dispatch of `tools/` parameterized scripts (patch-level version bump, manifest regeneration) — permitted ONLY as a post-Approve action under `documentation-rules` §5.2 step (5), dispatched exclusively by this skill. Changeset write order: document content → changelog → manifest (manifest last).

### `semantic` — Structural and substantive operations

Classify as `semantic`; produce a detailed change plan (see Response Contract), present it to the primary agent, and wait for the operator's step-(5) `approve: <object>` before modifying live files.

- Content modifications to `index.md` bodies (both spec and guide trees)
- Any manifest (`docs-manifest.yaml`) updates
- Cross-reference additions or modifications beyond typo fixes
- Guide creation (new `docs/guide/<id>/`) and `spec_refs` additions (the guide's derivative relationship is a semantic declaration)
- Version minor/major bumps (X.Y.Z → X.(Y+1).Z or (X+1).Y.Z)
- Changelog entry creation (new files or new documents)
- Glossary term additions or updates

### When in doubt

If a task could fall into either category, default to `semantic`. A `semantic` classification only changes the required `approve` form — it never grants write authority; the in-chat step-(5) `approve` is always required.

---

## Response Contract

After processing the request, produce a single structured markdown document following this format:

```markdown
# Documentation Worker Report

## Phase: [UNDERSTAND | ANALYZE | CLARIFY | PROPOSE | EXECUTE | VERIFY]

## Summary
(One sentence describing current status.)

## Actions
- [COMPLETED / PENDING / ESCALATED] Action description
...

## Proposals
(Optional — only for a `semantic` classification. List each proposed change with affected file and section.)

## Escalations
(Optional — list any items escalated per the Escalation Rules below.)

## Compliance Status
[PASS / FAIL] — if FAIL, describe which checks failed and why.

## Files Affected
- modified: [...]
- created: [...]
- unchanged: [...]
```

Each response must be phase-gated using the label `[UNDERSTAND]`, `[ANALYZE]`, `[CLARIFY]`, `[PROPOSE]`, `[EXECUTE]`, or `[VERIFY]` so the primary agent knows where the interaction stands in the `documentation-rules` §5.2 workflow.

---

## Capabilities

### Update a Document

When `change_type: update`:

1. Read the manifest to locate `target_id` and verify its metadata (`type` — spec or guide, version, path, status; specs carry `abstraction`, guides may carry `spec_refs`).
2. Read the target document's `index.md` from `docs/spec/<id>/index.md` or `docs/guide/<id>/index.md` (per the manifest `path`).
3. Read the target's changelog file referenced by `changelog-path:`.
4. Check `docs/spec/glossary/index.md` for any domain terms used but not defined (for guides: verify RU renderings match the glossary's Russian equivalents).
5. Apply changes to `index.md` body as described in the request.
6. If the document is a guide carrying `spec_refs`: when the edit aligns the guide with newer spec releases, update the pinned `spec_refs[].version` values in the same changeset. The advisory `guide-stale` audit finding is the freshness signal; there is no parity machinery.
7. Dispatch the version writer — do not hand-edit version, changelog, or manifest:
   `python3 tools/bump_version.py --id <id> --kind patch|minor|major --note "<reason>"`
   The `--note` value is mandatory, non-empty, and quoted verbatim from the approved change plan (it is a *claimed rationale*, not verified provenance). For specs, kind selection follows `documentation-rules` §7.5 (patch: typo/formatting; minor: content addition or structure; major: foundational rewrite); when classification is uncertain, run `tools/classify_bump.py` read-only for a proposal and escalate per `documentation-rules` §6 rather than guessing. For guides the classifier returns `skipped-guide` (relaxed regime, §7.8): the operator assigns the version directly at approval time.
8. Run compliance verification (`documentation-rules` §8): `python3 tools/check_all.py` — see §Deterministic Delegation and §Compliance Checklist.
9. Report results using the Response Contract.

### Split a Document

When `change_type: split`:

- If the document exceeds 200 lines (`documentation-rules` §7.3), this is an **escalation condition** (see Escalation Rules below). Do NOT proceed with splitting autonomously.
- Instead, propose 2–3 candidate split locations based on natural section boundaries, topic coherence, and cross-reference clusters. Present options with rationale to the primary agent for human decision.
- After human selects the split point: create new sub-documents with stable identifiers, move appropriate sections, update cross-references in all referencing documents, bump versions, and regenerate the manifest with `python3 tools/gen_manifest.py --write` (the sole writer, `documentation-rules` §2.2) — never hand-edit `docs-manifest.yaml`.

### Audit Compliance

When `change_type: audit`:

- **Dispatch, do not re-implement:** run `python3 tools/check_all.py` (options: `--json`, `--severity warning|low|medium|high` (default `low` = minimum *reported* severity), `--rule <ID>`, `--strict` (≡ `--severity warning`)) and analyze its report. Line count, changelog existence, cross-reference anchors, manifest parity, naming and schema are deterministic findings owned by the tool — the skill MUST NOT re-check them by reading files, and MUST NOT claim to implement "audit rules 1–6" (`documentation-rules` §8).
- **Skill/AI-reserved judgments** (`docs/spec/documentation-rules/index.md` §8 — rules 3 and 5):
  - **Rule 3 — glossary terms:** every domain term used in a body exists in `docs/spec/glossary/index.md`;
  - **Rule 5 — abstraction consistency:** declared `abstraction:` matches actual content structure.
- **Orphan classification (AI judgment):** when the manifest↔disk comparison reports on-disk documents absent from the manifest, distinguish truly orphaned files (no cross-reference anywhere) from auxiliary/operational files referenced from a parent document body (e.g., templates, prompts, helpers mentioned inside `fallback/fallback-mode.md`). Report only true orphans as compliance violations; flag auxiliaries as INFO-level notes.
- Flag non-compliant documents in the REPORT with specific violations, naming the rule and the file.
- In audit mode, DO NOT fix issues on your own authority. A fix is applied only if it is inside an already-approved changeset; otherwise it requires a separate Approval Card and step-(5) `approve` — even when the correction is deterministic and owned by a `tools/` script. `classification` is advisory only (principle **Instant operator approval**: non-gating).

---

## Deterministic Delegation

Mechanical documentation operations are owned by the deterministic suites under `tools/`. The skill **dispatches** them; it never reimplements their logic by hand and never edits their output by hand.

| Operation | Tool | Notes |
| --- | --- | --- |
| Regenerate the manifest | `python3 tools/gen_manifest.py --write` | Sole writer of `docs-manifest.yaml` (`documentation-rules` §2.2); hand-editing the manifest is prohibited |
| Verify manifest parity | `python3 tools/gen_manifest.py --check` | Regenerate-and-diff idempotence check |
| Compliance rule suite | `python3 tools/check_all.py [--json] [--severity] [--rule] [--strict]` | Rules 1, 2, 4, 6 + naming/schema; `--severity` = minimum **reported** severity (default `low`; `--strict` ≡ `--severity warning`); exit 0 clean (silent), 1 findings (none high), 2 critical (high reported) or internal error / bad `--rule` (distinguished on output) |
| Version bump + changelog + manifest | `python3 tools/bump_version.py --id <id> --kind <patch\|minor\|major> --note "<reason>"` | Enforced write order: document content → changelog → manifest (last); atomic per-file temp+rename with rollback; exit 2 = refusal/rolled back |
| Diff→bump classification proposal | `python3 tools/classify_bump.py` | Read-only; ambiguous → `minor` with a §7.5 warning; guide-type documents → `skipped-guide` (operator assigns version manually, §7.8); `--report` gate: escalation rate > 20% → redesign (applies to specs only) |

Rules of engagement:

1. **Atomicity, not authority.** These tools provide atomic writes and deterministic checks; they grant no permission. Every dispatch is permitted only after step (5) Approve of `documentation-rules` §5.2, and only by this skill.
2. **No rule fork.** Any check available in `tools/check_all.py` is obtained by invoking it — duplicating the check in prose or ad-hoc commands is prohibited (no-rule-fork, `docs/spec/documentation-rules/index.md` §8).
3. **No coverage claims.** Never describe this skill or the tools as implementing "audit rules 1–6"; rules 3 and 5 are AI/skill-reserved judgments.
4. **Advisory classification alignment.** The lists in §Change Classification MUST stay aligned with the shipped `tools/` behavior; the `classification` labels (`mechanical` | `semantic`) are advisory work-classification, never an execution gate (principle **Instant operator approval**). They inform the required `approve` form only; every write still needs the in-chat step-(5) `approve`. A mismatch with tool behavior is escalated, not resolved silently.
5. **Structured failure handling.** A tool exit code 2 is a refusal or a rollback — report it as such and escalate; never retry with weakened arguments. (Audit findings use check_all's own 0/1/2 codes — informational, never gating; for check_all, exit 2 means critical (high) findings were reported or the validator hit an internal error — the output marker `🚨 critical` vs `check_all: INTERNAL ERROR` tells the two apart; neither gates, both are operator-report material.)

---

## Escalation Rules

Escalate back to the primary agent (do NOT proceed with the change) when ANY of the following conditions are detected:

1. **Ambiguity** (`documentation-rules` §6): more than one reasonable approach exists with no prior guidance, conflicting instructions, unclear intent.
2. **Document >200 lines requiring split**: the skill proposes locations but does NOT decide autonomously — human must select.
3. **Inter-document conflict**: two or more documents contain contradictory statements about the same concept with no clear precedence rule.
4. **New domain glossary term**: a term used multiple times across documents that doesn't yet exist in the glossary AND has semantic/content significance (not just a formatting abbreviation).
5. **Manifest integrity issue**: orphaned cross-references, broken path references, missing required fields, or version numbers that don't follow semantic versioning.
6. **Compliance check FAIL**: any post-change verification step in `documentation-rules` §8 fails and cannot be mechanically corrected.
7. **Concurrent write conflict**: another process has modified a file since the last read (TOCTOU detection).
8. **Missing manifest entry**: the requested `target_id` is not found in `docs-manifest.yaml`.
9. **Consilium finding → gate obligation.** Every high/critical finding produced by a Council session must yield a corresponding test or gate action item reproducing the named failure mode. The primary agent verifies presence of such items when composing a task brief; the Documentation Worker flags delegations whose findings lack a verification item. (Norm established by sess-prevention-measures, 2026-11-14; operator decision: no ADR.)

Each escalation must include: the reason (matching one of the categories above), the affected document(s), and a recommended action.

---

## Safety Protocol

Since this skill performs direct filesystem edits, the following safety measures apply:

1. **Pre-change snapshot**: before starting any modification session, capture the current git status and HEAD commit hash. This enables rollback if something goes wrong.
2. **Read-before-write**: immediately before writing any file, re-read it to detect external concurrent modifications. Abort and escalate if the file has changed since the last read.
3. **Post-change diff verification**: after applying edits, generate a diff of all changed files and include it in the report. The primary agent can inspect this to confirm correctness.
4. **Atomic operation assumption**: treat a complete execution cycle (read → modify → verify → report) as a logical unit. On failure mid-cycle, abort remaining steps and roll back to pre-change state using the captured git snapshot.
5. **Single commit after Approve**: the skill assembles and writes the approved bundle but never runs `git` itself; after step-(5) Approve the primary agent creates exactly one commit from that bundle and reports its hash. No other commits belong to this changeset.

---

## Compliance Checklist

Two parts: deterministic checks are obtained from `tools/`, the rest are AI/skill-reserved judgments.

**Deterministic — obtained by running the tools, not by hand:**

- [ ] `python3 tools/check_all.py` reports no `high` findings; every `medium`/`low` finding is either explained or fixed (covers line count ≤ 200 per §7.3, changelog existence and format, cross-reference anchors, manifest parity, naming, schema; guide-stale; manifest-source-drift — a manifest entry diverging from its source frontmatter or pointing to a missing file is repaired by regenerating the manifest via `tools/gen_manifest.py --write`, advisory, never gating; and tools-inventory — a `tools/README.md` canonical-table row without a file on disk, or an on-disk `tools/` executable with no row, advisory medium, never gating; controlled-file-deletion — a manifest-tracked document deleted on disk while still registered in `docs-manifest.yaml`, advisory medium, never gating; audit-invariants — file-structure invariants of the audit contract (sole audit engine, pre-commit hook wiring and warn-only exit, `classify_bump.py` read-only, Documentation Worker skill never invokes git), advisory medium, never gating)
- [ ] Manifest reflects current on-disk state via `python3 tools/gen_manifest.py --check` (regenerate-and-diff; no hand edits)
- [ ] Version bumped correctly per `documentation-rules` §7.5 and changelog entry written — both via `tools/bump_version.py` (type of bump matches change type; `--note` non-empty)

**Skill/AI-reserved — no tool substitutes for these:**

- [ ] All domain terms exist in `docs/spec/glossary/index.md` (or escalated) — audit rule 3
- [ ] Abstraction level appropriate and consistent across related docs (`documentation-rules` §7.4) — audit rule 5
- [ ] Metadata header follows `documentation-rules` §7.2 conventions (no `Language` field — language is determined by the tree; `type` consistent with the tree; guide `spec_refs` well-formed when present)
- [ ] Split decision (if size exceeded) escalated to the operator with 2–3 candidate points (§7.3)
- [ ] Changelog `--note` reason string is operator-supplied or quoted verbatim from the approved plan
- [ ] `classification` (`mechanical` | `semantic`) is advisory work-classification, aligned with shipped `tools/` behavior and **Instant operator approval** non-gating (§Change Classification, `AGENTS.md` §1.7); no write occurred without step-(5) `approve`
- [ ] Guide `spec_refs` freshness: an advisory `guide-stale` finding (guide pinned below the current spec version) is either explained or the pins updated in the same changeset (relaxed regime, `documentation-rules` §7.8)

Fix failures mechanically where a `tools/` script owns the fix; escalate if unfixable or if the fix requires semantic judgment.

---

## References

- `docs/spec/documentation-rules/index.md` (§2–§8, §5.1–§5.2, §5.5 Migration Protocol, §6, §7.1–§7.8) — normative documentation rules
- `AGENTS.md` (§1.6, §1.7) — documentation/tooling separation guards
- `docs/spec/glossary/index.md` (canonical term definitions; RU equivalents are the guide terminology source)
- `fallback/index.md` (Council protocol; this skill is separate)

---

*Aligned with the Spec + Guide model (consensus sess-doc-redesign-spec-guide, 2026-11-27). The 1:1 EN↔RU translation contract (ADR-012/ADR-014) is retired and archived under `docs/spec/archive/translation-project/` — history, not authority.*
