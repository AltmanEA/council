# Documentation Rules
<!-- @id: D-0WCMVW0K05 | @annotation: Normative documentation rules (sections 2-8) relocated from AGENTS.md; read before any docs write | @version: 3 | @status: active | @changelog: applied m3-card1-xref-001 -->
id: documentation-rules
Version: 0.20.0
Status: active
Abstraction: protocol
changelog-path: CHANGELOGS/documentation-rules.changes.md

This document is the normative home of all documentation rules formerly held in `AGENTS.md` §§2–8. `AGENTS.md` is a thin router that points here; agents editing documentation load this file (via the Documentation Worker skill, `/.agents/skills/documentation/SKILL.md`). It is not part of the framework itself — it governs the *documentation process* only. Do not confuse it with `docs/project-concept/index.md`, which describes Council. Section numbering is preserved from the former `AGENTS.md` §§2–8 so that existing `§x.y` references remain recognizable.

---

## 2. Documentation Organization
<!-- @id: E-796YB7XRYK | @annotation: Normative home of rules relocated from AGENTS.md; read before any docs change -->

### 2.1 On-Disk Layout
<!-- @id: E-JCVRHMKGTM | @annotation: Where files live on disk: index naming, directory-per-document, archive placement -->

Documents are stored under the `docs/` directory in a **two-type orthogonal layout** (consensus `sess-doc-redesign-spec-guide`, 2026-11-27): formal specifications under `docs/spec/<id>/` (English, machine-readable, source of truth) and human guides under `docs/guide/<id>/` (Russian, narrative, derivative of the specs). The primary document of each unit is `index.md` inside its folder. A changelog file `CHANGELOGS/<id>.changes.md` stores version history separately from content (changelogs remain at repository root as operational artifacts).

Examples: `docs/spec/protocol-core/index.md` (formal spec), `docs/guide/<id>/index.md` (a human guide, e.g. getting-started), `docs/spec/glossary/index.md`. Documents at the repository root — such as `AGENTS.md` and `docs-manifest.yaml` — serve as operational rules and the manifest index itself.

Specs and guides are **not translations of each other**: a guide is derivative of the specs it references (via `spec_refs`) plus its own human context (scenarios, HOWTOs, rationale prose). Language is determined by the tree: `docs/spec/` → English, `docs/guide/` → Russian; no `Language` frontmatter field exists.

New documents are created by making a new folder under the appropriate tree (`docs/spec/<id>/` or `docs/guide/<id>/`) with an `index.md`; the manifest is regenerated (never hand-edited) afterwards.

Multi-document exceptions: The following pre-existing folders contain additional documents beyond `index.md`. Their non-primary file paths are recorded in the manifest explicitly and do not set a precedent for new documents: `docs/spec/documenter-service/*` (currently `impl-guide.md` in addition to `index.md`; the superseded `configuration-guide` and `policy-reference` are archived under `docs/spec/archive/documenter-service/`), `docs/spec/planned-architecture/*` (layer-0, layer-1, layer-2, decisions/index).

### 2.2 AI View (Manifest)
<!-- @id: E-CMX352394X | @annotation: docs-manifest.yaml schema and its single-source role for document layout; generated, never hand-edited -->

The **manifest** file (`docs-manifest.yaml` or equivalent index) is a **generated index**: frontmatter is the truth; the manifest is its printout. The sole writer of the manifest is the generator (`tools/gen_manifest.py`); the Documentation Worker skill dispatches it as a post-Approve deterministic operation. Hand-editing `docs-manifest.yaml` is prohibited; fixing a wrong manifest means fixing document frontmatter and regenerating. Manifest `version` fields are derivative of document frontmatter; parity is enforced by regenerate-and-diff: regenerate and compare against the on-disk manifest. Per-entry source verification (`version`, `status`, `title`, `abstraction`, plus ghost-path detection) is surfaced advisory by the `manifest-source-drift` finding in `tools/check_all.py` (severity medium/low, never gating). Agents MUST NOT scan the filesystem blindly. The manifest lists every document with: file path (pointing to `index.md` under `docs/spec/` or `docs/guide/`), **`type` (mandatory: `spec` or `guide`)**, title, version, status (active / draft / deprecated / archive), and `changelog-path`; specs additionally carry `abstraction`; guides may carry `spec_refs` (list of `{id, version}` pairs pinning the spec versions the guide was written against). Field provenance is: frontmatter fields in the document's `index.md` are authoritative; `tools/gen_manifest.py` derives the manifest printout from those headers. The pair `(type, id)` is unique across the manifest (enforced by the generator as a hard error); the same `id` may exist once per type only as an intentional spec–guide pair. For content authority when documents conflict, see §2.7 (Content Authority and Precedence) of this document.

### 2.3 Relationship Rules
<!-- @id: E-WS3QSCFZJT | @annotation: How documents may reference each other and which text wins when two disagree -->

