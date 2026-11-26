# Documentation Rules
id: documentation-rules
Version: 0.9.0
Status: active
Abstraction: protocol
has_translation: docs/ru/documentation-rules/index-RU.md
changelog-path: CHANGELOGS/documentation-rules.changes.md

This document is the normative home of all documentation rules formerly held in `AGENTS.md` §§2–8. `AGENTS.md` is a thin router that points here; agents editing documentation load this file (via the Documentation Worker skill, `/.agents/skills/documentation/SKILL.md`). It is not part of the framework itself — it governs the *documentation process* only. Do not confuse it with `docs/project-concept/index.md`, which describes Council. Section numbering is preserved from the former `AGENTS.md` §§2–8 so that existing `§x.y` references remain recognizable.

---

## 2. Documentation Organization

### 2.1 On-Disk Layout

Documents are stored under the `docs/` directory in a dual-language structure: English originals live under `docs/en/<id>/`, Russian translations (when present) live under `docs/ru/<id>/`, with identical directory nesting in both trees. The primary document is `index.md` inside the English folder; a Russian translation, if present, is `index-RU.md` in the mirrored path under `docs/ru/`. A changelog file `CHANGELOGS/<id>.changes.md` stores version history separately from content (changelogs remain at repository root as operational artifacts).

Examples: `docs/en/protocol-core/index.md` (English source), `docs/ru/protocol-core/index-RU.md` (Russian translation), `docs/en/glossary/index.md`. Documents at the repository root — such as `AGENTS.md` and `docs-manifest.yaml` — serve as operational rules and the manifest index itself.

New documents are created by making a new folder under `docs/en/<id>/` and an `index.md`; the manifest must be updated simultaneously with both the English path and the RU path (if a translation exists).

Multi-document exceptions: The following pre-existing folders contain additional documents beyond `index.md`. Their non-primary file paths are recorded in the manifest explicitly and do not set a precedent for new documents: `docs/en/documenter-service/*` (currently `impl-guide.md` in addition to `index.md`; the superseded `configuration-guide` and `policy-reference` are archived under `docs/en/archive/documenter-service/`), `docs/en/planned-architecture/*` (layer-0, layer-1, layer-2, decisions/index).

### 2.2 AI View (Manifest)

The **manifest** file (`docs-manifest.yaml` or equivalent index) is a **generated index**: frontmatter is the truth; the manifest is its printout. The sole writer of the manifest is the generator (`tools/gen_manifest.py`); the Documentation Worker skill dispatches it as a post-Approve deterministic operation. Hand-editing `docs-manifest.yaml` is prohibited; fixing a wrong manifest means fixing document frontmatter and regenerating. Manifest `version` fields are derivative of document frontmatter; parity is enforced by regenerate-and-diff: regenerate and compare against the on-disk manifest. Agents MUST NOT scan the filesystem blindly. The manifest lists every document with: file path (pointing to `index.md` under `docs/en/`), title, version, status (active / draft / deprecated / archive), abstraction level, and optionally `has_translation` to indicate a Russian variant exists. The manifest does **not** include separate entries for Russian translations — they are tracked inline via the `has_translation` field, which contains the relative path from the manifest location to the Russian file (e.g., `docs/ru/glossary/index-RU.md`). Each document entry also omits the `language` field; English is implied by presence in the manifest. Field provenance is: frontmatter fields in `docs/en/<id>/index.md` are authoritative; `tools/gen_manifest.py` derives the manifest printout (including `version`, `status`, `abstraction`, `has_translation`, `changelog-path`, `references`, `allow_non_index_paths`) from those headers. For content authority when documents conflict, see §2.7 (Content Authority and Precedence) of this document.

### 2.3 Relationship Rules

- Documents reference others by canonical identifier (filename without extension).
- Cross-references use stable anchors (headings), not line numbers.
- Creating a new document requires updating the manifest and cross-references in relevant existing documents.

### 2.4 Operational Fallback

When the code-based Moderator is not yet implemented, the file `fallback/index.md` (operational file at repository root, frozen per `AGENTS.md` §1.5) defines the substitute procedure using named subagents launched through this agent harness. It covers role assignment, output structure, phase sequence, and conflict aggregation rules. Refer to it whenever executing a Council session without tooling support.

Session workspace files produced during fallback-mode sessions (`task-brief`, reviews, consensus docs, discussion transcripts) reside in `sessions/<id>/` and are outside the Documentation Worker / Documenter documentation scope (they are not manifest-tracked project documents under `docs/`); cleanup and archival are the operator's responsibility (see `fallback/index.md`, §Session workspace convention).

