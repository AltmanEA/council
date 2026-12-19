# Document Format Library
<!-- @id: D-2REAFSTBHN | @annotation: Read-side interface contract of the shared document-format library (A5 design): primitives, boundary, consumers, migration | @version: 1 | @status: draft | @changelog: applied b-b-1-d-2reafstbhn -->

id: document-format-library
Version: 0.1.0
Status: draft
Abstraction: format
changelog-path: CHANGELOGS/document-format-library.changes.md

---

## Purpose and Scope
<!-- @id: E-NT8S2X6FK1 | @annotation: Design-only read contract (no code): shared format primitives for manifest, frontmatter, source bytes; implementation deferred behind A1 evidence -->

This document specifies the **read-side interface** of a shared document-format library — a
projective contract, **not an implementation**. No code accompanies this specification. It is
the deliverable of action item **A5** (consensus `sess-selector-documenter-implementation-strategy`,
plan step 2): design the interface cheaply and in prose now, while the implementation phase
(code + isolated tests) stays deferred behind validation evidence (A1) and behind the appearance
of a runtime consumer (`BLG-sess-sel-2`: a guarantee without a caller is sunk cost).

The library abstracts the **document format**, not behavior: it exposes primitives for reading
project documentation — manifest entries, frontmatter, and source content with integrity
checksums — so that future consumers (Selector, then Documenter) can share one format layer
instead of each re-implementing parsing. The library MUST NOT encode any consumer-specific
retrieval or write policy.

## Boundary (format-only)
<!-- @id: E-7D4QVSTARH | @annotation: Knowledge bound to paths, versions, frontmatter, manifest structure; consumer policy and any write-side excluded -->

The library's knowledge is bounded to document format. It knows **paths, versions, frontmatter,
and manifest structure** and nothing more:

- In scope: locating a document from the manifest, reading its frontmatter fields, reading its
  source bytes and computing per-source integrity.
- Out of scope (MUST NOT appear in this interface): *what Selector searches for* (relevance,
  ranking, budgets), *what Documenter writes* (version-bump rules, changelog semantics, audit
  policy). These are consumer responsibilities layered above the library.
- **Write-side is entirely outside the library.** The interface is read-only: no primitive
  mutates a document, the manifest, or a changelog.

This boundary keeps the library a stable format substrate rather than a behavior coupling
between its consumers (co-implementation is prohibited; migration is one consumer at a time —
see §Consumers and Migration).

### Boundary with the guarantee contract (`BLG-sess-sel-3`)
<!-- @id: E-96P1VVQYJ2 | @annotation: This document's read-primitive 'how' versus BLG-sess-sel-3's guarantee 'what'; classes referenced, never reproduced -->

`BLG-sess-sel-3` specifies **what** a non-fallback Selector runtime must enforce (output-shape
guarantees: budgets, SHA-256, validators). This document specifies **how** the underlying
read-side primitives are shaped. The two do not overlap: `BLG-sess-sel-3` names required
output fields and invariants; the primitives below name read operations and their data shapes.
Guarantee classes are referenced, never reproduced here (see Selector §Guarantees matrix).

## Consumers and Migration
<!-- @id: E-T0664VV748 | @annotation: Internal/dev-only placement; sequential migration Selector then Documenter, one consumer per card, phase-gated deletion -->

- **Placement:** internal-only. The library serves `tools/` consumers; it is not a public
  stable API and carries no external compatibility obligation until a consumer exists.
- **Distribution:** dev-only. It is not shipped to `council-dist`; no install/ship mechanism is
  specified here (ship-territory refinement is a separate deferred item, A8).
- **Migration order (sequential, one consumer per step):** Selector migrates first, is tested,
  then Documenter migrates, is tested. Old per-consumer scripts are deleted only after **both**
  consumers are migrated, each migration under its own Approval Card and single commit
  (phase-gated deletion, `BLG-sess-sel-2`).

## Versioned API
<!-- @id: E-PPDZB5Y84G | @annotation: Single semver api_version independent of document versions; bind-time assertion, mismatch is a surfaced configuration error -->

The library exposes a single `api_version` (semver) independent of document versions:

- **patch** — internal fixes with no shape change;
- **minor** — additive primitives or optional fields (backwards-compatible reads preserved);
- **major** — any change to an existing primitive's signature or return shape.

A caller MAY assert `api_version` at binding time; a minor/major mismatch against the expected
range is a configuration error surfaced at bind time, not a silent read.