- Documents reference others by canonical identifier (filename without extension).
- Cross-references use stable anchors (headings), not line numbers.
- Resolution is scoped by type: a reference from a guide resolves against specs (`spec_refs` targets) or against other guides; a reference from a spec resolves against specs. Spec→guide references are avoided; the only permitted form is a prose pointer (e.g. "for a human-readable introduction see guide/getting-started").
- Creating a new document requires updating the manifest and cross-references in relevant existing documents.

### 2.4 Operational Fallback
<!-- @id: E-ZGFY3DK1MT | @annotation: fallback/ subagent mode status as an implementation file excluded from the manifest -->

When the code-based Moderator is not yet implemented, the file `fallback/index.md` (operational file at repository root, frozen per `AGENTS.md` §1.5) defines the substitute procedure using named subagents launched through this agent harness. It covers role assignment, output structure, phase sequence, and conflict aggregation rules. Refer to it whenever executing a Council session without tooling support.

Session workspace files produced during fallback-mode sessions (`task-brief`, reviews, consensus docs, discussion transcripts) reside in `sessions/<id>/` and are outside the Documentation Worker / Documenter documentation scope (they are not manifest-tracked project documents under `docs/`); cleanup and archival are the operator's responsibility (see `fallback/index.md`, §Session workspace convention).

### 2.5 Changelog Storage
<!-- @id: E-WX3ADBX577 | @annotation: Per-document changelog files: naming, record grammar, what history is stored -->

Changelog files store version history separately from document content in `CHANGELOGS/<id>.changes.md`. Each document's header contains a single reference line pointing to its changelog file (`changelog-path: CHANGELOGS/<id>.changes.md`). Agents read the changelog on-demand when editing a document; they append new entries to the appropriate changelog file rather than embedding CHANGES blocks in document bodies.

### 2.6 Archive Layout
<!-- @id: E-W9K59JF9HH | @annotation: Archive tree placement and the read-only discipline for superseded documents -->

Superseded documents that must remain readable for decision history live under `docs/spec/archive/<id>/` (guides: `docs/guide/archive/<id>/`), with `Status: archive` in their frontmatter. The archive root carries a guard file (`docs/spec/archive/index.md`) stating that archived content is history only, never authority, and must not be deleted. Archived documents stay manifest-tracked and follow the naming conventions of §7.1; they are exempt from content-compliance audit (the audit engine filters the archive path prefix — see `documenter-service/index.md`, §Archive and §Audit tool). Moving a live document into the archive is a semantic change surfaced on the Approval Card's `Archive:` line. A dated legacy archive of the retired `docs/ru/` mirror tree (`docs/archive/ru-legacy/`, created by the 2026-11-27 migration) carries a README stating provenance; its content is observational history, never an active translation target.

### 2.7 Content Authority and Precedence
<!-- @id: E-JQ56RZF981 | @annotation: Authority order between English specs and Russian guides; conflict resolution order -->

When documents conflict, resolve authority in this order; a lower tier never overrides a higher one on the same point.

1. **Type.** Specs are authoritative; guides are derivative convenience. This is a dimension, not a tier: it applies within every tier below. A guide that contradicts its `spec_refs` target is wrong by definition and must be corrected to the spec (or the spec corrected through the normal loop, then the guide aligned).
2. **Status.** `active` > `draft` > `archive`. An archived document is history only and never current authority, regardless of how recent its text looks.
3. **Domain and abstraction.** Process rules (`AGENTS.md`, this document, `documenter-service/index.md`) govern process; format contracts (`service-contract/*`) govern wire schemas; protocol specs govern phases; conceptual documents govern goals and terms only.
4. **Explicit local rules.** `documenter-service/index.md` outranks `impl-guide.md` on behavior; `impl-guide.md` outranks the skill on tool mechanics only.
5. **Specificity.** Inside one document, a specific rule overrides a general one.
6. **Escalation.** If the order above still leaves the conflict open, escalate under §6. The agent must not resolve it by silent choice.

---

## 3. Language Policy
<!-- @id: E-MPMB7MHZ45 | @annotation: Language norm in force: English specs, Russian guides, and their derivative relation -->

### 3.1 Primary Language (Specs)
<!-- @id: E-EBNR6VMTE0 | @annotation: Specs must be authored in English; which vocabulary controls terminology -->

All formal specification documents are authored in **technical English** under `docs/spec/`. Specs are the authoritative version — the source of truth for AI agents, integrators, and codegen consumers.

### 3.2 Guides (Russian)
<!-- @id: E-A120HVGVQ1 | @annotation: Guides are Russian derivatives of specs; what they may and may not add -->

Human-facing guides live under `docs/guide/<id>/index.md`, authored in **Russian**. Guides are provided for the human operator, architect, and newcomer; they are derivative of the specs they reference (`spec_refs`) and carry no independent authority (§2.7 tier 1). A guide is not a translation of a spec and is never kept in line-by-line parity with one; its freshness anchor is the pinned `spec_refs` version, checked advisory by `tools/check_all.py` (rule `guide-stale`, low severity, non-gating).

