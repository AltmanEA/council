# Documenter Implementation Guide
<!-- @id: D-T1X2MK6RFS | @annotation: Documenter implementation guide: script-versus-prompt allocation, deterministic core, Approval Card template canon, approve grammar, phasing | @version: 2 | @status: active | @changelog: applied debt-a2-v2-D-T1X2MK6RFS -->

id: documenter-service-impl-guide
Version: 0.9.0
Status: active
Abstraction: reference
changelog-path: CHANGELOGS/documenter-service-impl-guide.changes.md
allow_non_index_paths: true
references: [documenter-service, documentation-rules]

---

## Purpose and single-source clause
<!-- @id: E-Z69MP8VSDX | @annotation: Prescribes how each Documenter part is implemented (script, prompt, or engine) without redefining spec or skill behavior -->

This guide decomposes the Documenter into parts and prescribes **how each
part is implemented**: deterministic script under `tools/`, AI prompt (skill
prose), or external engine. Binding rule (Evolution stance, `index.md`):
everything that can be algorithmized is implemented deterministically by a
script; judgment stays with the prompt.

This document prescribes HOW the mechanisms of `docs/spec/documenter-service/index.md`
(concept spec) and `.agents/skills/documentation/SKILL.md` (skill) are
implemented. It does **not** redefine their behavior. Where this guide and
those documents appear to conflict, they are authoritative for behavior and
this guide is corrected. Rules are referenced, never restated.

## Component inventory and allocation matrix
<!-- @id: E-HSARH2YVFQ | @annotation: Part-form-owner table for skill, manifest, audit, bump, classification, hook, staging; not the tool inventory -->

Every part is labeled: **script** (deterministic, under `tools/`) or **prompt**
(skill prose / agent judgment). This matrix allocates Documenter components to
owner artifacts; it is **not** the tool inventory — the canonical,
disk-verified inventory is the `tools/README.md` tool table (consensus
`sess-fix-tool-inventories`).

| Part | Form | Owner artifact |
|---|---|---|
| Documentation Worker skill — core orchestration | prompt | `.agents/skills/documentation/SKILL.md` |
| Manifest generation | script | `tools/gen_manifest.py` (sole writer, dual-tree `type:`/`spec_refs`) |
| Audit engine | script | `tools/check_all.py` (frozen contract, incl. `guide-stale` advisory) |
| Version/changelog/manifest writer | script | `tools/bump_version.py` (atomic, ordered) |
| Bump classification proposal | script (read-only) | `tools/classify_bump.py` (spec strict; `skipped-guide` for guides) |
| Mechanical/semantic classification | prompt | agent judgment; labeled card line; operator override; no machine classifier |
| Approval answer grammar (`одобрено` / `одобрено: <object>`, closed grammar of `docs/spec/documentation-rules/index.md` §6.1) | prompt | operator act (**Instant operator approval**), card-bound |
| Pre-commit hook | script (warn-only) | `tools/hooks/pre-commit` |
| Staging for complex edits | prompt procedure + gitignored area | `sessions/<id>/staging/` |

> Retired 2026-11-27 (Spec+Guide migration, consensus `sess-doc-redesign-spec-guide`): the EN↔RU
> drift judge + write-gates (`tools/check_drift.py`), translation generation
> (`techdoc-translator` via `defaults/translation.lock`, ADR-014), the three
> translation modes, and translation provenance (`tools/translation_status.py`
> + `documenter/artifacts/translation/`). The retired engine contract lives under
> `docs/spec/archive/translation-project/` — history, not authority.

## Capability-to-step mapping
<!-- @id: E-VTC7MWW046 | @annotation: Which operating-loop step the skill drives and whether the action is script or prompt -->

The skill is the sole writer (AGENTS.md §2) and drives every operating-loop
step of `index.md` §Operating model:

