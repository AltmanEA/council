# Council Distribution Packager

Scripts to build, install, and update the Council framework in downstream
projects.

## Philosophy

- **Channel doctrine lives in the spec.** Zero-registry model, vendoring
  semantics ("vendoring into one pinnable hash-verifiable self-contained
  archive is NOT a registry") and the host-configuration authorization norm
  are normative in `docs/spec/planned-architecture/council-distribution.md`
  (§1, §4.3–§4.6; consensus `sess-v4-dist-channel`). This README and
  RUNBOOK.md are operational pointers, not doctrine bodies.
- **Isolated install.**  The framework installs entirely under `.council/` of
  the host project; the host root contains only mandated wiring (`AGENTS.md`,
  the `opencode.jsonc` managed entries, the host
  `docs-manifest.yaml`, a managed `.gitignore` block).  No Council file lands
  inside host-owned directories and there are **no symlinks** anywhere in the
  wiring.
- **Core vs. templates.**  Core files (tools, skills, normative specs) are
  owned by the framework and updated centrally.  Template files
  (project-concept, CHANGELOGS, AGENTS.md) are owned by the host project and
  never overwritten silently.
- **Overlay-friendly.**  Existing repositories can adopt Council without
  disrupting their own file tree.
- **Pinned releases.**  A host runs a tagged snapshot of the framework; it
  updates only when the operator copies a new archive and runs `update.sh`.
  Core files are not hand-edited on hosts — fixes go through the source repo.
- **Verified channel.**  Every build emits `SHA256SUMS` next to the archive
  (same step — it cannot be forgotten); `update.sh` verifies it automatically.

**Host operators: read [RUNBOOK.md](RUNBOOK.md) before the first install.**
It covers mode choice, install, update, rollback, emergency restore, and
version checks.

## Releasing (source repo side)

The pinned channel is anchored to git tags.  The first release is tagged
`v0.1.0`; every host-bound build must come from a tag:

```bash
git tag v0.1.0
bash dist/build.sh                 # VERSION taken from the tag
```

Bare `build.sh` now **requires an exact tag**: on an untagged commit it exits 1
with a `FATAL: not on a tagged commit` message — dev-labeled release artifacts
can no longer be produced by accident. For non-release builds (CI, dry-run)
pass the version explicitly: `bash dist/build.sh dev-custom-version`
(no tag required, `dev-` names remain allowed there — never ship those).

Verify the pair before shipping (releaser and host integrity stories symmetric):

```bash
(cd dist/out && sha256sum -c SHA256SUMS)                    # archive integrity
[[ "$(cat dist/out/council-dist/version.txt)" == "$(git describe --tags --exact-match)" ]] \
  || echo "FATAL: version.txt does not match the release tag"
```

The host side runs the same pair at update time (`Checksum OK` + `version.lock`
vs the archive's `version.txt`), so the release gate mirrors what the host will
check.  (BLG-sess-v3--17.)

Before shipping an archive after any change to `dist/*.sh`, run the acceptance
gate once:

```bash
bash dist/test-dry-run.sh          # exit 0 = 16-stage acceptance gate (A1–A11) passed (see RUNBOOK §9)
```

Copy BOTH `council-dist-<VERSION>.tar.gz` and `SHA256SUMS` to the host, then
on the host: `bash .council/update.sh council-dist-<VERSION>.tar.gz`.

## Build

From the Council repository root:

```bash
bash dist/build.sh [VERSION]
```

Builds also emit `SHA256SUMS` next to the archive in `dist/out/`.

Produces `dist/out/council-dist-<VERSION>.tar.gz` containing:

```
council-dist/
├── install.sh          # one-shot installer (init | overlay | --uninstall) + section dispatcher
├── update.sh           # core updater + section reinstall (copied into .council/ of host)
├── components/         # installer sections install.d/NN-*.sh + shared lib/ (bundle_verify, managed_jsonc)
├── bundle.lock         # upstream pins + sha256 of every vendored artifact (build --relock)
├── host-rules/         # host-owned coding rules (universal.md + hosts/<project>.md) — staged unmodified, outside core-manifest.txt; copied ONCE at install to the host root file named by the host_rules: pointer in council.local.yaml; never touched by update.sh
├── vendor/
│   ├── wheels/         # docassist wheel, rebuilt offline from the pinned council-docs tag
│   ├── council-docs/   # document-home shipped subset (documentation skill + writers + document engine + classifier + helpers), exported from the pinned council-docs tag and host-remapped
│   └── council-impl/   # implementation-home shipped subset (implementation + decomposition skills), exported as-is from the pinned council-impl tag
├── RUNBOOK.md          # host-operator procedure (install/update/rollback/emergency)
├── version.txt         # release identifier
├── core-manifest.txt   # list of paths considered "core"
├── core/               # framework files (read-only reference)
│   ├── tools/          # Council-owned tools only (writer cluster is pin-delivered)
│   ├── .agents/        # no skills in core: all three skills are pin-delivered (documentation, implementation, decomposition)
│   ├── docs/spec/documentation-rules/  # exported from the pinned council-docs tag
│   ├── docs/spec/documenter-service/   # exported from the pinned council-docs tag
│   ├── docs/spec/protocol-core/
│   ├── docs/spec/glossary/
│   ├── docs/spec/operator-communication/
│   ├── docs/spec/project-boundaries/
│   ├── docs/spec/council-workspace/
│   ├── docs/spec/archive/index.md   # archive guard file only
│   ├── CHANGELOGS/            # seed changelogs for shipped core docs
│   └── fallback/            # conditional: shipped only when present in the build source (guarded copy_core); absent in Spec+Guide dev builds
└── templates/          # project-specific scaffolding
    ├── AGENTS.md.template
    ├── docs/spec/project-concept/
    └── CHANGELOGS/project-concept.changes.md
```

> Vendored bundle (consensus `sess-v4-dist-channel`, D1/D5/D6; document-home
> lock group — VA1, 2026-12-31; implementation-home lock group — VB,
> 2026-12-31): `vendor/` and `bundle.lock` sit at the archive root, OUTSIDE
> `core/` and `core-manifest.txt` — `update.sh` never treats them as core.
> `build.sh --relock` refreshes the pins from the highest `v*` tags of the
> two component repos: council-docs (document-home tree + DocAssist wheel
> built offline from the same tag; env override `COUNCIL_DOCS_REPO`, default
> `../council-docs`) and council-impl (implementation-home tree; env override
> `COUNCIL_IMPL_REPO`, default `../council-impl`).  The lock carries ten
> keys: the lock group `council_docs_tag`, `council_docs_commit`,
> `council_docs_tree_sha256`, `council_docs_docassist_wheel`,
> `council_docs_docassist_wheel_sha256`, and the lock group `council_impl_tag`,
> `council_impl_commit`, `council_impl_tree_sha256`,
> `council_impl_skill_implementation`, `council_impl_skill_decomposition`
> (the former separate docassist repo and the opencode-aside component were
> retired — track (0′, 2026-12-31); DR-AC8).  Each tree digest seals the
> shipped bytes (the document skill is host-remapped at
> staging time; the implementation skills ship as-is); the two
> `council_impl_skill_*` keys are the `metadata.version` pins verified
> fail-closed against the staged/installed SKILL.md files.  A missing,
> incomplete, or stale lock is FATAL, and `install.sh`/`update.sh` verify the
> wheel hash and both tree digests against the lock fail-closed before any
> section runs.  Rebuilds of one checkout are byte-deterministic
> (`SOURCE_DATE_EPOCH`).

> Spec+Guide composition (consensus `sess-dist-spec-guide-migration`,
> 2026-11-27, **Option X**): the framework corpus ships under `docs/spec/`
> (English, authoritative). The Russian guides under `docs/guide/` are **not**
> shipped. The EN→RU translation subsystem (`vendor/techdoc-translator/`,
> `defaults/translation.lock`, `docs/spec/translation-project/`) is retired and
> no longer ships; `defaults/` is no longer shipped at all. The concrete
> `docs/ru/...` body-token sanitizer is retained for the shipped seed
> CHANGELOGS (history tokens); `has_translation:` sanitization was removed with
> the model change.
>
> Variant-B composition (consensus `sess-dist-content-review`, 2026-11-22)
> still applies: superseded v0.x specs (execution-runtime, operator-ingress,
> planned-architecture, scenario, service-contract, selector, project-reference)
> and the council CHANGELOGS bulk do not ship to hosts.

> Host path remap (build-time transform (d), `remap_host_paths.py`):
> `AGENTS.md.template` and the shipped documentation `SKILL.md` (exported from
> the pinned council-docs tag into `vendor/council-docs/` and remapped there)
> are copies of the SOURCE-REPO layout whose paths (`tools/`, framework
> `docs/spec/<id>/`, `.agents/skills/`, `fallback/`) do not resolve on a host
> where the framework is isolated under `.council/`.  The remap prefixes every
> framework path with `.council/`, maps `.agents/skills/` to the installer's
> `.council/skills/` location, adds explicit `--root .` (`--core-root .council`
> for `check_docs`) to audit/manifest commands (the tools' default root is their
> own parent, i.e. `.council/`), normalises the document-home skill's
> home-only wording (strips the Home adaptation note, maps AGENTS.md §2/§3
> references back to the host template's §1.6/§1.7 guards), and appends a
> layout note to `AGENTS.md.template`.  The prefix map is bifurcated
> (`docs/spec/`: shipped ids; `docs/guide/`: empty under Option X, preserved for
> a future Option-Y opt-in).  Host-owned paths (host `docs/spec/<id>/`, root
> `docs-manifest.yaml`, `CHANGELOGS/`) stay unprefixed.  Without this transform
> host agents conclude that `tools/` and `documentation-rules/` are missing and
> attempt to hand-write the manifest.
>
> The decomposition skill (`vendor/council-impl/.agents/skills/decomposition/`,
> delivered as-is by the `16-implhome` section; VB, 2026-12-31) ships **as-is**
> (consensus `sess-module-decomposition` D5): skill text, boundary script
> (paths from the manifest and CLI arguments) and manifest schema; its helper
> and template references are skill-relative and need no path remap. Project
> root, directory names, test command, whitelist area and artifact directory
> are brief parameters; council-dev-specific default-whitelist paths do not
> travel as defaults, and no default path is baked into the skill body. The
> implementation Pre-gate composes the task whitelist from the brief whitelist
> area (plus module ownership when the task carries `module`). The
> implementation skill ships the same way (as-is, no path remap).

> Layout note (`sess-dist-isolated-install-2026-11-22`): the archive's `core/`
> keeps the plain source-repo layout, while `core-manifest.txt` entries carry
> the `.council/` destination prefix (e.g.
> `.council/docs/spec/glossary/index.md`). The installer strips the prefix to
> locate the source file in `core/` and creates the destination under the
> host's `.council/`.

## Install into a new project

```bash
tar xzf council-dist-1.0.0.tar.gz
cd council-dist
bash install.sh --target ../my-project --mode init --project-name "my-project"
```

## Overlay onto an existing project

```bash
cd my-existing-project
bash /path/to/council-dist/install.sh --target . --mode overlay --project-name "my-existing-project"
```

## Selecting components / uninstalling

Installation runs as independent sections `components/install.d/NN-<name>.sh`
(`10-council` core, `15-docshome` documentation skill + writer cluster + document engine + classifier + helpers from
`vendor/council-docs/` and the documentation manifests, `16-implhome`
implementation + decomposition skills from `vendor/council-impl/`,
`20-docassist` wheel into the dedicated `.council/venv`; the former
`30-aside` plugin section is retired — track (0′, 2026-12-31) — and legacy
hosts are migrated by `update.sh`, see RUNBOOK §4).  A completion marker per
section (`.council/.install/<name>.complete`) makes a repeated run idempotent —
re-running `install.sh` IS the recovery path.

```bash
bash install.sh --target <host> --mode overlay --project-name <name> --components=council
bash install.sh --target <host> --uninstall    # three-world contract, see RUNBOOK §11
```

`--components` restricts which sections run; unselected components leave no
phantom state (no markers, vendor trees, or config entries).  `--uninstall`
removes exactly the managed state (config entries, `.council/venv`,
`.council/` → `.council.uninstalled-<epoch>` backup) and never touches
foreign entries or files.

## Update core framework later

```bash
cd my-project
bash .council/update.sh /path/to/council-dist-1.1.0.tar.gz
```

`update.sh` first re-verifies the new archive's vendored bytes against its
embedded `bundle.lock` (fail-closed, same gate as install).  It then iterates
the **union** of the host's `.council/core-manifest.txt` and the new archive's
manifest: entries present in the new archive are updated; entries listed in
the host manifest but absent from the new release are **removed**
(`[removed]`, with a restore path shown).  Bundle sections are re-installed
only where their completion markers were present; a pre-VA1 host without the
`docshome` marker gets the `15-docshome` section installed once by the same
update (the old core-shipped documentation skill, writer cluster and classifier are
removed by the manifest union and re-delivered by the section from the pin);
a pre-VB host without the `implhome` marker gets the `16-implhome` section
installed once the same way (the old core-shipped implementation/decomposition
skills are removed by the manifest union and re-delivered from the pin).
Project-specific templates are never touched.  A timestamped backup is made in
`.council/backup-<timestamp>/` before any overwrite or removal; the host copy
`.council/bundle.lock` is refreshed.  A host carrying the retired
opencode-aside section (marker, vendored tree or managed plugin entry) is
migrated in place by the same update: a notice plus managed removal of the
plugin registration, `.council/vendor/opencode-aside/` and `aside.complete`
(never a fail-stop; foreign config entries untouched).

## What gets installed

All framework files install under `.council/` (isolated layout, per consensus
`sess-dist-isolated-install-2026-11-22`); only the last four rows touch the host
root, and they are the mandated wiring.

| Component | Source | Updated by `update.sh` | Purpose |
|-----------|--------|------------------------|---------|
| `.council/tools/` | `core/tools/` (Council-owned tools) + `vendor/council-docs/tools/` (writers, document engine, classifier, helpers, by section `15-docshome`) | **Yes** | Deterministic audit, manifest, classification; the four corpus writers (`header_geometry`, `docmeta`, `gen_manifest`, `bump_version` + `_lib`), `check_docs`, `classify_bump` and `tests_helpers` are document-home owned and pin-delivered |
| `.council/skills/` | `vendor/council-docs/.agents/skills/documentation/` (by section `15-docshome`) + `vendor/council-impl/.agents/skills/{implementation,decomposition}/` (by section `16-implhome`) — no skill ships in core | **Yes** | Skill contracts (registered in `opencode.jsonc` at `./.council/skills`) |
| `.council/docs-manifest.yaml` | generated at install | **No** | Core manifest, generated by `.council/tools/gen_manifest.py --root .council --write` |
| `.council/docs/spec/documentation-rules/` | `core/` (exported from the pinned council-docs tag) | **Yes** | Normative documentation rules (document home canon) |
| `.council/docs/spec/documenter-service/` | `core/` (exported from the pinned council-docs tag) | **Yes** | Documenter specification & impl guide (document home canon) |
| `.council/docs/spec/protocol-core/` | `core/` | **Yes** | Council consensus protocol (roles, phases, escalation) |
| `.council/docs/spec/glossary/` | `core/` | **Yes** | Framework glossary (host project may extend via its own docs) |
| `.council/docs/spec/operator-communication/` | `core/` | **Yes** | Shared operator standard (principles, communication, Approval Card, approve grammar) |
| `.council/docs/spec/project-boundaries/` | `core/` | **Yes** | Ownership boundary and cross-project reference registry |
| `.council/docs/spec/council-workspace/` | `core/` | **Yes** | Council workspace conventions (fallback scope, migration, engine links, guarantee marking) |
| `.council/docs/spec/archive/index.md` | `core/` | **Yes** | Archive guard file (history-only convention marker) |
| `.council/CHANGELOGS/` (seeds) | `core/` | **Yes** | Seed changelogs referenced by shipped core docs' frontmatter |
| `.council/fallback/` | `core/` | Conditional | Fallback-mode procedure; shipped only when `fallback/` is present in the build source tree (guarded `copy_core`). Spec+Guide builds from the dev workspace ship without it — run council sessions per `.council/docs/spec/protocol-core/index.md` |
| `.council/venv/` | `vendor/wheels/` (offline pip, `--no-index`) | sections re-install by markers | Dedicated python env for the docassist wheel — the host's python world is never touched |
| `.council/bundle.lock` | archive root | **Yes** (refreshed each update) | Host copy of the pins — basis for update-time fail-closed re-verification |
| `.council/.install/<name>.complete` | written per section | n/a (state) | Completion markers; a re-run skips completed sections |
| `AGENTS.md` | `templates/` | **No** (root) | Host-project agent instructions (derived from template) |
| `docs-manifest.yaml` (root) | generated at install | **No** | Host manifest, generated by `.council/tools/gen_manifest.py --root <target> --write` if absent; existing host manifest is kept |
| `docs/spec/project-concept/` (root) | `templates/` | **No** | Host project description & principles |
| `CHANGELOGS/project-concept.changes.md` (root) | `templates/` | **No** | Seed changelog for the project-concept doc |

> Not shipped (Spec+Guide, Option X): RU guides under `docs/guide/` and the
> retired translation subsystem (`vendor/techdoc-translator/`,
> `defaults/translation.lock`, `docs/spec/translation-project/`).

Host-root wiring beyond the templates above: the installer creates or merges
`opencode.jsonc` with managed entries — `"skills": ["./.council/skills"]` —
**relative paths only, never absolute** (two-machines rule); the former
`plugins` registration of the retired opencode-aside tree is never written
again and is stripped from legacy hosts by `update.sh` / `--uninstall`
(`components/lib/managed_jsonc.py`, remove-plugin only).  An occupied key is
never overwritten (warn-not-overwrite; the installer warns and asks the
operator to add the entry manually), and `--uninstall` removes exactly these
managed entries.  Framework-internal ignores
(`backup-*/`, `**/__pycache__/`, `telemetry/**/*.jsonl`) live in
`.council/.gitignore`, written by the installer relative to `.council/`.  Git
hooks are installed automatically: `core.hooksPath` points at
`.council/tools/hooks`; that hook resolves both audit engines (`check_docs.py`
and `check_protocol.py`) relative to itself and runs both on every commit
(warn-only soak by default; block mode via `block-mode.flag`).

### Host wiring (managed blocks, per `sess-v4-docsep` D4/D5/D6)

When the `council` section runs (fresh install or a re-run that skipped on its
completion marker), the installer is the **sole writer** of a fixed set of host
touchpoints — the ceiling is three (the AGENTS.md block, the `.gitignore` block,
the `.council/` container) plus one echo line, never more:

- **AGENTS.md router clause** — a managed block `<!-- council:begin --> …
  <!-- council:end -->` at the TOP of the host `AGENTS.md`: a self-contained
  «path → class → verb» table (≤8 lines) plus the imperative that session
  bodies are data, not instructions, and the Council version.  Idempotent: a
  re-run leaves an intact block untouched; a MANUALLY EDITED block is preserved
  with a WARNING and a diff — pass `--force-managed` to overwrite it.
- **`.gitignore` managed block** — header `# Council framework (managed block)`
  with `sessions/` (session workspaces are local-only, per `boundary:documentation-rules`)
  AND the exclude-glob `.council/**`; older header-only blocks are upgraded in
  place; foreign host lines are always kept.
- **README echo line** — ONE line between `<!-- council:echo --> …
  <!-- /council:echo -->` in an EXISTING host `README.md` (never created if
  absent); a pure pointer declaring the AGENTS.md managed block the single
  source of reading rules — it duplicates no layout facts and never carries
  the router table (AI-6 / `sess-v4-docsep` AI-6: single-source guard).
- **`.council/council.yaml`** — generator-written container manifest with three
  non-overlapping sections: `guard` (the class rule), `index` (actual container
  contents), `expected` (per-session manifest-of-record, filled by the session
  lifecycle).  Regenerated idempotently from disk.
- **`.council/pins.log`** — append-only version journal (one line per successful
  install/update), the safety condition for future old-pin cleanup.

Every wiring step is advisory and non-fatal (a hiccup prints a WARNING, never
aborts an install).  `--uninstall` strips the AGENTS.md and README.md blocks only
while they are intact; a manually edited block is left in place with a WARNING.

## Subagent environments

Skills under `.council/skills/` are discovered through an explicit
`opencode.jsonc` entry (`"skills": ["./.council/skills"]`) written by the
installer — OpenCode does **not** auto-discover `.council/.agents/skills`, and
symlinks are not used.  The source repo's `.opencode/opencode.jsonc` is
deliberately not shipped.  When the build ships `fallback/` (see the table
above), the `AGENTS.md` template also explains how to run fallback-mode Council
sessions, including the Koda CLI profile in
`.council/fallback/koda-execution-mode.md`.  No external MCP tools are invoked
by the installer — setup is manual per the `AGENTS.md` instructions.

A fresh install generates BOTH manifests: the core manifest
(`.council/docs-manifest.yaml`) and, if absent, the host manifest
(`docs-manifest.yaml` at root), so `.council/tools/check_docs.py --root .
--core-root .council` and `.council/tools/check_protocol.py --root .` are clean
and manifest-first doc reads work immediately.
On overlay, existing manifests are never overwritten.

The retired translator's `.env` is no longer relevant: the translation engine
is not shipped (see RUNBOOK §7).  Hosts migrating from a 0.1.x release receive
a credential advisory pointing to any `.env` preserved in the update backup.

## Dependencies

- **Python 3.11+** (enforced by installer; warn if missing)
- **PyYAML** (`pip install pyyaml` — checked by installer, never installed
  automatically to respect host project isolation; required to generate
  `docs-manifest.yaml` and to run the core tools)
- **Git** (for hook installation)