## Read-side Primitives (format contract)
<!-- @id: E-XGW8NBD7QY | @annotation: Declarative signatures for the three primitives; lowercase 64-hex sha256 strings -->

Signatures are **declarative shapes only** — parameter names, types, and presence/format
invariants. They are not an implementation nor a binding contract for a specific language.
`sha256` values are lowercase 64-hex strings.

### `manifest_parser`
<!-- @id: E-0F48Y3QRNB | @annotation: Manifest parse to entries with manifest_sha256 anchor; structured error kinds; never partial entries -->

Loads and validates the documentation manifest and returns its entries.

```
parse_manifest(path: string) ->
  { entries: ManifestEntry[], manifest_sha256: string }
```

- Pre-condition: `path` resolves to a readable manifest file.
- Post-condition: every `ManifestEntry` carries `{id, path, type, version, status}`;
  `manifest_sha256` is the checksum of the parsed source bytes (the pre-call/read-time anchor).
- On failure: a structured error with `error_kind ∈ {not_found, empty, parse_error, io_error,
  unknown}` (aligned with Selector `manifest_missing` handling). No partial `entries` are
  returned on a parse error.

`ManifestEntry` shape: `{ id, path, title, version, status, type, abstraction?, changelog_path? }`
(`abstraction` present for specs; `spec_refs?` present for guides).

### `frontmatter_accessor`
<!-- @id: E-68D007CSRM | @annotation: Metadata fields without body; missing required field is a well-formedness error naming field and entry id -->

Reads a document's metadata header without exposing the body.

```
read_frontmatter(entry: ManifestEntry) ->
  { id, version, status, abstraction?, changelog_path?, spec_refs? }
```

- Post-condition: returns the frontmatter fields defined in `docs/spec/documentation-rules/index.md`
  (§Metadata & Format Conventions); a missing required field is a well-formedness error naming
  the field and the `entry.id`.
- Does not read or return the document body.

### `source_reader`
<!-- @id: E-E2TMEAJDWB | @annotation: Content bytes with per-source sha256 post-condition; strictly read-only -->

Reads source content and reports per-source integrity.

```
read_source(entry: ManifestEntry) ->
  { content: string, sha256: string }
```

- Post-condition: `sha256` is the checksum of the returned `content` bytes (a per-source
  post-condition, the read-side counterpart of the `BLG-sess-sel-3` source-shape requirement).
- Read-only: MUST NOT mutate the source.

## Guarantees
<!-- @id: E-HFN0566C3R | @annotation: Enforcement point, not an enforcement claim: nothing MACHINE ENFORCED today; guarantee classes live in the Selector matrix -->

The primitives are a future enforcement **point**, not an enforcement claim. No code exists, so
nothing here is `[MACHINE ENFORCED]` at present; the SHA-256 anchors in `manifest_parser` and
`source_reader` are the shape at which Selector's budgets and SHA-256 guarantees (currently
`[PROSE POLICY]` in fallback) would later be enforced in a code runtime. Enforceability of those
guarantees remains form-dependent and is governed by Selector §Guarantees matrix and
`BLG-sess-sel-3`; this document does not restate or upgrade any guarantee class.

## Non-goals
<!-- @id: E-GZ9N142791 | @annotation: No code/tests/packaging, no write-side operations, no public API, no distribution to council-dist -->

- Implementation code, tests, or a packaging/build contract (deferred behind A1 evidence).
- Write-side operations of any kind (mutating documents, manifest, or changelogs).
- A public or externally versioned/stable API surface.
- Distribution to `council-dist` (dev-only; ship mechanics are out of scope here).

## Cross-References
<!-- @id: E-09T99CQ2QN | @annotation: Pointers to Selector, Documenter, documentation-rules frontmatter conventions, manifest, origin consensus and BLGs -->

- `docs/spec/selector/index.md` — primary future consumer (Layer-2 read-side); §Guarantees matrix is the home of guarantee classes.
- `docs/spec/documenter-service/index.md` — second future consumer; write-side stays in Documenter, never in the library.
- `docs/spec/documentation-rules/index.md` (§Metadata & Format Conventions) — frontmatter fields the `frontmatter_accessor` surfaces.
- `docs-manifest.yaml` — the parsed source of `manifest_parser`.
- Consensus `sess-selector-documenter-implementation-strategy` — origin (plan step 2, action items A5/A6/A7/A8).
- `BLG-sess-sel-2` / `BLG-sess-sel-3` — sunk-cost deferral and the non-fallback guarantee contract (the "what" bound to this "how").
