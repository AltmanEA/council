# Council Distribution System
<!-- @id: D-V67WCNF1FH | @annotation: Zero-registry Council distribution: archive layout, init/overlay install, core-only updater with backup, retirement notes, acceptance criteria | @version: 1 | @status: draft | @changelog: applied b-b-2-d-v67wcnf1fh -->
id: council-distribution
Version: 0.2.0
Status: draft
Abstraction: protocol
changelog-path: CHANGELOGS/council-distribution.changes.md

---

## 1. Purpose
<!-- @id: E-H03YXHPG91 | @annotation: Propagate the framework downstream without package registries; supports init and overlay with independently updatable core -->

Define a zero-registry mechanism for propagating the Council framework
(documenter pipeline, consensus protocol, fallback orchestration) into
downstream projects.

Design constraints:
- No package registry (PyPI, npm, Docker Hub).
- Must support both new projects (`init`) and existing repositories (`overlay`).
- Core framework files must be independently updatable without touching
  project-specific content.
- Must operate in subagent-capable environments (OpenCode, Claude Code, etc.).

## 2. Architecture Overview
<!-- @id: E-BB34H1VQNJ | @annotation: Self-contained tar.gz layout: core/, templates/, install/update scripts, version and core-manifest files -->

Distribution is a self-contained archive assembled from the current checkout.

```
council-dist-<VERSION>.tar.gz
├── core/              → framework files (centrally owned, updated)
├── templates/         → project scaffolding (installed once, never overwritten)
├── install.sh         → init / overlay installer
├── update.sh          → core-only updater (copied into .council/ of host)
├── version.txt        → release identifier
└── core-manifest.txt  → authoritative list of core paths
```

### 2.1 File Classification
<!-- @id: E-6M50CCFCR8 | @annotation: Core (upstream-owned, updatable) versus templates (host-owned, never overwritten); spec-only content policy Option X -->

| Category | Examples | Ownership | Updated by `update.sh` |
|----------|----------|-----------|------------------------|
| **Core** | `tools/`, `.agents/`, `.opencode/agents/`, `docs/spec/documentation-rules/`, `docs/spec/documenter-service/`, `docs/spec/protocol-core/`, `docs/spec/glossary/`, `docs/spec/archive/index.md` (guard), `CHANGELOGS/` (seeds), `fallback/` | Council upstream | **Yes** |
| **Templates** | `AGENTS.md`, `docs/spec/project-concept/`, `CHANGELOGS/project-concept.changes.md` | Host project | **No** |

Rationale: normative rules, protocol definitions, and deterministic tooling
evolve centrally. Project identity (purpose, scenarios) is owned by the host
and must survive framework updates untouched.

Content policy (consensus `sess-dist-spec-guide-migration`, C-1, **Option X**):
the core ships the framework `docs/spec/` subset only; the Russian guides
under `docs/guide/` are not shipped to hosts. The path-prefix map used by the
build-time remap keeps an empty `docs/guide/` branch so a later Option-Y opt-in
(ship guides) is additive, not a rewrite. The former translation subsystem
(`vendor/techdoc-translator/`, `defaults/translation.lock`,
`docs/spec/translation-project/`) is no longer shipped (see §7).

---

## 3. Build Stage
<!-- @id: E-SGXXGVC5NG | @annotation: dist/build.sh: copy core and stubs, generate core-manifest.txt, host path remap, embed installer scripts -->

Command (from Council repository root):

```bash
bash dist/build.sh [VERSION]
```

Produces `dist/out/council-dist-<VERSION>.tar.gz`.

The builder:
1. Copies core paths verbatim from the working tree.
2. Copies template paths (neutral project-concept stub from `dist/stubs/`).
3. Generates `core-manifest.txt` — a flat list of every file under `core/`,
   relative to `core/`, with the `.council/` host prefix baked in. This
   manifest is the sole authority for what `update.sh` may overwrite.
4. Applies host transformations to staged copies: the service-contract
   cross-reference removal and the build-time path remap
   (`remap_host_paths.py`) that prefixes framework paths with `.council/` in
   `AGENTS.md.template` and the shipped skill files.
5. Embeds `install.sh` and `update.sh`.

---

## 4. Installation
<!-- @id: E-BNP57NWMY7 | @annotation: Grouping section for the init and overlay install flows -->

### 4.1 New Project (`init`)
<!-- @id: E-ZDWWZAY4PZ | @annotation: Fresh install: destructive core copy, templates only if absent, .council/ metadata and git hooks -->

```bash
tar xzf council-dist-X.Y.Z.tar.gz
cd council-dist
bash install.sh --target ../my-project \
                --mode init \
                --project-name "my-project"
```

Effects:
- `git init` if target is not already a repository.
- Core files copied into `<target>/.council/` (destructive: overwrites any
  existing file of the same name).
- Template files copied only if absent.
- Template personalization: `{{PROJECT_NAME}}` substituted; `.template`
  extensions stripped.
- `.council/` metadata directory created with `version.lock`,
  `core-manifest.txt`, and `update.sh`.
- `tools/install-hooks.sh` executed to set `core.hooksPath`.

### 4.2 Existing Project (`overlay`)
<!-- @id: E-TJZG90MJJH | @annotation: Merge install into existing repositories: core directories merged, existing files survive -->

```bash
cd my-existing-project
bash /path/to/council-dist/install.sh --target . \
                                      --mode overlay \
                                      --project-name "existing"
```

Effects:
- Core directories are **merged** into `.council/`, not deleted.
  Existing files survive.
- Templates are installed only if absent.
- All other steps identical to `init`.

---

