# Project Boundaries and Inter-Home Contract

id: project-boundaries
Version: 0.5.0
Status: active
Abstraction: protocol
references: [council-distribution, operator-communication, council-workspace]
changelog-path: CHANGELOGS/project-boundaries.changes.md

---

## 1. Purpose and Scope

This document is the single owner of the ownership boundary and the inter-home
contract of the three Council projects: the Council repository itself, the
document home `council-docs`, and the implementation home `council-impl`. It
states what each party owns, which artifacts cross the boundary, and how the
seam is pinned and verified.

Out of scope: archive layout, build, install, update and uninstall mechanics
and release acceptance (owned by `council-distribution`); the contents of the
home corpora; host-local parameters. Lock values (tags, commits, digests,
versions) live only in `dist/bundle.lock`; this specification names the keys
and their semantics, never their values.

## 2. Parties and Terminology

- **Council** — owner of the framework specifications and canon corpus, the
  distribution (`dist/`), and the protocol audit engine.
- **Document home (`council-docs`)** — independent repository; owner of the
  documentation skill, the documentation canon (documentation rules, Documenter
  specification and implementation guide, format library, document-domain
  glossary), the corpus writer cluster, the document audit engine, the bump
  classifier, the shared text helpers, the DocAssist package, and its own
  corpus and decomposition.
- **Implementation home (`council-impl`)** — independent repository; owner of
  the implementation and decomposition skills, their prose tests and helpers,
  and its own corpus and decomposition.
- **Host** — a consumer project installed from the Council distribution;
  owns `council.local.yaml`, host-rules, whitelist and brief parameters.
- **Shipped subset** — the home paths exported into the distribution bundle
  for a given home.

## 3. Ownership Matrix

| Artifact | Owner | Home path | Delivery |
|---|---|---|---|
| Documentation skill (`documentation`) | `council-docs` | `.agents/skills/documentation/` | `15-docshome` → `.council/skills/documentation/` |
| Documentation rules, Documenter specification and implementation guide | `council-docs` | `council-docs/docs/spec/documentation-rules/`, `council-docs/docs/spec/documenter-service/` | exported from the pinned home tag into host core docs; by reference via boundary handles |
| Document-format library and document-domain glossary | `council-docs` | `council-docs/docs/spec/document-format-library/`, `council-docs/docs/spec/glossary/` | home corpus; by reference via boundary handles |
| Documentation writers (`header_geometry`, `docmeta`, `gen_manifest`, `bump_version` + `*_lib`), document audit engine (`check_docs.py` + `check_docs_lib`), bump classifier (`classify_bump.py` + `classify_bump_lib`), shared text helpers (`tests_helpers.py` + `tests_helpers_lib`) and audit-contract inventory validator | `council-docs` | `tools/` | writer/engine/classifier/helper subset via `15-docshome` → `.council/tools/` and reverse delivery; inventory validator stays in the home |
| DocAssist package (`docassist/`, `tests/docassist/`, `pyproject.toml`) | `council-docs` | repository root | wheel rebuilt offline from the home tag; `20-docassist` → `.council/venv` |
| Implementation and decomposition skills | `council-impl` | `.agents/skills/{implementation,decomposition}/` | `16-implhome` → `.council/skills/`; reverse delivery to Council dev workspace |
| Shared operator standard: operator principles, ambiguity handling, operator communication, Approval Card, approve grammar | Council | `docs/spec/operator-communication/` | core docs shipment; by reference only |
| Council workspace and regulation conventions (fallback scope, migration protocol, engine links, guarantee marking) | Council | `docs/spec/council-workspace/` | core docs shipment; by reference only |
| Protocol audit engine and pre-commit hook (`check_protocol.py`, pre-commit hook) | Council | `tools/` | core shipment (protocol engine, hook) |
| Framework canon corpus (`docs/spec/*`), distribution (`dist/`) | Council | repository | core shipment per `council-distribution`; host core docs also include the documentation canon exported from the document-home pin |
| Council decomposition data | Council | `decomposition/` | input to the decomposition skill; data of Council, not home code |
| Home corpus, manifest, changelog, home decomposition | each home | `docs/`, `docs-manifest.yaml`, `CHANGELOGS/`, `decomposition/` | home-local |
| Host parameters | host | `council.local.yaml`, host-rules, whitelist, brief parameters | host-local |

## 4. Contract Surfaces

### 4.1 Shipped Subsets

- `council-docs`: `.agents/skills/documentation`,
  `tools/header_geometry.py` + `tools/header_geometry_lib`,
  `tools/docmeta.py` + `tools/docmeta_lib`,
  `tools/gen_manifest.py` + `tools/gen_manifest_lib`,
  `tools/bump_version.py` + `tools/bump_version_lib`,
  `tools/check_docs.py` + `tools/check_docs_lib`,
  `tools/classify_bump.py` + `tools/classify_bump_lib`,
  `tools/tests_helpers.py` + `tools/tests_helpers_lib` (the `SKILL.md` is
  host-remapped at build time). Separately, the documentation canon (the
  `documentation-rules` and `documenter-service` directories of the document
  home, with their changelogs) is exported at build time from the same pinned
  home tag into the host core documentation corpus; it is never tracked in
  Council.