Guide authorship is governed by the same workflow (§5) and conventions (§7) as specs, with the relaxed versioning regime of §7.8.

---

## 4. Glossary Management
<!-- @id: E-8GHBSVXHTK | @annotation: Glossary layout, term-entry form, and the workflow for adding terms -->

### 4.1 Structure
<!-- @id: E-VZ09HKY676 | @annotation: File-internal structure of the glossary: category sections and term-entry format -->

The glossary lives in `glossary/index.md` (`docs/spec/glossary/index.md`) as a spec document. Each term entry includes: term name (canonical form), definition (English), Russian equivalent in parentheses (if applicable), and optional category tag (e.g., `[roles]`, `[protocol]`). The Russian equivalents in the glossary are the **sole terminology source of truth for guides**: a guide rendering a domain term uses the glossary's Russian equivalent.

**Entry grammar (normative).** The format is:

```
**English term** (Russian equivalent) — description; category; synonyms
```

The round-bracket group holds **only** the Russian equivalent. Nothing but the translation may appear inside the parentheses — no `;` annotations, category tags, alternate synonyms, or «guillemet» glosses; those belong after the closing parenthesis. Entries without a Russian equivalent (`**Term** — definition`) are acceptable for terms with no established RU rendering.

### 4.2 Agent Responsibilities
<!-- @id: E-YV19GCGVXB | @annotation: Agent obligations when a term is added, renamed, or retired -->

Read before use (verbatim), create when a multi-used term is absent, update when meaning evolves significantly (not merely rephrased), and verify all domain terms exist before producing output (define inline or add to glossary otherwise).

### 4.3 Machine-Readable Variant
<!-- @id: E-TXFFQSRHKF | @annotation: Machine-readable glossary export: format and its consumers -->

The English portion of the glossary is the primary (machine-readable) version. Russian equivalents are annotations serving guide terminology coherence. Agents operate on English definitions exclusively.

---

## 5. Workflow
<!-- @id: E-P56PNAG7XK | @annotation: The documentation change loop: propose, audit, card, approve, apply, single commit -->

### 5.1 Responsibility Split
<!-- @id: E-FX9HQG646K | @annotation: Who does what: orchestrator vs Documentation Worker vs operator roles in a change -->
Document structure, formatting, content drafting, manifest updates, cross-references, and version bumping → **Documentation Worker skill** (/.agents/skills/documentation/SKILL.md). Strategic decisions, ambiguity resolution, scope approval, and change-plan confirmation → **Primary agent**. All mechanical write operations go through the skill; reading files (manifest, documents, glossary, changelogs) is done directly by the primary agent. No document, manifest, or changelog may be modified until the operator's step-(5) approval answer is confirmed in-chat (principle **Instant operator approval**, canonical body in `docs/spec/documenter-service/index.md` §Principles; closed answer grammar in §6.1 and §Operating model step 3). All mechanical operations use the Documentation Worker skill; no other automation tools are operational at this stage. Parameterized write-scripts under `tools/` (when shipped) are dispatched exclusively by the Documentation Worker skill and only after step (5) Approve; scripts provide atomicity, not authority. Changeset write order is document content → changelog → manifest (manifest last).


### 5.2 Document Processing Flow
<!-- @id: E-JSRR5MQ4ZH | @annotation: Ordered steps of one documentation change from proposal to committed audit -->

Every task proceeds through three phases controlled by the primary agent. Detailed steps are handled by the Documentation Worker skill per its Work Request Contract (/.agents/skills/documentation/SKILL.md).

**Phase 1 — Understand:** The primary agent reads manifest, target documents, related docs, and glossary. The skill executes UNDERSTAND/ANALYZE report.
**Phase 2 — Align:** The primary agent clarifies ambiguities with the human (see §6), proposes changes based on the skill's PROPOSE output, waits for explicit approval at step (5).
**Phase 3 — Execute:** The primary agent delegates execution to the skill (classification `mechanical` | `semantic` determined by change scope). The skill runs EXECUTE/VERIFY, produces diff + compliance report. Primary agent reviews results, then REPORTs to human.

### 5.3 Concurrent Work
<!-- @id: E-5SK7J5WZG5 | @annotation: How parallel work on the same document avoids clobbering under the single-writer loop -->

Agents working on different documents must coordinate through the manifest. No two agents modify the same file concurrently unless explicitly agreed upon. The Documentation Worker skill handles all concurrent-write protection (TOCTOU detection) per its safety protocol (/.agents/skills/documentation/SKILL.md).

### 5.4 Subagent Delegation Budget
<!-- @id: E-5XW40HGQF4 | @annotation: Caps on subagent delegation per documentation task (session economy rule) -->