## 5. Update Mechanism
<!-- @id: E-F6G4CCHVDF | @annotation: update.sh algorithm: manifest union, timestamped backup before writes, deletion of removed paths, invariants and host-transition notices -->

After installation, each host project carries a self-updater:

```bash
cd my-project
bash .council/update.sh /path/to/council-dist-X.Y.Z.tar.gz
```

Algorithm:
1. Read `.council/version.lock` and `.council/core-manifest.txt`.
2. Unpack the new archive to a temporary directory.
3. Create `.council/backup-<timestamp>/` containing every file listed in the
   union of old and new core manifests.
4. Iterate the union: for each path, copy from `new/core/` to host.
   If a path no longer exists in the new distribution, delete it from host.
5. Write new `version.lock`, `core-manifest.txt`, and refresh `update.sh`.
6. Print restore instructions (`cp -R .council/backup-.../* .council/`).

Safety invariants:
- **Never touches templates.** `AGENTS.md`, `docs/spec/project-concept/`,
  host changelogs, and all other template paths are outside updater scope.
- **Atomic by backup.** Every overwritten file exists in the timestamped
  backup directory before any write.
- **Idempotent.** Re-running the same version is a no-op (unless `--force`).

Host-transition notices (Spec+Guide migration, C-3):
- **Credential advisory:** when the update removes any path under
  `.council/vendor/techdoc-translator/` (retired translation engine), the
  summary prints an explicit note that a stored `.env` is preserved in the
  backup directory for the operator to move or destroy.
- **`[action required]` drift notice:** when the old core manifest contained
  `docs/en/` paths absent from the new one, the summary lists those paths so
  the operator re-checks hand-edited host files (AGENTS.md, custom skills).
  This is a notice, never a fail-stop gate.

---

## 6. Dependencies & Environment
<!-- @id: E-F4SENKBYFR | @annotation: Python/PyYAML/Git checks warn instead of installing; no skill registration or MCP invocation by the installer -->

| Dependency | Check | Action on missing |
|------------|-------|-----------------|
| Python 3.11+ | `python3 --version` | Warn; do not install automatically |
| PyYAML | `python3 -c "import yaml"` | Warn with `pip install pyyaml` hint |
| Git | `command -v git` | Warn; skip hook installation |

Subagent environment: the installer does **not** register skills or invoke
MCP tools. Setup instructions for the host's AI environment are printed in
post-install messages and reside in `AGENTS.md`.

---

## 7. Translation Engine — RETIRED
<!-- @id: E-NV77MWZHCG | @annotation: EN→RU engine retired by Spec+Guide consensi; vendored artifacts deleted, recovery via git history only -->

The EN→RU translation engine was retired by consensus
`sess-doc-redesign-spec-guide` (2026-11-27, Spec+Guide model): specs under
`docs/spec/` (English, authoritative) are not translated; Russian guides under
`docs/guide/` are derivative documents, not translations. The vendored engine
(`vendor/techdoc-translator/`), its pin (`defaults/translation.lock`), and the
translation contract spec (`docs/spec/translation-project/`) were removed from
the working tree (consensus `sess-fix-vendor-chain-delete`) and are no longer
shipped by the distribution (consensus `sess-dist-spec-guide-migration`, C-3).
Recovery of the retired artifacts is via git history only.

Hosts migrating from a 0.1.x distribution receive the two transition notices
described in §5 (credential advisory, `docs/en/` drift notice).

---

## 8. Integration with Documenter
<!-- @id: E-S2K9P53VPX | @annotation: Distribution is an implementation file outside Documenter scope; distributed docs stay manifest-tracked -->

The distribution system is an **implementation file** (per `AGENTS.md` §1.6)
and operates outside Documenter scope. However, the documents it distributes
(`docs/spec/...`) are manifest-tracked project documents.

When a host project edits its own `docs/spec/project-concept/index.md`, the
standard Documenter workflow applies: Documentation Worker skill,
`tools/check_all.py` audit, operator `approve`, single-commit bundling.

---

## 9. Future Extensions (non-blocking)
<!-- @id: E-Q5Q6SXX1RY | @annotation: Trigger/effort table for deferred extensions: template repo, cookiecutter, version pinning, delta updates, Option Y -->

| Extension | Trigger | Approximate effort |
|-----------|---------|------------------|
| GitHub Template Repository | Operator decision | Low: mirror `templates/` into a template repo |
| Cookiecutter variant | User demand for customization | Medium: interactive questions, filtered roles |
| Version pinning in `defaults/` | Multiple Council versions in use | Low: add `council.version` to `defaults/policy.yaml` |
| Delta-update (rsync-style) | Archive size grows | Medium: manifest + checksum based patch |
| Option Y (ship RU guides) | Switch-over decision (D3) | Medium: populate `docs/guide/` branch of the remap prefix map; build-time gate `spec_refs[].version` ≤ shipped spec version; closed guide subset or link sanitization |

---

## 10. Acceptance Criteria
<!-- @id: E-0CN5KTTEYH | @annotation: Verification checklist: build, init/overlay/update behavior, backup, warnings, absence of translation artifacts -->

- [ ] `bash dist/build.sh` produces a valid tar.gz.
- [ ] `install.sh --mode init` creates a runnable Council project.
- [ ] `install.sh --mode overlay` merges into existing repo without deleting
      existing files.
- [ ] `update.sh` upgrades core files and leaves templates untouched.
- [ ] Backup directory is created before any overwrite.
- [ ] Missing dependencies produce warnings, not fatal errors.
- [ ] Post-install messages guide the operator through next steps.
- [ ] Shipped archive contains no translation machinery (`vendor/`,
      `defaults/translation.lock`) and no legacy `docs/en/` corpus.