- `council-impl`: `.agents/skills/implementation`,
  `.agents/skills/decomposition` (as-is; no host remap).
- The DocAssist wheel is rebuilt offline from the pinned `council-docs` tag;
  its file name and hash are pinned in the lock group.

### 4.2 Pin Representation

`dist/bundle.lock` pins each home in a lock group, ten keys in total:

- document home: `council_docs_tag`, `council_docs_commit`,
  `council_docs_tree_sha256`, `council_docs_docassist_wheel`,
  `council_docs_docassist_wheel_sha256`;
- implementation home: `council_impl_tag`, `council_impl_commit`,
  `council_impl_tree_sha256`, `council_impl_skill_implementation`,
  `council_impl_skill_decomposition`.

The tree digest seals exactly the shipped subset with the deterministic
algorithm in `dist/build.sh`; the two skill-version keys pin the
`metadata.version` values of the implementation skills. The lock is refreshed
only by `dist/build.sh --relock`; missing, incomplete or stale pins are fatal.

### 4.3 Host Delivery

The installer delivers the pinned artifacts through independent sections:
`15-docshome` (documentation skill, writer cluster, document engine, bump
classifier, shared text helpers; generates both manifests), `16-implhome` (both
skills; cross-checks versions against the lock), `20-docassist` (the wheel into
the dedicated `.council/venv`, offline). Host core docs carry the Council docs
and the canon exported from the document-home pin; before any section runs,
vendored bytes are verified fail-closed against `bundle.lock`.

### 4.4 Reverse Pin Delivery

Council consumes the same pins in its development workspace. `tools/sync_docshome.sh`
materializes the unremapped document-home subset (writers, document audit engine,
bump classifier, shared text helpers, documentation skill) into gitignored `tools/`
and `.agents/skills/documentation/`; `tools/sync_implhome.sh` materializes the
implementation-home subset into gitignored `.agents/skills/implementation/` and
`.agents/skills/decomposition/`. Both verify the tag commit, the shipped-tree
digest and (for the implementation home) the two skill versions fail-closed;
`--check` verifies without writing. `check_protocol.py` imports the delivered
helpers, `classify_bump.py` arrives by the same pin, and the pre-commit hook runs
both engines, each importing its delivered path; a missing materialization fails
closed with a remediation hint. Council holds no tracked local copies of
home-owned skills, writers or the classifier.

### 4.5 Canon by Reference

The shared operator standard (operator principles, ambiguity handling,
operator communication, the Approval Card template and the approve grammar) is
owned by Council in `operator-communication`. The documentation rules, the
Documenter specification and implementation guide, the document-format library
and the document-domain glossary are owned by the document home `council-docs`.
The document audit engine (`check_docs.py`), the bump classifier
(`classify_bump.py`), the documentation writers and the shared text helpers are
document-home-owned; the protocol audit engine (`check_protocol.py`) and the
Council workspace conventions (`council-workspace`) are Council-owned. Homes and hosts link to these artifacts
only through the handles of §4.6 and never restate, fork or replace their
bodies; no home builds its own approval channel, card form or duplicate engine;
the document home owns the document engine, Council owns the protocol engine,
and the Council pre-commit hook runs both.

### 4.6 Cross-Project Reference Registry

Every reference between projects goes through this specification. An artifact
that another project may cite has a **handle** in the registry below. Governed
documents cite own-project artifacts by local path or canonical identifier and
other projects' artifacts only by the handle (`boundary:<handle>`) plus an
optional section anchor. A repository-relative path into another project is
forbidden in governed documents; this specification itself may be cited as
`boundary:project-boundaries`.