### 2.5 Changelog Storage

Changelog files store version history separately from document content in `CHANGELOGS/<id>.changes.md`. Each document's header contains a single reference line pointing to its changelog file (`changelog-path: CHANGELOGS/<id>.changes.md`). Agents read the changelog on-demand when editing a document; they append new entries to the appropriate changelog file rather than embedding CHANGES blocks in document bodies.

### 2.6 Archive Layout

Superseded documents that must remain readable for decision history live under `docs/en/archive/<id>/` (Russian mirrors under `docs/ru/archive/<id>/`), with `Status: archive` in their frontmatter. The archive root carries a guard file (`docs/en/archive/index.md`) stating that archived content is history only, never authority, and must not be deleted. Archived documents stay manifest-tracked and follow the naming conventions of §7.1; they are exempt from content-compliance audit (the audit engine filters the archive path prefix — see `documenter-service/index.md`, §Archive and §Audit tool) and from scheduled translation duty: a stale RU mirror inside an archive is expected, not a defect. Moving a live document into the archive is a semantic change surfaced on the Approval Card's `Archive:` line.

### 2.7 Content Authority and Precedence

When documents conflict, resolve authority in this order; a lower tier never overrides a higher one on the same point.

1. **Language.** English under `docs/en/` is authoritative; Russian under `docs/ru/` is a derivative convenience. This is a dimension, not a tier: it applies within every tier below.
2. **Status.** `active` > `draft` > `archive`. An archived document is history only and never current authority, regardless of how recent its text looks.
3. **Domain and abstraction.** Process rules (`AGENTS.md`, this document, `documenter-service/index.md`) govern process; format contracts (`service-contract/*`) govern wire schemas; protocol specs govern phases; conceptual documents govern goals and terms only.
4. **Explicit local rules.** `documenter-service/index.md` outranks `impl-guide.md` on behavior; `impl-guide.md` outranks the skill on tool mechanics only.
5. **Specificity.** Inside one document, a specific rule overrides a general one.
6. **Escalation.** If the order above still leaves the conflict open, escalate under §6. The agent must not resolve it by silent choice.

---

## 3. Language Policy

### 3.1 Primary Language

All project documentation is authored in **technical English**. English is the authoritative version — the source of truth.

### 3.2 Russian Translations

Russian variants live under `docs/ru/<id>/index-RU.md` (mirroring the English structure under `docs/en/`). They are provided exclusively for user convenience. They are secondary/derivative copies and **not** machine-readable sources. The manifest tracks Russian availability via the `has_translation` field, which contains the full relative path from the manifest location to the Russian file (e.g., `docs/ru/glossary/index-RU.md`). No separate manifest entry exists for a Russian file.

### 3.3 Translation Workflow

When modifying an English document: apply the change to `docs/en/<id>/index.md` first → look up the corresponding RU path from the manifest `has_translation` field → perform a fast version check (compare section counts, heading structures, paragraph positions) → if structural mismatch detected, translate the changed portions into Russian and update the Russian file at `docs/ru/<id>/index-RU.md` → append a brief log entry documenting the action taken (section updated, translation aligned, or verified consistent).

Translation does not apply to code, configuration, or non-document artifacts.

**Current phase — RU synchronization suspended pending translator update (operator decision 2026-11-26).** Automatic Russian synchronization is **suspended**: the vendored Translation Project engine carries unmerged local deviations (recorded patches under `documenter/artifacts/translation/patches/`, annotated `# patched:` in `defaults/translation.lock`), so translation output is not yet trustworthy for autonomous writes. During the suspension the Documentation Worker runs the §3.3 drift audit in **report-only** mode: record drift where an RU file exists, do not write RU. Manual translation on explicit operator request remains possible under the full Phase 4 write-gates (translation completeness, line parity, EN-identity scan, glossary compliance). The per-document `no_auto_translation: true` opt-out remains available. **Lift condition:** an upstream `techdoc-translator` release containing the recorded fixes, vendored via `tools/sync_translator.sh`, after which the `# patched:` annotations and their patch artifacts are removed; the operator then restores the conditionally-lifted regime (ADR-012). This rule replaces the ADR-012 conditionally-lifted exception and is the second suspension following the full suspension of 2026-11-12.

---

## 4. Glossary Management

### 4.1 Structure

