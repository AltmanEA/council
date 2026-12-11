# Council Distribution Packager

Scripts to build, install, and update the Council framework in downstream
projects.

## Philosophy

- **No package registry.**  Distribution is a self-contained archive + shell
  scripts — the simplest possible contract.
- **Isolated install.**  The framework installs entirely under `.council/` of
  the host project; the host root contains only mandated wiring (`AGENTS.md`,
  the `opencode.jsonc` skills entry, `.opencode/agents/selector.md`, the host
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

Before shipping an archive after any change to `dist/*.sh`, run the smoke
test once:

```bash
bash dist/test-dry-run.sh          # exit 0 = install → update → restore → overlay OK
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
├── install.sh          # one-shot installer (init or overlay)
├── update.sh           # core-only updater (copied into .council/ of host)
├── RUNBOOK.md          # host-operator procedure (install/update/rollback/emergency)
├── version.txt         # release identifier
├── core-manifest.txt   # list of paths considered "core"
├── core/               # framework files (read-only reference)
│   ├── tools/
│   ├── .agents/
│   ├── .opencode/agents/
│   ├── docs/spec/documentation-rules/
│   ├── docs/spec/documenter-service/
│   ├── docs/spec/protocol-core/
│   ├── docs/spec/glossary/
│   ├── docs/spec/archive/index.md   # archive guard file only
│   ├── CHANGELOGS/            # seed changelogs for shipped core docs
│   └── fallback/            # conditional: shipped only when present in the build source (guarded copy_core); absent in Spec+Guide dev builds
└── templates/          # project-specific scaffolding
    ├── AGENTS.md.template
    ├── docs/spec/project-concept/
    └── CHANGELOGS/project-concept.changes.md
```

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
> `AGENTS.md.template` and the shipped `SKILL.md` files (documentation,
> selector) plus `.opencode/agents/selector.md` are verbatim source-repo
> copies whose paths (`tools/`, framework `docs/spec/<id>/`, `.agents/skills/`,
> `fallback/`) do not resolve on a host where the framework is isolated under
> `.council/`.  The remap prefixes every framework path with `.council/`, maps
> `.agents/skills/` to the installer's `.council/skills/` location, adds
> explicit `--root .` (`--core-root .council` for `check_all`) to audit/manifest
> commands (the tools' default root is their own parent, i.e. `.council/`), and
> appends a layout note to `AGENTS.md.template`.  The prefix map is bifurcated
> (`docs/spec/`: shipped ids; `docs/guide/`: empty under Option X, preserved for
> a future Option-Y opt-in).  Host-owned paths (host `docs/spec/<id>/`, root
> `docs-manifest.yaml`, `CHANGELOGS/`) stay unprefixed.  Without this transform
> host agents conclude that `tools/` and `documentation-rules/` are missing and
> attempt to hand-write the manifest.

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

## Update core framework later

```bash
cd my-project
bash .council/update.sh /path/to/council-dist-1.1.0.tar.gz
```

`update.sh` iterates the **union** of the host's `.council/core-manifest.txt`
and the new archive's manifest: entries present in the new archive are
updated; entries listed in the host manifest but absent from the new release
are **removed** (`[removed]`, with a restore path shown).  Project-specific
templates are never touched.  A timestamped backup is made in
`.council/backup-<timestamp>/` before any overwrite or removal.

## What gets installed

All framework files install under `.council/` (isolated layout, per consensus
`sess-dist-isolated-install-2026-11-22`); only the last four rows touch the host
root, and they are the mandated wiring.

| Component | Source | Updated by `update.sh` | Purpose |
|-----------|--------|------------------------|---------|
| `.council/tools/` | `core/tools/` | **Yes** | Deterministic audit, manifest |
| `.council/skills/` | `core/.agents/skills/` | **Yes** | Skill contracts (registered in `opencode.jsonc`; re-mapped from `.council/.agents/skills` at install and after every update) |
| `.council/docs-manifest.yaml` | generated at install | **No** | Core manifest, generated by `.council/tools/gen_manifest.py --root .council --write` |
| `.council/docs/spec/documentation-rules/` | `core/` | **Yes** | Normative documentation rules |
| `.council/docs/spec/documenter-service/` | `core/` | **Yes** | Documenter specification & impl guide |
| `.council/docs/spec/protocol-core/` | `core/` | **Yes** | Council consensus protocol (roles, phases, escalation) |
| `.council/docs/spec/glossary/` | `core/` | **Yes** | Framework glossary (host project may extend via its own docs) |
| `.council/docs/spec/archive/index.md` | `core/` | **Yes** | Archive guard file (history-only convention marker) |
| `.council/CHANGELOGS/` (seeds) | `core/` | **Yes** | Seed changelogs referenced by shipped core docs' frontmatter |
| `.council/fallback/` | `core/` | Conditional | Fallback-mode procedure; shipped only when `fallback/` is present in the build source tree (guarded `copy_core`). Spec+Guide builds from the dev workspace ship without it — run council sessions per `.council/docs/spec/protocol-core/index.md` |
| `.opencode/agents/selector.md` | `core/` | **Yes** (root) | Model-neutral selector subagent; host keeps its own model/provider config |
| `AGENTS.md` | `templates/` | **No** (root) | Host-project agent instructions (derived from template) |
| `docs-manifest.yaml` (root) | generated at install | **No** | Host manifest, generated by `.council/tools/gen_manifest.py --root <target> --write` if absent; existing host manifest is kept |
| `docs/spec/project-concept/` (root) | `templates/` | **No** | Host project description & principles |
| `CHANGELOGS/project-concept.changes.md` (root) | `templates/` | **No** | Seed changelog for the project-concept doc |

> Not shipped (Spec+Guide, Option X): RU guides under `docs/guide/` and the
> retired translation subsystem (`vendor/techdoc-translator/`,
> `defaults/translation.lock`, `docs/spec/translation-project/`).

Host-root wiring beyond the templates above: the installer creates or merges
`opencode.jsonc` with `"skills": ["./.council/skills"]` (a host config without a
`skills` key is never rewritten — the installer warns instead) and appends an
idempotent managed block to `.gitignore` (`sessions/` — session workspaces are
local-only, per `documentation-rules`).  Framework-internal ignores
(`backup-*/`, `**/__pycache__/`, `telemetry/**/*.jsonl`) live in
`.council/.gitignore`, written by the installer relative to `.council/`.  Git
hooks are installed automatically: `core.hooksPath` points at
`.council/tools/hooks`, and that hook resolves `check_all.py` relative to
itself.

## Subagent environments

Skills under `.council/skills/` are discovered through an explicit
`opencode.jsonc` entry (`"skills": ["./.council/skills"]`) written by the
installer — OpenCode does **not** auto-discover `.council/.agents/skills`, and
symlinks are not used.  The shipped `.opencode/agents/selector.md` registers the
selector subagent at its harness-fixed location without overriding the host's
model/provider configuration — the source repo's `.opencode/opencode.jsonc` is
deliberately not shipped.  When the build ships `fallback/` (see the table
above), the `AGENTS.md` template also explains how to run fallback-mode Council
sessions, including the Koda CLI profile in
`.council/fallback/koda-execution-mode.md`.  No external MCP tools are invoked
by the installer — setup is manual per the `AGENTS.md` instructions.

A fresh install generates BOTH manifests: the core manifest
(`.council/docs-manifest.yaml`) and, if absent, the host manifest
(`docs-manifest.yaml` at root), so `.council/tools/check_all.py --root .
--core-root .council` is clean and manifest-first doc reads work immediately.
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
