# Council Host Runbook

Operational procedure for installing and maintaining the Council framework in a
host project via the `dist/` channel. This runbook is the single operational
reference for the host operator; read it before the first install.

Framework model (per `sess-tooling-separation-2026-11-22`): the source repo
develops tools **edit-in-place**; a host project receives a **pinned snapshot**
of a tagged release via `dist/`. The host never edits Council (core) files in
place — improvements go through the source repo and arrive with the next update.

> **Distribution model (since council-dist 0.2.0):** the channel ships the
> Spec+Guide framework corpus under `.council/docs/spec/` (consensus
> `sess-dist-spec-guide-migration`, Option X). Russian guides under
> `docs/guide/` are **not yet shipped** to hosts. The EN→RU translation
> subsystem (vendored `techdoc-translator/`, `defaults/translation.lock`) is
> retired and no longer ships — see §7. Hosts updating from a 0.1.x release
> receive a credential advisory and a `docs/en/` drift notice (see §4).

Isolated layout (consensus `sess-dist-isolated-install-2026-11-22`): the entire
framework lives under the host's `.council/` directory. The host root contains
only mandated wiring — `AGENTS.md`, the `opencode.jsonc` skills entry,
the host `docs-manifest.yaml`, and a managed
`.gitignore` block (`sessions/`).  Framework-internal ignores (backups,
bytecode, telemetry) live in `.council/.gitignore`.
No symlinks are used anywhere.

---

## 1. Before installing: choose the mode

| Situation | Mode |
|-----------|------|
| New, empty directory for the host project | `init` |
| Existing project directory (code/docs already there) | `overlay` |

- `init` creates the project skeleton, runs `git init` if needed, installs core + templates.
- `overlay` adds Council **without overwriting existing files** (`SKIP (exists)`
  lines in the output are normal — but review them to confirm the templates you
  expected actually got installed).

Checklist: new directory → `init`; existing project → `overlay`.

## 2. Install

From the unpacked distribution directory:

```bash
tar xzf council-dist-<VERSION>.tar.gz
cd council-dist
bash install.sh --target /path/to/host --mode <init|overlay> --project-name <name>
```

Git hooks are installed automatically by `install.sh` when git is available
(`core.hooksPath` → `.council/tools/hooks`).  To (re)install manually:

```bash
cd /path/to/host
bash .council/tools/install-hooks.sh .council/tools/hooks
```

Expected output checks:
- `Verifying vendored bundle against bundle.lock ...` + `[bundle] vendor
  hashes verified` — fail-closed gate BEFORE any section runs; it verifies
  the docassist wheel hash and the `vendor/council-docs/` and
  `vendor/council-impl/` tree digests; a `mismatch` error aborts the install
  with nothing written (re-copy the archive);
- `Locked version: <VERSION>` — this is the pinned version;
- `Core manifest: N files` (entries carry the `.council/` prefix);
- `Updater copied to .council/update.sh`;
- `[section docshome]` lines when the bundle ships (the documentation skill,
  writer cluster, document audit engine, bump classifier and shared helpers
  install from `vendor/council-docs/` into
  `.council/skills/documentation/` and `.council/tools/`, then both manifests
  are generated); `[section implhome]` lines when the bundle ships (the
  implementation and decomposition skills install as-is from
  `vendor/council-impl/` into `.council/skills/implementation/` and
  `.council/skills/decomposition/` after the `metadata.version` cross-check
  against the lock skill pins); `[section docassist]` lines when the bundle
  ships (the docassist wheel installs into the dedicated `.council/venv`);
  sections
  already complete print `skipping` (completion markers under
  `.council/.install/` make a re-run idempotent — re-running `install.sh` is
  the recovery path);
- `generated .council/docs-manifest.yaml (core)` and `generated host
  docs-manifest.yaml` (or `already exists — kept host version` on overlay) —
  without them the Documentation Worker and the audit engines (`check_docs.py`, `check_protocol.py`) cannot run;
- `[opencode] created opencode.jsonc` (or `merged skills into …`) — registers
  `.council/skills` with OpenCode; an occupied key is never silently
  rewritten — the installer WARNINGs and asks you to add the entry manually;
