# Session Task Brief — Documentation Redesign: Spec + Guide Model

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-27
session-id: sess-doc-redesign-spec-guide
analyzer_enabled: false  # meta-task: documentation process/architecture design; Core roster only

## Session Goal

Evaluate the formal proposal to replace the current 1:1 EN↔RU documentation model
with an orthogonal **Spec (EN) + Guide (RU)** two-type model, and decide: adopt /
adopt-with-amendments / reject, with concrete amendments and a validated migration
sequence (Changesets A–D).

## Context

Current state (verified this session):
- `docs/en/` + `docs/ru/` 1:1 translation model; RU sync in suspension since Nov 2026
  (drift symptom). Translation Project (`techdoc-translator`, ADR-014) is pinned via
  `defaults/translation.lock`, with drift checks, Phase 4 gates, STATUS.md, sidecars.
- Manifest `docs-manifest.yaml` tracks only `docs/en/`; carries `has_translation`,
  `no_auto_translation`.
- Documenter (2026-11-19 reconstruction): Documentation Worker skill = sole writer;
  `tools/check_all.py` advisory audit; operator principles: Instant operator approval,
  Maximum simplicity, Commit audit as primary error control.
- Translation Project = external repository, own rules; Council-side test rebuild deferred.
- v2 work is on branch `v2-dev`; switch-over procedure and gate windows exist
  (`rehearsal-plan.md`, `arbiter-gate-rules.md`, `switch-over-procedure.md`).

## Proposal Under Review (full text)

### 1. Problem statement
- 1:1 EN↔RU translation produces inevitable drift; RU suspension since Nov 2026 is a
  symptom, not a solution.
- One document type carries both AI-facing formal specs and human-readable prose:
  compromise — agents get "water", humans get invariants.
- Translation Project = overhead (lock, drift checks, Phase 4 gates, STATUS.md,
  sidecars) with no value under the target model.
- Two trees docs/en/ + docs/ru/ = mirroring we want to replace with orthogonality.

### 2. Target model
2.1 Split principle — two orthogonal types, not translations of each other:

| Aspect | Spec | Guide |
|---|---|---|
| Audience | AI agents, integrators, codegen | human operator, architect, newcomer |
| Language | English | Russian |
| Style | formal, machine-readable, structured | narrative, scenario-based, examples |
| Content | protocols, phases, formats, schemas, invariants, API | use-case scenarios, architecture principles, HOWTO, typical errors |
| Authority | Source of truth | derivative of spec + extra human context |
| Versioning | SemVer strict (§7.5) | SemVer relaxed (patch — edits; minor — new scenarios) |

2.2 File structure:
- `docs/spec/` (former docs/en/): index.md landing + protocol-core, service-contract,
  execution-runtime, operator-ingress, planned-architecture, glossary,
  documentation-rules, documenter-service, archive/.
- `docs/guide/` (new): index.md landing + getting-started, architecture-principles,
  session-scenarios, operator-workflow, troubleshooting.
- Each document = index.md inside its `<id>/` folder.
- spec and guide = separate id namespaces; id duplication allowed (intentional 1:1
  pair is an exception).
- Multi-file spec exceptions (impl-guide.md, layer-0.md...) preserved inside spec/<id>/.

2.3 Manifest schema: single docs-manifest.yaml tracks both trees; field `type:`
(spec|guide) mandatory. Remove `has_translation`, `no_auto_translation`. Language
not in frontmatter — determined by tree (spec→en, guide→ru). Keep `abstraction`
(for spec) and `allow_non_index_paths`. New `spec_refs` field on guide docs.

2.4 Cross-reference model:
- spec→spec by id+anchor (as now); guide→spec by id; guide→guide by id;
- spec→guide avoided; exception: prose pointer "for a human-readable introduction
  see guide/getting-started".

2.5 Glossary stays a spec doc (docs/spec/glossary/): EN canonical definition +
RU equivalent in parentheses (terminological coherence for guides). No separate
RU-first glossary.