Before launching a subagent, the primary agent MUST estimate the task's expected size (rough token budget). If the estimate exceeds 40,000 tokens, the primary agent MUST consider splitting the work into smaller subtasks and delegate each separately rather than launching one oversized run. The estimate is recorded in the delegation brief. This keeps subagent outputs reviewable and prevents context exhaustion mid-task.

### 5.5 Migration Protocol (structural reorganizations)
<!-- @id: E-354QBMNZ7J | @annotation: Procedure for split/merge/rename reorganizations of governed documents -->

*Atomicity principle.* When migrating document layout, declaration and implementation must occur atomically: at the moment of commit N+1, the filesystem must match what commit N declared.

*Protocol.* When a single-commit migration is impractical (diff beyond the reviewability bound ≈1500 lines), a structural migration SHALL execute as a sequence of commits, each satisfying the atomicity principle above, within a single operator session under a frozen window: no council sessions may start between migration commits. Before each commit, the agent verifies: `tools/check_all.py` reports zero critical findings; `python3 tools/gen_manifest.py --check` builds a non-empty manifest (no structural corruption); engine regeneration is clean (`check_engine_sync.py` OK). On any failure: abort all remaining migration commits and `git revert` to the pre-migration HEAD; no retry within the same window. The window is closed by a marker commit titled `[migration] COMPLETE`.

---

## 6. Ambiguity Handling
<!-- @id: E-D6GEFX1975 | @annotation: When and how documentation work escalates to the operator; options format -->

An ambiguity exists whenever more than one reasonable approach exists with no prior guidance — including conflicting term usage across documents, unstructured decisions, domain questions requiring factual input beyond pattern-matching, or changes affecting other documents. Describe clearly, propose 2–3 options with consequences and a recommendation, wait for human selection. If the human does not respond and work blocks progress, record unresolved items as open questions rather than guessing.

### 6.1 Operator Communication
<!-- @id: E-FJZXKKD2E4 | @annotation: Operator-facing output standard: plain Russian, human-first format, Short-for-the-Operator block, stop-list and exceptions, two-layer translation dictionary, decision card and closed answer grammar for approvals, internal fingerprint binding -->

All communication addressed to the human operator — questions, clarifications, option lists, status reports, and session artifacts — is written in **Russian** in plain, non-technical language, regardless of the language of the source artifacts (specs are English; operator-facing text is Russian). Each option presented to the operator is described in Russian with explicit **pros and cons**. This section is the single normative home of the standard; message templates, the session task-brief template, and the Starter Ritual carry only a one-line reference here (link-not-restatement).

**Human first, details later.** The main text is plain Russian, sufficient for the operator to understand the matter and make a decision. Optional technical details go into a separate block at the end; the full protocol stays in the session document and is reachable by reference. The main text is never replaced by a link.

**Short for the Operator block («Коротко для оператора»).** Every operator-facing message or artifact — a Consensus Document, a clarification request, a problem report, a task statement — opens with a 5–8 line block in plain Russian carrying everything that can change the operator's decision: what happened, what is required, all constraints, prohibitions and irreversible effects, and the cost of an error. It is a decision summary, not a condensed copy: the full document stays available for checking. It is distinct from **Session Terms** — terms are a vocabulary of words, the block is a decision summary. The task-brief template carries the single statement of the block's mandatory form and size for a brief.

**Stop-list (never shown in the main text).** Internal session and task codes (`sess-…`, `BLG-…`), paragraph references (`§x.y`, "paragraph N"), file paths, names of phases and checks, internal statuses, and English words and calques are hidden from the main text. A paragraph reference is replaced by its meaning ("this rule requires…"), never by its number.

**Exceptions (may be shown).** Dates, deadlines, and numbers needed for an action — in Russian with a note on why they matter; versions and pins when the action depends on them; identifiers that the operator introduced or that are themselves the object of a decision — explained in Russian at first mention; and file names the operator names in an approval answer. Any time-bearing or identifying token that is shown is explained in plain Russian at first mention (what it denotes and, where relevant, why it matters).

**White list.** The canonical white list of allowed tokens belongs to the external `human-helper` project and is referenced, not copied. The stop-list and exceptions are the single operator-communication appendix; any machine-checkable table belongs to the external check path, not to a second norm here.

**Two-layer translation dictionary.** The dictionary maps an internal concept to how to say it to the operator. Layer 1 is the orchestrator's working file kept outside `docs/` (not manifest-tracked, not a project document); it grows only from real "operator did not understand" incidents and is never mixed into the project glossary. Layer 2 is the project glossary, `docs/spec/glossary/index.md`, the sole owner of permanent terminology, edited only through the Documentation Worker. Synchronization rule: a Layer 1 entry reused in a second operator message becomes a promotion candidate and is carried into the glossary in the next Documentation Worker changeset; where the layers disagree, the glossary wins and the working file is corrected to match it.