| Loop step | Skill action | Form |
|---|---|---|
| 1 Propose + bundle | assemble changeset (staged work if complex), one commit bundle | prompt |
| 2 Advisory audit | dispatch `check_all.py`; merge verdict into card | script |
| 3 Operator review + approval answer | render Approval Card; await in-chat reply | prompt + operator |
| 4 Write | dispatch writers in order (content → changelog → manifest) | script |
| 5 Post-commit audit / revert | operator runs `check_all.py`; `git revert` | script + operator |

## Deterministic core (scripts)
<!-- @id: E-1NC9SFDD0H | @annotation: Frozen check_all contract and token rules, sole manifest writer, atomic bump order, guide-stale freshness signal -->
- **Audit engine `check_all.py`** — frozen contract (`index.md` §Audit tool):
  exit `0` clean / `1` findings / `2` critical; findings never gate (**Commit audit as primary error control**).
  Rendering: clean is silent; otherwise `⚠ findings: N` or `🚨 critical: N`
  plus one-line fix hints, grouped and severity-sorted. `--severity` flag
  keeps filter semantics (minimum reported severity; default `low` per the
  Phase 0 operator amendment). **Token contract** (stable, grep-stable for the
  hook): literal tokens `severity=high|medium|low` in human
  output and the `--json` schema; the `⚠`/`🚨` markers are visual only, not grep
  targets.
  Shipped behavior matches this contract (Phase 0 landed).
- **Manifest** — `gen_manifest.py --write` is the sole writer; `--check`
  verifies parity. Hand-editing prohibited (`docs/spec/documentation-rules/index.md` §2.2).
- **Version writing** — `bump_version.py` owns the normative order content →
  changelog → manifest, atomic with rollback. Scripts provide atomicity, not
  authority: dispatched only by the skill post-Approve.
- **Guide freshness** — `check_all.py` carries the `guide-stale` advisory
  (a guide pinned below its referenced spec versions), the freshness signal of
  the Spec+Guide model; there is no parity machinery (retired 2026-11-27).


## Prompt parts (skill and agent judgment)
<!-- @id: E-XQADNTC6DA | @annotation: Reserved-for-judgment list: semantic content, classification proposals, glossary and abstraction compliance -->
Reserved for judgment (never scripted): semantic rewrite content;
mechanical/semantic classification proposal (semantic blindness is an
accepted risk — operator naming of semantic approvals is the forcing
function); glossary compliance (`docs/spec/documentation-rules/index.md` §8 rule 3); abstraction
consistency (rule 5); orphan classification. The skill remains the sole
writer of `docs/`, `docs-manifest.yaml`, `CHANGELOGS/`.


## Approval Card (in-chat artifact of the approve act)
<!-- @id: E-3B831BJ98Q | @annotation: Canonical sole home of the fixed <=10-line Approval Card template, field conditions, and archive/translation line rules -->

**Canonical template owner:** this section is the single normative home of the
Approval Card template. The Documentation Worker skill delegates here — its
§Step-(5) Approve keeps only the guarded label skeleton (per consensus
`sess-fix-approval-card-canon`, fix-list L27 / SUBJ-001 run 1); the template
field set is congruent with the machine contract `CARD_FIELDS` in
`tests/card_contract.py` (verified by `TestCanonicalCongruence`).

Fixed template, maximum 10 lines (normally 6–8), fixed order and labels;
variable-format cards are prohibited:

```
Files: <affected files, max 8 per line>
Category: <create | update | delete | split | translation>
Delta: +<N> / −<M> / net ±<K>
Classification: <mechanical | semantic> [agent proposed: <original>]
Audit: <omitted when clean; else ⚠ findings: N / 🚨 critical: N + hints>
Archive: <omitted; else <N files entering archive | archived <N>>>  # only if an archive path is touched
Translations: <mode> · verified <N> · unverified <M>   # only if translation involved
State: <final | intermediate>                          # staged work only
```

- `Classification` bracket appears only on operator override (lightweight
  override log). `Audit` line is absent entirely when clean (silent-when-
  clean). `State: intermediate` warns the card binds to a not-yet-assembled
  bundle; approval binds to `final`.