The glossary lives in `docs/en/glossary/index.md`. Each term entry includes: term name (canonical form), definition (English), Russian equivalent (if applicable), and optional category tag (e.g., `[roles]`, `[protocol]`).

**Entry grammar (normative for machine-consumed glossaries).** The format in `translation-project/contract.md` §Glossary Input Format is binding for any glossary passed to the translation engine or to the Phase-4 glossary gate — including host-project glossaries:

```
**English term** (Russian equivalent) — description; category; synonyms
```

The round-bracket group holds **only** the Russian equivalent: the engine's `enforce_glossary` substitutes its full contents verbatim into RU output. Nothing but the translation may appear inside the parentheses — no `;` annotations, category tags, alternate synonyms, or «guillemet» glosses; those belong after the closing parenthesis. `- **Professor** (Профессор; человек) — …` is malformed (force-apply emits the literal `Профессор; человек`); the compliant form is `- **Professor** (Профессор) — человек, …`. Entries without a Russian equivalent (`**Term** — definition`) parse with `ru=None` and are silently skipped by the engine — they are acceptable only in human-reference glossaries, never in engine input. Format violations are detectable deterministically: `python3 tools/check_drift.py --validate-glossary <path>` (exit 1 = findings; run it before any engine invocation — mandatory pre-flight in the Documentation Worker skill's host-glossary contract).

### 4.2 Agent Responsibilities

Read before use (verbatim), create when a multi-used term is absent, update when meaning evolves significantly (not merely rephrased), and verify all domain terms exist before producing output (define inline or add to glossary otherwise).

### 4.3 Machine-Readable Variant

The English-only portion of `docs/glossary/index.md` is the primary (machine-readable) version. Russian equivalents are annotations. Agents operate on English definitions exclusively.

---

## 5. Workflow

### 5.1 Responsibility Split

Document structure, formatting, content drafting, manifest updates, cross-references, and version bumping → **Documentation Worker skill** (/.agents/skills/documentation/SKILL.md). Russian translation alignment → Documentation Worker per its skill definition. Strategic decisions, ambiguity resolution, scope approval, and change-plan confirmation → **Primary agent**. All mechanical write operations go through the skill; reading files (manifest, documents, glossary, changelogs) is done directly by the primary agent. The Agent MUST NOT modify any document file, manifest, or changelog until after step (5) Approve is confirmed by the human operator. This rule has no exceptions — even typo fixes require explicit go-ahead after the propose step. All mechanical operations use the Documentation Worker skill; no other automation tools are operational at this stage. Parameterized write-scripts under `tools/` (when shipped) are dispatched exclusively by the Documentation Worker skill and only after step (5) Approve; scripts provide atomicity, not authority. Changeset write order is document content → changelog → manifest (manifest last).

### 5.2 Document Processing Flow

Every task proceeds through three phases controlled by the primary agent. Detailed steps are handled by the Documentation Worker skill per its Work Request Contract (/.agents/skills/documentation/SKILL.md).

**Phase 1 — Understand:** The primary agent reads manifest, target documents, related docs, and glossary. The skill executes UNDERSTAND/ANALYZE report.
**Phase 2 — Align:** The primary agent clarifies ambiguities with the human (see §6), proposes changes based on the skill's PROPOSE output, waits for explicit approval at step (5).
**Phase 3 — Execute:** The primary agent delegates execution to the skill (classification `mechanical` | `semantic` determined by change scope). The skill runs EXECUTE/VERIFY, produces diff + compliance report. Primary agent reviews results, then REPORTs to human.

### 5.3 Concurrent Work

Agents working on different documents must coordinate through the manifest. No two agents modify the same file concurrently unless explicitly agreed upon. The Documentation Worker skill handles all concurrent-write protection (TOCTOU detection) per its safety protocol (/.agents/skills/documentation/SKILL.md).

### 5.4 Subagent Delegation Budget

Before launching a subagent, the primary agent MUST estimate the task's expected size (rough token budget). If the estimate exceeds 40,000 tokens, the primary agent MUST consider splitting the work into smaller subtasks and delegate each separately rather than launching one oversized run. The estimate is recorded in the delegation brief. This keeps subagent outputs reviewable and prevents context exhaustion mid-task.

---

## 6. Ambiguity Handling

An ambiguity exists whenever more than one reasonable approach exists with no prior guidance — including conflicting term usage across documents, unstructured decisions, domain questions requiring factual input beyond pattern-matching, or changes affecting other documents. Describe clearly, propose 2–3 options with consequences and a recommendation, wait for human selection. If the human does not respond and work blocks progress, record unresolved items as open questions rather than guessing.