**Feedback «непонятно».** Every operator-facing message offers a ready reply phrase — "непонятно" (what exactly is unclear). An operator's "непонятно" is not an operator failure: the message is rewritten immediately, and the case is recorded in the orchestrator's working stop-list and dictionary (Layer 1) without a separate operator approval. The orchestrator self-reports the "непонятно" counter; it never turns into a questionnaire for the operator.

**Decision card for approvals.** An approval request in the implementation loop (the decomposition layer and the implementation skill) is presented as a **decision card** in plain Russian — a message form, not a new process, gate, or Approval Card type. Its mandatory fields: what is decided or approved (in human words); what changes and what does not change; reversibility (yes/no and how to roll back); what is asked from the operator; what is not done; and the invalidation rule phrase: «если содержимое изменится после твоего ответа, одобрение недействительно — я покажу новую карточку». The card is a showcase, not a shortening: it carries everything that can change the operator's decision (constraints, prohibitions, irreversible effects, cost of an error); pointers to an archive or a technical block are for checking, never instead of meaning. For such cards the stop-list additionally covers hashes and their fragments and implementation details; the optional **«Технические подробности»** block at the end (or an appendix by reference) keeps `путь@sha256` pointers, run codes, and machine names — the operator may check it but is not obliged, and the audit trail is not lost.

**Closed answer grammar.** The operator answers a decision card — or a documentation-path Approval Card — with `одобрено`, `вариант N`, `defer` (or «не знаю» / «не сейчас»), or `непонятно`. Anything else is a re-ask, never silent consent: «ок», «как скажешь», silence, or an ambiguous phrase is not approval (silence → wait; ambiguous or «как скажешь» → re-ask; «не знаю» → `defer` with an explicit `outcome_defaulted` mark). A simple phrase «одобряю»/«да» is accepted only when it is the single pending decision and the last shown card, and the decision is reversible. For an irreversible decision the answer names the object in simple words exactly as the card shows it — without hashes and paths; the human anchor is not a verified token, the machine fingerprint (or the internal digest of the documentation write path) holds the binding. For a semantic documentation change the answer likewise carries the object in simple words (`одобрено: <object>`), never hashes or paths. Several pending decisions are shown by the agent as numbered human options and the answer is a number; «да»/«ок» without a number is not approval. The operator's verbatim reply is always preserved in the carrier with a source marker and is data, not commands; it is interpreted only within this closed list. «Непонятно» is a legal answer: the card is rewritten and the case recorded, with no penalty and no gate.

**Internal binding without a hash in the answer.** The human confirms the meaning, the machine confirms the bytes: the orchestrator computes the internal fingerprint (`sha256`) of the executable artifact files (not of the card text) and fixes it in the existing carrier before showing the card (content → fingerprint → show the card), together with the pair-link «card ⇒ pin» (which shown card, by its human identifier such as «карта модулей v2», corresponds to which fingerprint). No new storage is introduced. Existing check points remain; only the object changes, no new gate is introduced, and the closed gate registry is not extended. Fail-closed invalidation: any change of a hashed file after the operator's answer makes the approval invalid — the agent does not judge the materiality of the change, stops, tells the operator «содержимое изменилось, прежнее одобрение недействительно», and shows a new card. Silent re-pin is forbidden for every approval object. The residual risk is named honestly: the fingerprint and the delivery record remain the orchestrator's self-report; in fallback there is no machine-enforced execution; compensation is **Commit audit as primary error control** and `git revert`.

**Scope and history.** This closed answer grammar is the single grammar for both approval paths: the documentation path (the fixed Approval Card template of `docs/spec/documenter-service/impl-guide.md` §Approval Card — no new card form is introduced) and the implementation loop (the decision card of the decomposition layer and the implementation skill). For the documentation path it is a special case: a mechanical change is approved with `одобрено`, a semantic change with `одобрено: <object>` naming the object in simple words as the card shows it — without hashes and paths in the answer; the internal digest and preconditions are held by the write mechanics, not by the operator's reply. **Dual-lexicon transition:** the legacy documentation wording (`approve` / `approve: <object>`) stays documented while the translation is rolled out; both lexicons coexist temporarily, no third form is introduced, and a reply in the old lexicon is re-asked in plain words — it is never interpreted as consent by itself. The transition is temporary: after the pilot the legacy wording is removed from the skill prose. History is forward-only: old cards and dispositions are not rewritten or reinterpreted.

**Examples «было / стало».** One or two compact before/after contrasts live next to the message templates and role instructions, not in a separate static document, and are replenished from real cases.

**Terms block.** Outputs to the operator close with a block of terms first introduced in that output (up to 8 lines, one-line plain-Russian explanations); consensus documents aggregate role blocks into Session Terms.