### 3. Classification
Spec (all current docs/en/* docs): protocol-core, service-contract, execution-runtime,
operator-ingress, planned-architecture, glossary, documentation-rules,
documenter-service, project-concept, project-reference, selector, scenario.
New guide docs written from scratch (not translations): getting-started,
session-scenarios, architecture-principles, operator-workflow, troubleshooting.

### 4. Migration plan (commit order)
- Changeset A (semantic): update documentation-rules (new §2 Layout, §3 Language
  Policy, remove §3.2–3.3 RU workflow); update documenter-service (remove Translation
  Project, RU sync, Phase 4 gates); create docs/guide/index.md; update AGENTS.md.
- Changeset B (mechanical++): `git mv docs/en/* docs/spec/`; archive docs/ru/* →
  docs/archive/ru-legacy-2026-11/; update internal cross-refs docs/en/X → docs/spec/X;
  update tools/gen_manifest.py for type: and both trees; regenerate manifest.
- Changeset C (mechanical): update tools/check_all.py (drop EN↔RU parity check, add
  both-tree checks); archive tools/check_drift.py, translation_status.py,
  sync_translator.sh → tools/archive/; update SKILL.md (drop create_ru workflow,
  has_translation, Translation Project invocation); archive docs/spec/translation-project/;
  delete/archive defaults/translation.lock.
- Changeset D (semantic): first guide docs — getting-started, session-scenarios,
  architecture-principles.

## Focus Areas
- Does the diagnosis hold (drift is structural, not operational)?
- Is language=audience coupling (spec=EN, guide=RU) sound and safe for the
  authority model (divergence between spec and its derivative guides)?
- Manifest schema and tooling consequences (gen_manifest, check_all, classify_bump
  with two versioning regimes); id-namespace duplication risk.
- Migration safety: reversibility, machine-readable cross-ref breakage, gate/switch-over
  interaction, what breaks between Changesets A–D.
- What must be preserved: translation provenance artifacts, glossary RU coherence
  mechanism, operator principles (Maximum simplicity, Instant approval, commit-audit).

## Questionnaire per Role

**Architect:**
- Q1: Is the spec/guide orthogonality formally coherent (single source of truth,
  namespaces, cross-ref directionality)? Where can it silently rot?
- Q2: Does the target structure fit planned-architecture Layer 0/1/2 and the
  manifest-as-index model?

**Reliability & Security Specialist:**
- Q1: Failure modes during migration (Changesets A–D): dangling refs, split-brain
  authority between guide and spec, archived legacy misuse. What is the rollback plan?
- Q2: Does removing translation gates lose any safety property we rely on today?

**Human-Centric Designer:**
- Q1: Does the guide set (getting-started, session-scenarios, operator-workflow,
  troubleshooting, architecture-principles) actually cover operator needs? What is
  missing or redundant?
- Q2: Is "guide is derivative, may lag spec" acceptable for the human reader? What
  freshness signal do guides need?

**Operations Engineer:**
- Q1: Tooling and process delta: gen_manifest type field, two versioning regimes,
  SKILL.md rewrite, retiring drift/translation tools — sequencing and operational cost?
- Q2: Interaction with in-flight v2 work (switch-over, gate windows, WIP tasks):
  when can this migration land without invalidating pins/consensuses?

## Output Limits
- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role

## Expected Discussion Rounds
Complex task: up to 2 rounds.

## Subject List
- SUBJ-001: Two-tree layout docs/spec/ + docs/guide/ (replaces docs/en + docs/ru)
- SUBJ-002: Spec/Guide type separation and authority model (guide derivative of spec)
- SUBJ-003: Manifest schema change (type mandatory; drop has_translation /
  no_auto_translation; spec_refs; language by tree, not frontmatter)
- SUBJ-004: Retirement of Translation Project and RU-sync machinery (lock, drift
  checks, Phase 4 gates, sidecars)
- SUBJ-005: Cross-reference model (spec→guide discouraged; prose pointer exception)
- SUBJ-006: Bilingual glossary as spec doc (EN canonical + RU equivalent in parens)
- SUBJ-007: Migration sequencing Changesets A–D (norms → structure → tooling →
  first guides), reversibility, legacy archive docs/archive/ru-legacy-2026-11/
- SUBJ-008: Two versioning regimes (spec strict SemVer, guide relaxed SemVer)
- SUBJ-009: Tooling impact (gen_manifest, check_all, classify_bump, docmeta,
  SKILL.md, AGENTS.md) and cleanup scope (archive vs delete tools)

## Additional Context / Constraints
- Operator principles are binding premises, not debate targets: Instant operator
  approval; Maximum simplicity; Commit audit as primary error control.
- Fallback protocol exemption applies (markdown artifacts, no SessionManifest).
- Related in-flight v2 processes: switch-over procedure, dogfood gate windows
  (arbiter rules), draft/ lifecycle with engine pins. The council decides the model
  and amended migration plan; actual execution requires operator step-(5) approval
  per AGENTS.md §2 through the Documentation Worker.