- `Syncing host wiring ...` + `  [managed] …` / `  [council.yaml] generated
  (N entries)` — the AGENTS.md router-clause block, the README echo line, the
  `.gitignore` block (`sessions/` + `.council/**`), `.council/pins.log` and
  `.council/council.yaml` (managed touchpoints per `sess-v4-docsep`; ceiling
  3 + echo).  A manually edited AGENTS.md block is KEPT with a WARNING and a
  diff — overwrite deliberately with `--force-managed`; stale materialized
  engine dirs under `.council/engine/` (any dir other than the live
  `DIST_VERSION`, only when it carries `DIST-SOURCE`) are pruned journalling
  one `prune-engine` line into `.council/pins.log` first (AI-5; no-op while
  no engine is deployed — D2);
- the **Where is Council?** box — docs, tools, skills and updater locations;
- PyYAML missing → WARNING with the list of broken tools; install it
  (`pip install pyyaml`) before running any `.council/tools/*.py`.

Run the host audit with both roots:

```bash
python3 .council/tools/check_docs.py --root . --core-root .council
python3 .council/tools/check_protocol.py --root .
```

The `host-boundary` rule group audits the `.council/` boundary itself
(engine markers, `council.yaml` index↔disk, pins.log↔version.lock, the
AGENTS.md managed block's minimum content): advisory-only, findings address
you as the local host operator — rerun the installer to repair materialized
artifacts (`--force-managed` only when the AGENTS.md block was edited by
mistake). Filter it alone with `--rule host-boundary`.

Council sessions may be run with Koda CLI instead of OpenCode named subagents:
when the build ships `fallback/` (see `README.md`), use the execution profile in
`.council/fallback/koda-execution-mode.md` (verified on
koda 1.3.5). The Koda IDE plugins from kodacode.ru are not part of this
framework — the integration point is the `koda` CLI.

If `install.sh` itself goes wrong (init mode wrote files): the host is a git
repo — commit early and recover with `git checkout` / `git revert`. There is no
install-time backup otherwise.

## 3. Check the installed (pinned) version

```bash
cat .council/version.lock          # e.g. "v0.1.0" — do not edit manually
```

`.council/version.lock` is written by `install.sh`/`update.sh` from the release's
`version.txt`. A version starting with `dev-` means the archive was built
without a git tag — it is a test build, do not keep it on a host
(see `dist/README.md` §Releasing).

Version awareness policy (MVP): the operator checks versions manually.
After an update the summary block prints the new version; to see what is newer,
look at the source repo git log / changelogs. There is no subscription or push
notification — the host operator decides when to update.

## 4. Update

Copy **both** files from the build machine (same directory):

- `council-dist-<NEW-VERSION>.tar.gz`
- `SHA256SUMS`

Then, from the host project root:

```bash
bash .council/update.sh /path/to/council-dist-<NEW-VERSION>.tar.gz
```

Behaviour:
- **Bundle integrity (fail-closed):** the archive's vendored bytes are
  re-verified against its embedded `bundle.lock` first — identical gate to
  install. A `mismatch` aborts the update before anything is written.
- **Integrity:** if `SHA256SUMS` sits next to the archive, the checksum is
  verified automatically before unpacking. On mismatch the update aborts —
  re-copy both files. If the file is missing, a loud WARNING is printed;
  treat that as a procedural error, not a warning to ignore.
- **PyYAML:** update aborts with ERROR if PyYAML is missing (core tools would
  be broken after the update).
- **Backup:** every core file is copied to `.council/backup-<timestamp>/`
  before being overwritten.
- **Sections:** bundle sections (`docshome`, `implhome`, `docassist`) are
  re-installed only where their completion markers were present (idempotent
  per-section re-install); the host `.council/bundle.lock` is refreshed.
- **VA1 document-home migration (2026-12-31):** a host installed before the
  `docshome` section existed (pre-VA1: documentation skill and writer cluster
  shipped in core) loses those old core paths through the manifest-union
  `[removed]` cycle and gets the `15-docshome` section installed once by the
  same update from `vendor/council-docs/` — the pin-delivered copies land in
  `.council/skills/documentation/` and `.council/tools/`; no manual step.
- **VB implementation-home migration (2026-12-31):** a host installed before
  the `implhome` section existed (pre-VB: implementation and decomposition
  skills shipped in core) loses those old core paths through the
  manifest-union `[removed]` cycle and gets the `16-implhome` section
  installed once by the same update from `vendor/council-impl/` — the
  pin-delivered copies land in `.council/skills/implementation/` and
  `.council/skills/decomposition/`; no manual step.
- **Retired opencode-aside removal (track 0′, 2026-12-31 — pattern
  `TRANSLATOR_REMOVED`):** a legacy host that still carries the retired aside
  section (its managed plugin registration in `opencode.jsonc`, the vendored
  `.council/vendor/opencode-aside/` tree, or `.council/.install/aside.complete`)
  is migrated in place by the same update: the managed registration is
  stripped (foreign config entries untouched), the vendor tree and marker are
  removed, and a `NOTE: the retired opencode-aside section was removed from
  this host` line prints.  This is a notice, never a fail-stop.  To migrate
  without a new archive, do the same three steps by hand: delete the
  `{"package": "./.council/vendor/opencode-aside/plugin/aside", …}` plugin
  entry from `opencode.jsonc`, `rm -rf .council/vendor/opencode-aside`, and
  `rm -f .council/.install/aside.complete`.
- **Removals:** files that were core in the old release but are absent from
  the new one are deleted — each deletion prints the preserved backup path.
  Read the `[removed]` lines; they are not silent.  Manifest entries carry the
  `.council/` prefix; backups store them with the prefix stripped (so the
  backup tree looks like `.council/backup-<timestamp>/tools/...`).
- Templates (`docs/spec/project-concept`, host `CHANGELOGS`, host `AGENTS.md`,
  host `docs-manifest.yaml`, …) are never touched.  After every update the
  installer-side skills mapping is refreshed (`.council/.agents/skills` →
  `.council/skills`) so the OpenCode-registered skills copy never goes stale.
- **Host coding rules:** the seeded `HOST-CODING-RULES.md` at the host root is
  host-owned — `update.sh` never overwrites or removes it.  To reseed, delete
  the file AND the section marker (`.council/.install/council.complete`) and
  re-run `install.sh` — or copy fresh content from the archive's
  `host-rules/hosts/<project>.md`.
- **Spec+Guide transition notices (0.1.x → 0.2.0):** when the update removes
  any path under `.council/vendor/techdoc-translator/` (the retired translation
  engine), a one-line **credential advisory** prints, pointing to the `.env`
  preserved under `.council/backup-<timestamp>/vendor/techdoc-translator/` for
  you to move or destroy.  When the old core manifest carried `docs/en/` paths
  the new release no longer ships, an **`[action required]`** banner lists them
  so you re-check hand-edited `AGENTS.md` / custom skills for stale references.
  Both are notices, not failures — the update completes normally.

### Version compatibility

`council-dist` 0.2.0 is the first Spec+Guide release (framework corpus under
`.council/docs/spec/`, no translation engine). Hosts pinned at any 0.1.x build
update cleanly: the version differs, so `update.sh` does not hit the
equal-version skip, and the transition notices above fire once. There is no
backward path from 0.2.0 to a 0.1.x archive that assumes the old `docs/en/`
core layout — downgrade only via the §5 rollback to the update's own backup.

## 5. Rollback

After a bad **update** — restore the backup taken by `update.sh` (printed at
the end of its run):

```bash
cp -R .council/backup-<timestamp>/* .council/
```

The same command is stored in `restore-instructions.txt` inside the backup
directory and printed by `update.sh` at completion.

Alternatively, re-apply the **previous** archive from the backup dir with the
updater itself (re-runs the manifest logic instead of a raw copy):

```bash
bash .council/update.sh <path-to-old>/council-dist-<OLD-VERSION>.tar.gz --force
```

Then commit the restoration in the host repo.

## 6. Emergency: an updated core file breaks the host

Procedure (documented deviation from pinned mode):

1. Restore from the latest backup (section 5).
2. If a hotfix is unavoidable to keep working, edit the file in place and
   commit it in the host repo **with a note in the commit message** that this
   is a temporary deviation from pinned mode.
3. Land the real fix in the source repo, release a new tag, and update the
   host normally. The next update overwrites the emergency edit.

## 7. Translation (EN→RU) — REMOVED (superseded by the Spec+Guide model)

> **Retired:** the EN→RU translation engine was superseded by the Spec+Guide
> documentation model (consensus `sess-doc-redesign-spec-guide`): `docs/spec/`
> specs (English) are authoritative and are **not translated**; `docs/guide/`
> guides (Russian) are derivative documents, not translations. The vendored
> copy (`.council/vendor/techdoc-translator/`) and `defaults/translation.lock`
> were deleted from the working tree (consensus `sess-fix-vendor-chain-delete`,
> fix-list L25) and are no longer shipped (consensus
> `sess-dist-spec-guide-migration`, C-3, council-dist 0.2.0). Recovery of the
> retired artifacts is via git history only. The core framework (docs, audit,
> manifest) does not use translation.
>
> Normative reference: `docs/spec/planned-architecture/council-distribution.md`
> §7 (spec `council-distribution`).

## 8. Telemetry (opt-in)

The Council framework includes a local, opt-in diagnostics collector
(`.council/tools/collect_telemetry.sh`). No data is collected or transmitted by
default.

### Enable

```bash
bash install.sh --target <dir> --mode init --project-name <name> --enable-telemetry
```

This creates `.council/telemetry.yml` with `enabled: true` and sets up
`diagnostics/` and `metrics/` directories.

### Collected / Not collected

| Item | Collected? |
|------|------------|
| Error records (JSONL) in `diagnostics/` | Yes, when enabled and fed via `--collect` |
| Record count and categories via `--inspect` | Yes (summary only) |
| Bundled export via `--bundle` | Yes (manual, gzip-tar to stdout) |
| Source code, env vars, prompts | No — never transmitted |
| API keys / tokens | No — redacted to `[REDACTED]` |
| Private/loopback IPs | No — redacted to `[local]` |
| Public IPs | No — redacted to `[external]` |

### Opt-out

Create the file `.council/opt-out-telemetry` to prevent all collection:

```bash
touch .council/opt-out-telemetry
```

### Commands

```bash
bash .council/tools/collect_telemetry.sh --collect   # read JSONL from stdin, write to diagnostics/
bash .council/tools/collect_telemetry.sh --inspect   # print summary only
bash .council/tools/collect_telemetry.sh --bundle    # write gzip-tar bundle to stdout
bash .council/tools/collect_telemetry.sh --read <bundle>  # list files from a bundle
```

### Update survival

Telemetry data lives in the host-owned `.council/telemetry/` directory, outside
the core manifest. It survives `update.sh` operations — `update.sh` only manages
core framework files.

### No data leaves the host

- The collector is local and manual; there is no daemon, no network, no TLS.
- `check_docs.py` / `check_protocol.py` do not initiate telemetry collection.
- The collector is not git-aware — it never touches `.git/` or registers hooks.
- Sampling and scientific validity are the researcher's task, not the
  collector's.

## 9. Test run before the first real host

From the source repo:

```bash
bash dist/test-dry-run.sh          # exit 0 = 16-stage acceptance gate (A1–A11) passed
```

The 16-stage gate covers: build + sums (A1), init install into an empty host,
update with checksum verification, `[removed]` branch + backup restore, tamper
detection, overlay install + broken-install precheck, fail-closed vendor↔lock
refusal (A1′), relative managed config entry + foreign-plugins preserved + no
retired aside written (A2′), idempotent re-run (A4), fail-closed abort +
`--components` consistency + retired-aside removal on update (A5′),
three-world uninstall (A7), two-machines rule (A8), rebuild determinism (A9),
host-rules seed + byte-survival, document-home pin delivery + core exclusion +
tampered tree refusal (A10), implementation-home pin delivery + core exclusion
+ tampered tree/version-pin refusal (A11).  Run it after any change to `dist/*.sh`,
before shipping an archive to a real host.  Smoke builds go to a private temp
dir via `COUNCIL_OUT_DIR` — the run never touches release artifacts staged in
`dist/out/` (BLG-sess-v3--18).

## 10. First release (source repo side)

The pinned channel is anchored to git tags. The first release is tagged
`v0.1.0`:

```bash
git tag v0.1.0
bash dist/build.sh                 # picks VERSION from the tag
```

Bare `build.sh` now **requires an exact tag** on the current commit
(`git describe --tags --exact-match`); on an untagged commit it exits 1 with
a `FATAL` message on stderr.  For non-release builds (e.g. CI, dry-run),
pass `VERSION` explicitly:

```bash
bash dist/build.sh dev-custom-version   # explicit VERSION — no tag required
```

`bash dist/build.sh --relock` refreshes `bundle.lock` from the highest `v*`
tags of the two upstream repos — council-docs (`COUNCIL_DOCS_REPO`, default
`../council-docs`; also the source of the DocAssist wheel, rebuilt offline
from the same tag) and council-impl (`COUNCIL_IMPL_REPO`, default
`../council-impl`; the opencode-aside component was retired, track 0′).  The
lock carries ten keys: `council_docs_tag`, `council_docs_commit`,
`council_docs_tree_sha256`, `council_docs_docassist_wheel`,
`council_docs_docassist_wheel_sha256`, `council_impl_tag`,
`council_impl_commit`, `council_impl_tree_sha256`,
`council_impl_skill_implementation`, `council_impl_skill_decomposition`; it
is committed together with the release.  A dirty or incomplete lock is FATAL —
see `docs/spec/planned-architecture/council-distribution.md` §2.2 (spec
`council-distribution`).

See `dist/README.md` §Releasing.

## 11. Uninstall (three worlds)

```bash
cd /path/to/council-dist
bash install.sh --target /path/to/host --uninstall
```

The uninstall contract reverses exactly the three worlds the installer
owns (spec `council-distribution` §4.6):

1. **Config** — managed entries removed from `opencode.jsonc` (legacy aside
   `plugins` entry if still present on a pre-0′ host, legacy
   `./.council/skills` skills entry).  Foreign entries
   are never touched; a foreign entry surviving uninstall is expected.
   Host-wiring managed blocks are also stripped here: the AGENTS.md
   `council:begin/end` router clause and the README `council:echo` region are
   removed **only while intact** (byte-equal to the installer's render —
   compared via `.council/managed-block.md` before `.council/` is moved); a
   manually edited block is LEFT in place with a WARNING naming the file, so
   host edits are never destroyed silently.
2. **Python** — the dedicated `.council/venv/` is deleted.  The host's own
   python environment was never touched by the installer, so there is
   nothing to restore there.
3. **`.council/`** — renamed to `.council.uninstalled-<epoch>` (a backup,
   never deleted in place; the operator may move or destroy it later).

A failure in any world prints a WARNING and the command exits non-zero;
fix the cause and re-run — uninstall is idempotent.  A successful uninstall
leaves no rollback stashes (rollback material lives outside `.council/` only
until success).  Host-owned templates (`AGENTS.md`, `docs/spec/project-concept/`,
host manifests and changelogs) are **not** part of the contract — they are
host files; remove them via the host repo's own history if desired.

## 12. Host-project knowledge acquisition (Host B)

Host-session roles may contribute host-specific knowledge facets; no new code
runs on the host and the `.council/` container stays read-only. Every host
action has one owner line below — an action without its line is forbidden
(consensus `sess-v5-role-knowledge-acquisition` §4c; consensus
`sess-v5-role-knowledge-web-acquisition` B2):

| Action | Owner line (what to do) |
|---|---|
| Facet birth | The host-session role agent writes the facet file under `<host-repo>/knowledge/<role>/` — in the host git project, OUTSIDE `.council/` (path primacy; the container is installer-only). |
| Profile tail | Take `profile: <host>` from `.council/council.yaml` (guard section, installer-managed; reading the container is allowed, never edit it). Never type the host value by hand. |
| Promotion shim | Send the finding to Council through the single channel: `tools/extract_project_findings.py` with the mandatory `profile: <host>` tail; a record without a valid tail is refused by construction. |
| No backflow | Council → host backflow is forbidden; host approvals have no force for Council. All host-originated entries pass the existing promotion gate (cap ≤3, verbatim block); quarantine `unverified-source` is the default, removed only by an in-chat approve of the Council operator naming the object. |

Host approvals never carry authority for Council; the only Council approval
lives in the Council operator's in-chat thread.