**Language check modes and acceptance barrier.** The operator-language and stop-list check runs, on the current prose-only path, as an orchestrator pre-send reflex in **observation mode**: a remark is visible only to the orchestrator before sending, the text is rewritten before the operator sees it, nothing about the check is printed to the operator, and the check is never-gating. The **hard mode** is allowed only after the acceptance barrier — at least 15 real operator messages or replies with zero false positives (precedent `sess-v3-qgate-lang` D2/D3) — and even then it only rewrites the text before sending, never blocks; the counter-reset fuse on PASS is mandatory (precedent O-D4). Deterministic predicates — Latin token patterns outside the white list, calques, "paragraph N" / `§` references, internal session codes, paths — belong only to the call path of the external `human-helper` project; whether a human understands the text without project knowledge is always a model judgment. Each predicate carries the guarantee class of its call path (class is form-dependent, §7.10). The regulation's Starter Ritual states this reflex by reference to this section.

**Guarantee class.** On the current prose-only path the operator-language and stop-list check is a `[PROSE POLICY]` / `[LLM SELF-MONITORED]` discipline under §7.10; no `[MACHINE ENFORCED]` claim is made, and the term "automatic check" (Russian «автоматическая проверка») is not used in operator-facing text until a code executor exists on the call path.

**Propagation class.** On adoption, every new operator-facing text declares one of three propagation classes: carried as-is (spec → engine → host), brief parameter, or this workspace only. This section is carried as-is along the spec → engine → host chain and introduces no new host setting. A checklist in the task-brief template does not unfold on a host silently: templates travel only as the shipped regulation text, and host-specific adaptation is a brief parameter. The orchestrator's Layer 1 working stop-list and dictionary are this-workspace-only (never shipped, never a project document); deterministic predicates belong to the external `human-helper` project.

---

## 7. File Conventions
<!-- @id: E-SCADNTGAG9 | @annotation: File conventions spanning naming, metadata, size, versions, citation, and links -->

### 7.1 Naming and Layout
<!-- @id: E-P43SBANXXK | @annotation: File and directory naming rules including the index.md convention -->

Use kebab-case for folder names under `docs/spec/` and `docs/guide/`; primary document is `index.md`. Draft files carry `.draft` suffix temporarily. Changelog files use format `CHANGELOGS/<id>.changes.md`.

### 7.2 Metadata & Format Conventions
<!-- @id: E-40D1HT10GW | @annotation: Frontmatter schema fields plus heading and inline formatting conventions -->

Metadata headers follow YAML-style format; language is determined by the tree (spec → English, guide → Russian), no `Language` field. Required frontmatter fields: `id`, `Version`, `Status`, `Abstraction`, `changelog-path`; optional: `references`, `allow_non_index_paths`, and for guides `spec_refs` (list of `{id, version}`). The `Abstraction` field is spec-only in meaning (conceptual/protocol/format/reference); guides may carry `Abstraction: reference`. The `Last Modified` field is removed from authored document headers (derived from git at display time when needed). Documents reference others by canonical identifier (filename without extension). Cross-references use stable anchors (headings), not line numbers. Creating a new document requires updating the manifest and cross-references in relevant existing documents.

### 7.3 Document Size Limits
<!-- @id: E-RTR8EV12Q8 | @annotation: Size limits whose breach forces a split; guidance on element granularity -->

Each document must not exceed **200 lines** of content (excluding metadata and changelog entries). When exceeded, halt and present `Split` (divide into sub-documents with stable identifiers and cross-references) or `Condense` (remove detail from lower-priority sections) options to the human operator. Escalation for oversized documents is handled by the Documentation Worker skill (/.agents/skills/documentation/SKILL.md).

### 7.4 Abstraction Levels
<!-- @id: E-AE2DCSKCQB | @annotation: Abstraction taxonomy (protocol/reference/conceptual) and how to assign it -->

Mixing broad concepts with concrete formats/signatures within one document is prohibited. Abstraction levels: `Conceptual` (principles, goals, rationale), `Protocol` (procedures, phases, decision logic), `Format` (field definitions, schemas, signatures), `Reference` (glossaries, checklists, config examples). Multi-level drafts require splitting by level. Promote `Abstraction:` field to permanent once approved.

### 7.5 Versioning Convention (Specs)
<!-- @id: E-3F4R3T3WRP | @annotation: Semver convention for specs with the classification rule; never-silent-patch clause -->

Spec documents follow strict SemVer: bump patch (X.Y.**Z**) for typos/formatting, minor (X.**Y**.Z) for content additions or structural changes, major (**X**.Y.Z) for foundational rewrites. Automatic bump classification (`tools/classify_bump.py`) and the escalation-rate gate apply to spec documents.

### 7.6 Changelog Storage
<!-- @id: E-TXDFZ7MBFB | @annotation: Changelog form conventions at file level (storage location lives in section 2.5) -->

Document version history in the changelog file using format `<!-- CHANGES vX.Y.Z: description of change. -->`. Changelog entries live separately from document bodies — each document references its changelog via `changelog-path:` in metadata.