---

## 7. File Conventions

### 7.1 Naming and Layout

Use kebab-case for folder names under `docs/en/` and `docs/ru/`; primary document is `index.md`; Russian translation is `index-RU.md` in the mirrored path under `docs/ru/`. Draft files carry `.draft` suffix temporarily. Changelog files use format `CHANGELOGS/<id>.changes.md`.

### 7.2 Metadata & Format Conventions

Metadata headers follow YAML-style format; English is implied by presence in the manifest, no `Language` field. Required frontmatter fields: `id`, `Version`, `Status`, `Abstraction`, `changelog-path`; optional: `has_translation`, `references`, `allow_non_index_paths`. The `Last Modified` field is removed from authored document headers (derived from git at display time when needed). Documents reference others by canonical identifier (filename without extension). Cross-references use stable anchors (headings), not line numbers. Creating a new document requires updating the manifest and cross-references in relevant existing documents.

### 7.3 Document Size Limits

Each document must not exceed **200 lines** of content (excluding metadata and changelog entries). When exceeded, halt and present `Split` (divide into sub-documents with stable identifiers and cross-references) or `Condense` (remove detail from lower-priority sections) options to the human operator. Escalation for oversized documents is handled by the Documentation Worker skill (/.agents/skills/documentation/SKILL.md).

### 7.4 Abstraction Levels

Mixing broad concepts with concrete formats/signatures within one document is prohibited. Abstraction levels: `Conceptual` (principles, goals, rationale), `Protocol` (procedures, phases, decision logic), `Format` (field definitions, schemas, signatures), `Reference` (glossaries, checklists, config examples). Multi-level drafts require splitting by level. Promote `Abstraction:` field to permanent once approved.

### 7.5 Versioning Convention

Bump patch (X.Y.**Z**) for typos/formatting, minor (X.**Y**.Z) for content additions or structural changes, major (**X**.Y.Z) for foundational rewrites.

### 7.6 Changelog Storage

Document version history in the changelog file using format `<!-- CHANGES vX.Y.Z: description of change. -->`. Changelog entries live separately from document bodies — each document references its changelog via `changelog-path:` in metadata.

### 7.7 Principle Citation Form

Principles defined in project documents (Core Principles in `project-concept` §Core Principles; operator principles in `documenter-service` §Principles) MUST be cited by their canonical bold name form as defined in the governing document. Acronyms (`OP-1`, `CP-1`, …), positional references ("Principle 5", "principles 5/6", `#core-principles) 6`, `П1.6`), and decorative parenthetical numbers ("Code over instruction (principle 5)") are prohibited in `docs/`, `draft/`, `WIP.md`, and new session briefs. Principle names are controlled domain terms and carry glossary entries (per §4, audit rule 3). Historical artifacts (`docs/**/archive/`, `sessions/`, prior changelog entries) retain original nomenclature as observational records (consensus `sess-principle-identifiers`, 2026-11-25).

---

## 8. Compliance Verification

At the end of any session that modifies documentation files, perform a final compliance check: manifest up-to-date, Russian alignment checked per §3.3, all terms exist in glossary, all cross-references resolve, changelog entries appended. While the §3.3 suspension is in effect, Russian alignment is report-only: record drift when an RU file exists, but do not update it. The Documentation Worker skill runs these checks automatically per its compliance checklist (/.agents/skills/documentation/SKILL.md); the primary agent reviews the result before reporting completion. Run `tools/check_all.py` (deterministic rule suite) as part of the end-of-session compliance check. The audit rules "glossary terms" and "abstraction consistency" (documentation-rules §8 / Documentation Worker skill, AI-reserved rules 3 and 5) remain skill/AI-reserved; the tool MUST NOT claim to implement "audit rules 1–6".

---

## Cross-References

- `AGENTS.md` — thin router: agent context, write-rule pointer, project stage, documentation/tooling separation guards
- `docs-manifest.yaml` — generated index, single source of truth for document layout
- `docs/en/glossary/index.md` — canonical term definitions
- `.agents/skills/documentation/SKILL.md` — Documentation Worker skill (sole write executor)
- `fallback/index.md` — fallback-mode operator workflow
- §2.7 — Content Authority and Precedence (this document)
- `service-contract/error-management.md` — schema-level conflicts only