| Handle | Owner | Owner-relative path | Delivery / pin |
|---|---|---|---|
| `project-boundaries` | Council | `docs/spec/project-boundaries/index.md` | core docs; the single public boundary |
| `operator-communication` | Council | `docs/spec/operator-communication/index.md` | core docs shipment; by reference only |
| `council-workspace` | Council | `docs/spec/council-workspace/index.md` | core docs shipment |
| `council-glossary` | Council | `docs/spec/glossary/index.md` | core docs shipment |
| `project-concept` | Council | `docs/spec/project-concept/index.md` | core docs/templates |
| `selector` | Council | `docs/spec/selector/index.md` | Council corpus; by reference |
| `audit-engine` | Council | `tools/check_protocol.py` (+ `tools/check_protocol_lib/`) | core shipment (protocol engine) |
| `document-audit-engine` | `council-docs` | `council-docs/tools/check_docs.py` (+ `tools/check_docs_lib/`) | `15-docshome`; reverse delivery; `council_docs_*` |
| `documentation-helpers` | `council-docs` | `council-docs/tools/tests_helpers.py` (+ `tools/tests_helpers_lib/`) | `15-docshome`; reverse delivery; `council_docs_*` |
| `bump-classifier` | `council-docs` | `council-docs/tools/classify_bump.py` (+ `tools/classify_bump_lib/`) | `15-docshome`; reverse delivery; `council_docs_*` |
| `pre-commit-hook` | Council | `tools/hooks/pre-commit` | core shipment |
| `documenter-service-archive` | Council | `docs/spec/archive/documenter-service/` | history reference only |
| `translation-project-archive` | Council | `docs/spec/archive/translation-project/` | history reference only |
| `documentation-skill` | `council-docs` | `council-docs/.agents/skills/documentation/` | `15-docshome`; `council_docs_*` |
| `documentation-writers` | `council-docs` | `council-docs/tools/{header_geometry,docmeta,gen_manifest,bump_version}.py` (+ `*_lib`) | `15-docshome`; reverse delivery; `council_docs_*` |
| `documentation-rules` | `council-docs` | `council-docs/docs/spec/documentation-rules/index.md` | core docs export from pin |
| `documenter-service` | `council-docs` | `council-docs/docs/spec/documenter-service/` | core docs export from pin |
| `document-format-library` | `council-docs` | `council-docs/docs/spec/document-format-library/index.md` | home corpus; by reference |
| `documentation-glossary` | `council-docs` | `council-docs/docs/spec/glossary/index.md` | home corpus; by reference |
| `docassist` | `council-docs` | `council-docs/docassist/`, `council-docs/tests/docassist/`, `council-docs/pyproject.toml` | `20-docassist` wheel; `council_docs_docassist_wheel*` |
| `implementation-skill` | `council-impl` | `council-impl/.agents/skills/implementation/` | `16-implhome`; `council_impl_*` |
| `decomposition-skill` | `council-impl` | `council-impl/.agents/skills/decomposition/` | `16-implhome`; `council_impl_*` |

Paths of the other projects are owner-prefixed (`owner/path`) and are not repository-relative paths of Council. Rules: (a) the registry is the only cross-project routing table; homes and
hosts never duplicate it; (b) each project's own audit rejects references to
another project's path and unknown `boundary:` handles, and does not probe the
owner's repository; (c) existence and content of a registered artifact are
verified by the owner's audit and by the pinned distribution build, never by a
sibling project; (d) handles are stable and never reused; adding, changing or
retiring a handle is a contract change under §6; (e) version anchoring uses the
owner's manifest version or the pin key named in the registry or lock group.
## 5. Forbidden Couplings

- The three projects are independent repositories, not submodules; the
  ownership boundary is the lock entry, not file placement.
- Homes ship no Council protocol specifications and no protocol audit engine;
  the document home owns the documentation canon, the document audit engine and
  the bump classifier; Council holds no tracked copies of home-owned artifacts
  (the canon is exported to host core docs from the pinned home tag at build
  time).
- Duplicating a home-owned artifact in Council (or the reverse) is prohibited.
- Host-specific paths never enter skill bodies or templates; they come from
  the brief, the manifest, CLI arguments or host-owned files.
- This specification is not part of the core shipment to hosts; framework
  host shipment is defined in `council-distribution`.

## 6. Change Protocol

- A contract change — ownership, shipped subset, lock keys, delivery
  destination, canon boundary, registry handles — updates this specification,
  the counterpart tables in both homes, and the matching build, sync, install
  and dry-run artifacts in one coordinated cycle (one Council commit for the
  documentation bundle; one commit per home).
- A value change (new tag, commit, digest, skill version) is a pin refresh
  via `dist/build.sh --relock`; it does not edit this specification.
- A change to shipped bytes requires a new home tag and relock; edits to
  non-shipped home files (`AGENTS.md`, `README.md`, home corpus) require no
  relock.
- A new or retired component adds or removes a lock group, an installer
  section, a dry-run stage and an acceptance row; this matrix and
  `council-distribution` change together.

## 7. Verification Map

- Council release acceptance: `dist/test-dry-run.sh` (stages A1–A11; A10 —
  document-home pin, A11 — implementation-home pin) over the distribution
  tests `tests/test_dist_*.py`, `tests/test_docshome_sync.py`,
  `tests/test_implhome_sync.py`, `tests/test_build_exact_match.py`.
- Reverse delivery: `bash tools/sync_docshome.sh --check` and
  `bash tools/sync_implhome.sh --check`.
- Advisory audit: `python tools/gen_manifest.py --check`,
  `python tools/check_docs.py` (document engine, pin-delivered in Council) and
  `python tools/check_protocol.py` (protocol engine) (never gating); the
  pre-commit hook runs both engines.
- Homes verify their own artifacts with their own tests; the document home owns
  the document audit engine and the bump classifier, Council owns the protocol
  engine, and no duplicate engine is built.

## 8. Out of Scope and Retired

The former standalone `docassist` repository is no longer a build source (its
archiving is a separate operator decision). The `opencode-aside` plugin and
the translation engine are retired. Install, update, uninstall and host
removal procedures remain owned by `council-distribution`.