### 7.7 Principle Citation Form
<!-- @id: E-P1ED2Y2BAF | @annotation: How operator principles are cited by name only; canonical bodies stay in one place -->
Principles defined in project documents (Core Principles in `docs/spec/project-concept/index.md` §Core Principles; operator principles in `docs/spec/documenter-service/index.md` §Principles) MUST be cited by their canonical bold name form as defined in the governing document. Acronyms (`OP-1`, `CP-1`, …), positional references ("Principle 5", "principles 5/6", `#core-principles) 6`, `П1.6`), and decorative parenthetical numbers ("Code over instruction (principle 5)") are prohibited in `docs/`, `draft/`, `WIP.md`, and new session briefs. Principle names are controlled domain terms and carry glossary entries (per §4, audit rule 3). Historical artifacts (`docs/**/archive/`, `sessions/`, prior changelog entries) retain original nomenclature as observational records (consensus `sess-principle-identifiers`, 2026-11-25).


### 7.8 Versioning Regimes (Guides)
<!-- @id: E-4MKAQ5S26Q | @annotation: Guide versioning regime: guides are exempt from bump classification -->

Guide documents follow a **relaxed regime**: patch (X.Y.**Z**) for wording/format edits, minor (X.**Y**.Z) for new scenarios, sections, or walkthroughs; major bumps are not used for guides. Guides are exempt from automatic bump classification: `tools/classify_bump.py` returns `skipped-guide` for documents whose manifest `type` is `guide`, and the operator assigns the guide version directly at approval time (manual bump). The freshness anchor of a guide is its pinned `spec_refs` versions; a guide lagging behind its referenced spec releases is surfaced as an advisory `guide-stale` finding by the audit tool, never as a gate.

### 7.9 Engine Artifact Link Conventions
<!-- @id: E-2QQ00WCKV5 | @annotation: How engine artifact files are linked: sibling names plus repo-root paths -->

Engine artifacts (the council regulation files materialized by `tools/gen_engine.sh` from a source tree such as `draft/` into `.engine/<pin>/`) are consumed from two locations — the source directory and the materialized engine directory — so every cross-reference inside them MUST use one of exactly two canonical forms:

1. **Intra-engine references** (to another engine artifact) use the **sibling form** — bare file name (`index.md`, `session-complexity-threshold.md`). The generator strips the source-path prefix, so engine files always materialize as siblings; the sibling form resolves identically from both consumption contexts.
2. **Project-specification references** use repo-root-absolute paths (`docs/spec/<id>/index.md`). The repository root is the implicit base-URI: repo-root-absolute paths are their own base, and every consumer (agent, tool) knows the root; no per-artifact `base-uri` declaration is introduced.

Forbidden forms in engine sources: `../docs/…` (resolves outside both contexts) and source-prefixed links (`draft/…`) to sibling artifacts (double prefix from the source directory; absent directory from the materialized tree). External workspace anchors (e.g. `../council/…` operational pointers in MODE annotations) are intentional cross-workspace references, not engine-internal links, and are exempt. The frozen v1 tree (`fallback/`, per `AGENTS.md` §1.5) is likewise exempt from scanning: legacy forms there are accepted operational history.

Each engine source file carries a one-line pointer to this section beneath its MODE annotation (discoverability for agents editing sources; the pointer flows into materialized copies automatically). Compliance is surfaced advisories only, never gates: `tools/check_engine_sync.py` link-check pass (draft-pinned materialized engine tree + `draft/` working copy) and the `check_all.py` engine-link advisory pattern (engine sources: `draft/*.md` plus materialized trees of draft-pinned engines — see `tools/README.md`); blocking pre-gate validation, if ever built, belongs to the gate workflow, not to this audit (consensus `sess-fix-engine-links`, 2026-11-28).

### 7.10 Guarantee Enforceability Marking
<!-- @id: E-A0W0A57QWG | @annotation: Guarantee enforceability markers (ME/PP/LS) and the honest-limitation clause -->

A **guarantee claim** is a statement in a project document that a protection or control is *enforced* (assertions of the form "enforced", "verified", "clamped", "checked by the tool/runtime" about the mechanism itself, as opposed to an ordinary `MUST`/`SHOULD` obligation on behavior). Every guarantee claim MUST carry exactly one enforceability-class marker:

- **[MACHINE ENFORCED]** — a deterministic component rejects or clamps a violation;
- **[PROSE POLICY]** — stated in a spec/skill/role document but not machine-checked;
- **[LLM SELF-MONITORED]** — relies on the LLM role behaviorally complying.

An agent, tool output, or document MUST NOT present a guarantee as a higher class than it holds, and MUST NOT claim `[MACHINE ENFORCED]` for a `[PROSE POLICY]` or `[LLM SELF-MONITORED]` guarantee in a call path that does not dispatch through the deterministic component that enforces it. Class is form-dependent: the same guarantee may be `[MACHINE ENFORCED]` on one invocation path and `[PROSE POLICY]` on another; the marker states the class *for the path in scope*.