- `Archive:` line appears only when an archive path is touched. An archived
  document is a file under an archive path prefix (`docs/spec/archive/`,
  `docs/guide/archive/`, or the retired-legacy `docs/en/archive/`,
  `docs/ru/archive/`) or carrying a `Status: archive` frontmatter; before any
  write, consult the manifest for the target and every affected file. An
  archived document is read-only by discipline — refuse content edits to it
  and escalate (spec `index.md` §Archive; accepted risk 7, archive blind spot:
  the `Archive:` line is the operator's visibility at the approve moment).
  Moving a live document into the archive is a **semantic** change.
- The `Translations:` line and the `translation` category are retired with the
  2026-11-27 Spec+Guide migration: the machine contract keeps them for
  historical cards only; new cards never render either.
- Terminology: **Approval Card / Карточка согласования** (operator decision,
  sess-documenter-impl-design 2026-11-19). The deprecated glossary term
  "Operator Surface" is not used; not to be confused with Operator Ingress
  (Council Layer 2, ADR-018).

## Approve grammar
<!-- @id: E-7BGJJ5XDS0 | @annotation: Approval answer grammar: одобрено for mechanical, одобрено: <object> for semantic, boundary rulings, labeled card field with operator override; no hashes or paths in the operator's answer; unified closed answer grammar owned by documentation-rules §6.1, dual-lexicon transition -->

The single closed answer grammar owned by
`docs/spec/documentation-rules/index.md` §6.1 applies to both approval paths —
the documentation path (the Approval Card above) and the implementation loop
(the decision card). (a) A mechanical change is approved with `одобрено`.
(b) A semantic change requires `одобрено: <noun phrase>` naming its object in
simple words — no hashes or paths are requested in the operator's answer; the
digest and preconditions are held by the write mechanics, never by the human
reply. (c) Boundary rulings: version bump + changelog = mechanical; glossary
term addition = semantic. (d) The agent always renders classification as a
labeled card field, never buried in prose; the operator may override.
(e) During the dual-lexicon transition the legacy wording (`approve` /
`approve: <object>`) stays documented; no third form is introduced, and a reply
in the old lexicon is re-asked in plain words — it is never interpreted as
consent by itself. (f) In the implementation loop (decomposition layer and
implementation skill), approval requests use the unified decision card and the
same closed answer grammar: a reversible decision accepts a simple phrase when
it is the single pending decision and the last shown card; an irreversible
decision requires the object named in simple words as the card shows it;
ambiguous answers and silence are not approval; the machine fingerprint,
pair-link, fail-closed invalidation, and the ban on silent re-pin are defined
in `docs/spec/documentation-rules/index.md` §6.1 and referenced here, never
restated.

## Simplicity and displacement (guidance)
<!-- @id: E-35BK1NQAVQ | @annotation: No numeric tooling ceiling; operator judges complexity at approval; displacement recommended, not required -->

There is no fixed numeric ceiling on tooling. Under **Instant operator approval** the operator judges
each addition on its merits at approval time; complexity is a decision, not a
threshold. Displacement — replacing rather than adding — remains a recommended
default when a capability can be folded into an existing tool, but it is not a
requirement and its absence is not an escalation condition.

Historical note: `tools/check_parity.py` was retired when its `phase4-*`
checks moved into `check_drift.py` (Phase 1); `check_drift.py` and the whole
`phase4-*` translation write-gate family were themselves retired by consensus
`sess-doc-redesign-spec-guide` (2026-11-27) and archived under `tools/archive/`.
This records what happened; it does not establish a rule.

## Phasing
<!-- @id: E-T3FP099MB5 | @annotation: Historical and planned phases: Phase 0 frozen rewrite, Phase 1 gate rules, Phase 2 card adoption, Phase 3 guide adoption -->

- **Phase 0 (prerequisite, one atomic changeset):** rewrite `check_all.py` to
  the frozen exit-code contract + rendering; sync all prose contracts in the
  same commit (`tools/README.md`, `index.md` implementation-status note,
  skill Compliance Checklist). No new scripts land before this. Soak→block
  hook flip only after Phase 0 lands and passes baseline.
- **Phase 1 (historical):** added `phase4-*` gate rules to `check_drift.py`
  and deleted `check_parity.py`; added the `Contract` column to the
  `tools/README.md` tool table (prose-contract registry); cleaned prose
  references. The `phase4-*`/`check_drift.py` machinery was later retired
  (2026-11-27 Spec+Guide migration); the `Contract` column remains.
- **Phase 2:** adopt the Approval Card template and approve grammar above in
  the skill's step-(5) procedure.
- **Phase 3:** this guide itself is adopted as normative via the approved
  changeset that creates it.

## Definition of done
<!-- @id: E-CCA5RNM13Z | @annotation: Completion criteria per part: fixture dry-runs, live-corpus runs, baseline soak for scripts; loop dry-run plus second-operator acceptance for prompts -->

Per **script** part: (a) fixture dry-run: fixtures live under
`tools/tests/fixtures/` (convention — each script's dry-run data has a
subdirectory there; the directory is created on demand, the retired
`check_drift/phase4/` fixtures were removed 2026-11-28, consensus
`sess-fix-tool-inventories`);
(b) at least one run against the live documentation corpus; (c) after
Phase 0: one `check_all.py --strict` full-tree baseline recorded before hook
soak starts; 10 clean-commit soak precedes any block-mode flip.
Per **prompt** part: scripted dry-run of the loop plus a one-off
new-human-operator acceptance test — a second operator completes the full
operating loop using only this guide and the skill.

## Prose-contract synchronization
<!-- @id: E-3E3G9TZ01E | @annotation: Every tool's behavior change updates its registered Contract column entry in the same changeset -->

Each tool's behavioral contract is registered as a `Contract` column entry in
the `tools/README.md` tool table (canonical anchor: README section, skill
section, or spec clause). Per AGENTS.md §1.7, any change to a tool's behavior
MUST update its registered contract text in the same changeset; the audit of
the changeset file list checks this, no new tool is created for it.

## Translation pipeline split (retired)
<!-- @id: E-QYPSN940K8 | @annotation: Retired EN-RU engine and phase4 gate family; archive pointers are history, not authority -->

Retired 2026-11-27 by consensus `sess-doc-redesign-spec-guide`. The external
EN↔RU translation engine (`techdoc-translator`, lock file, `--contract-version`,
fail-closed exit codes 0–6), the four `phase4-*` write-gates, and the drift-audit
mode no longer exist. The former engine consumer contract is preserved at
`docs/spec/archive/translation-project/` (index + contract) as history, not
authority.

## Single-commit invariant and staging
<!-- @id: E-9QH6CV48VG | @annotation: Singular ownership of bundling order and the single git commit; gitignored staging area with State guards -->

Ownership is singular: bundling and the content → changelog → manifest order
are owned by `bump_version.py` / `gen_manifest.py`; the primary agent alone
executes the single `git commit` after step-(5) Approve (the skill never does).
Staging lives in the gitignored `sessions/<id>/staging/` area outside the
`docs/` tree; `State:` guards partial bundles. Other sections reference this.

## References
<!-- @id: E-3A7S2ZT5XF | @annotation: Pointers to concept spec, rules, skill, tool inventory, retired contract archive, producing consensus -->
- `docs/spec/documenter-service/index.md` — concept spec (operator principles, loop, audit contract)
- `docs/spec/documentation-rules/index.md` — audited rules (`docs/spec/documentation-rules/index.md`, numbered sections)
- `.agents/skills/documentation/SKILL.md` — skill (sole writer; behavioral authority)
- `tools/README.md` — tool inventory and prose-contract registry
- `docs/spec/archive/translation-project/index.md` + `contract.md` — retired external engine contract (ADR-014; history, not authority)
- `sessions/sess-documenter-impl-design/consensus-doc.md` — producing consensus (implementation file, not authority)