**Ownership (no body duplication).** This section is the canonical home of the requirement and the marker vocabulary for the whole project. A document that enumerates its guarantees in detail (the canonical instance: the Selector Guarantees matrix, `docs/spec/selector/index.md` §Guarantees matrix) remains the sole owner of its per-guarantee class assignments and links here for the requirement itself; carriers other than the detailed owner link, never restate the matrix (§7.7 principle-citation form applies). **Drift reserve (BLG-sess-fix-7, consensus `sess-v3-win1-backlog`):** anti-drift of pointers is carried by this ownership rule plus the single-writer discipline (`AGENTS.md` §2); no mechanical anti-drift predicate is built in advance — at the first audit-detected case of a pointer re-growing a duplicate body, a `check_all.py` predicate reproducing that failure mode is opened as a reopen item (prevention now, detection on first incident).

**Operator-facing output surfaces.** One-line operator-facing outputs of prose-enforced procedures (the Starter Ritual `PRE-FLIGHT` line, the WAL actionability line, Selector audit records) carry the class token `(PP)` / `(ME)` / `(LS)` — token form fixed by operator decision (consensus `sess-v3-sel-2-markers`, Q1=A) — and an honest-limitation line making the absence of an independent verifier visible, so the class is recognizable without a spec lookup. The canonical honest-limitation text is English (Q3=A): `no independent machine verifier — class states the call path in scope`. **Deployment is live as of the first live-marker dogfood** (consumer-event per operator answer Q2=C, "earlier of the two": code-Moderator / first production Selector invocation whose audit record carries the marker; fulfilled by `selector-SEL-SEL2-001.md`, session `sess-v3-sel-2-markers`, consensus `sess-v3-sel-2-markers`). A prose-only call path (no dispatch through the deterministic component) MUST carry `(PP)` or `(LS)`, never `(ME)` — an `(ME)` token without a code executor reproduces the BLG-sess-sel-1 defect class. Until a line is marker-bearing it follows the honesty-framing convention already in force (e.g. `ok` means "no anomaly detected", not "verified").

**Audit.** The advisory `check_all.py` rule group `guarantee-marker` is the audit point for this section; **activated presence-only** (consensus `sess-v3-sel-2-markers`; precedent `ca3-skipguard`): the predicate verifies that the three §7.10 surfaces carry a class token where their contracts mandate one, plus one fallback-mode guard finding — an `(ME)` token in a `sessions/*/selector-*.md` audit file is a warning (a fallback session has no code executor; operator answer Q2=A). It does NOT validate class correctness (that requires the deterministic consumer — class-correctness remains gated on BLG-sess-sel-2's code consumer); presence-only avoids circular prose-self-validation. Never-gating.

(Motivated by BLG-sess-sel-1 / consensus `sess-v3-sel-1-closure`: prose-only guarantees mislead as enforced; marking machine vs prose is a project-wide pattern, not a Selector-local one.)

---

## 8. Compliance Verification
<!-- @id: E-H32JG8KPDB | @annotation: Compliance verification posture: check_all.py advisory, silent when clean, never gating -->

At the end of any session that modifies documentation files, perform a final compliance check: manifest up-to-date, guide `spec_refs` freshness surfaced (advisory `guide-stale`), all terms exist in glossary, all cross-references resolve, changelog entries appended. The Documentation Worker skill runs these checks automatically per its compliance checklist (/.agents/skills/documentation/SKILL.md); the primary agent reviews the result before reporting completion. Run `tools/check_all.py` (deterministic rule suite) as part of the end-of-session compliance check. The audit rules "glossary terms" and "abstraction consistency" (documentation-rules §8 / Documentation Worker skill, AI-reserved rules 3 and 5) remain skill/AI-reserved; the tool MUST NOT claim to implement "audit rules 1–6".

---

## Cross-References
<!-- @id: E-W7HE6DWJAA | @annotation: Pointers to other documents owning parts of the rules (AGENTS.md, glossary) -->

- `AGENTS.md` — thin router: agent context, write-rule pointer, project stage, documentation/tooling separation guards
- `docs-manifest.yaml` — generated index, single source of truth for document layout
- `docs/spec/glossary/index.md` — canonical term definitions
- `.agents/skills/documentation/SKILL.md` — Documentation Worker skill (sole write executor)
- `fallback/index.md` — fallback-mode operator workflow
- §2.7 — Content Authority and Precedence (this document)
- `archive/service-contract/error-management.md` — schema-level conflicts only (SUPERSEDED, archived)
- `docs/spec/selector/index.md` §Guarantees matrix — canonical detailed carrier under §7.10 (detailed classes owned there, requirement owned here)
