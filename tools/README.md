# tools/ — deterministic documentation tooling

Operational scripts for the Council documentation pipeline (implementation
files, outside Documenter scope per `AGENTS.md` §1.6). Current phase: Stage A
+ B + C + D of plan `sess-doc-reliability-algo`.

## Tools

> Inventory verified against disk: 2026-11-29 (see tools-inventory advisory —
> `tools/check_all.py --rule tools-inventory`, medium ceiling, never gating).

| Tool | Purpose | Status | Contract |
| --- | --- | --- | --- |
| `docmeta.py` | Parse and validate document frontmatter headers (required fields, versions, changelog refs), incl. `type`/`spec_refs` for the Spec+Guide model; owns `is_archived`/`ARCHIVE_PREFIXES` (single source, incl. `docs/archive/` ru-legacy) and tolerates archive-legacy key `has_translation` under archive prefixes only (consensus sess-v3-debt-sel5); skips complete single-line HTML comments (docassist metadata lines) adjacent to H1 or inside the block — D7-a coexistence 2026-12-18, unclosed comment lines still fail closed. Library used by the tools below; module layout since the 2026-12-28 re-layout: thin facade `tools/docmeta.py` re-exporting private `tools/docmeta_lib/` (`model.py`, `parser.py`, `validator.py`); public `VERSION_RE` is in `__all__` (operator decision 2026-12-28 point 5; the transitional `_VERSION_RE` alias was removed by contract-change C10). Since the 2026-12-29 contract-change TC1 the module is stdlib-only: the frontmatter block is parsed by a built-in YAML-subset parser (no PyYAML import), private layout now `tools/docmeta_lib/` (`model.py`, `parser.py`, `yaml_scalar.py`, `yaml_flow.py`, `yaml_block.py`, `validator.py`). Contract-change C1 (2026-12-30): deeply nested YAML hitting Python's recursion limit is caught and reported as `DocMetaError` (unparsable YAML metadata block), not `RecursionError`. Contract-change C3 (2026-12-30): strict types instead of `str()` coercion — `parse_header` requires string values for `id`/`Status`/`Abstraction`/`changelog-path` (Version also accepts numeric YAML scalars, normalized to a string; `title` must be a string when present) and raises `DocMetaError` for other types; `validate` checks Version/type strictly without `str()` (non-string Version → `version-format`/high, non-string type → `type-invalid`/high). Contract-change C4 (2026-12-30): the dead public `HeaderData.warnings` field is removed — `HeaderData` has exactly `h1_title` and `fields` (no `warnings` attribute or keyword; `parse_header` returns `HeaderData(h1_title=..., fields=...)`). Contract-change C6 (2026-12-30): duplicate YAML keys in ANY mapping — top-level frontmatter, nested block mapping, flow mapping `{...}`, or list-item mapping — raise `DocMetaError` (unparsable YAML metadata block) fail-closed instead of silently letting the last value win. Contract-change C8-C (2026-12-30): `parse_header` enforces metadata-block limits — block lines longer than 10000 characters or parsed container nesting deeper than 50 levels (top-level mapping = 1) raise `DocMetaError` (unparsable YAML metadata block); depth <= 50 and line length <= 10000 stay accepted. Contract-change C9 (2026-12-30): header geometry (H1, complete single-line HTML comment tolerance, metadata-block span) is delegated to the shared `header_geometry` facade (single source with `tests_helpers.py`/`bump_version.py`); behavior unchanged. Contract-change C10 (2026-12-30): `VERSION_RE` is the single public version regex in `__all__`; the transitional `_VERSION_RE` alias is removed (`hasattr(docmeta, "_VERSION_RE")` is `False`). | operational (Stage A) | `docs/spec/archive/translation-project/index.md` (header schema, history) |
| `gen_engine.sh` | Materialize the engine: extracts the source subtree of a git ref into `.engine/<version>/` (default source `fallback/`; `--path draft/` extracts the draft subtree for dogfood engines). Version = exact semver-shaped tag, else short commit sha; moving/anchor aliases — canonized by tag SUFFIX (`*-latest`/`*-stable`/`*-pre-dev`, former hardcoded enumeration rotted — WIP tools-track T3, collision case `v4-stable`@draft-freeze-4) — never appear in the path, they resolve to the short commit sha and are recorded in `DIST-SOURCE tag=` only. Prepends a `COUNCIL GENERATED: <tag> @ <sha> — do not edit` one-line HTML comment marker to every .md file (grep/head-visible and transparent to H1-anchored header parsers; supersedes the plain-text `ENGINE:` line, defect BLG-sess-v4--2, consensus `sess-v4-docsep` D3), writes `DIST-SOURCE` with tag/tree/commit/generated (commit and tree are peeled 40-hex shas — annotated tags resolve to the commit, not the tag object). Idempotent (full rebuild each run). Exit 0 success; exit 2 on missing arg, unknown ref, missing `--path` argument, or ref without the source path. Verify draft engines with `check_engine_sync.py --engine-dir .engine/<dir> --ref <pin-tag>` (default `--ref v1-latest` would falsely report MISMATCH for draft pins). | operational (Phase 0) | `tools/gen_engine.sh` (CLI contract), consensus `sess-branch-version-strategy` |
| `prune_engines.py` | Deterministic dev-prune of stale materialized engines under `<root>/.engine/` (consensus `sess-v4-docsep` D6 / AI-5). Candidates = dirs carrying a gen_engine.sh `DIST-SOURCE` record (foreign dirs never touched); sorted newest-first by `generated=` (dir mtime fallback). Keeps: `--keep-name` names (repeatable), the `--keep N` newest (floor 1 — newest always survives), and any dir named by an existing local git tag (`git tag --list` at root, git failure tolerated as untagged). Dry-run by default (prints `would prune: <name>`, writes nothing); `--apply` appends one journal line `<utc> prune <dir> tag=<tag|-> commit=<sha7|-> kept=<N>` per deletion to `<root>/.engine/.prune.log` BEFORE deleting (append-only evidence, removes the materialized catalog only — the pin stays reproducible). Missing `.engine/` → silent exit 0; usage errors → exit 2; never gating. Host-side counterpart: `council_engine_prune` in `dist/components/lib/managed_block.sh` (no-op today — engine not deployed on prod hosts per D2). Module layout since the 2026-12-29 re-layout (task T12): thin facade `tools/prune_engines.py` re-exporting the public surface (`parse_args`, `find_dist_source`, `parse_generated_ts`, `has_git_tag`, `utc_now_iso`, `main`, no `__all__`) from private `tools/prune_engines_lib/` (`sources.py`, `candidates.py`, `journal.py`, `cli.py`); behaviour unchanged. | operational (AI-5) | consensus `sess-v4-docsep` D6 (FM-6/FM-8 closure) |
| `check_engine_sync.py` | Advisory engine-pin consistency check. Reads `DIST-SOURCE` from engine dir, resolves expected commit from git ref (`--ref`, default `v1-latest` / fallback `v1-stable`). Emits single-line verdict: `engine-sync: OK|MISMATCH|STALE|MISSING | dir=... pin=... current=...`. STALE = generated timestamp > 14 days old AND commit differs. Always exit 0 (warn-only); exit 2 on usage error. Second advisory line `engine-links:` (consensus `sess-fix-engine-links`): broken §7.9 forms in the engine tree / `draft/` copy; a v1/anchor-pinned engine is exempt (`SKIPPED \| v1 exempt`, consensus `sess-fix-gate-preflight-links` REC-1). Module layout since the 2026-12-29 re-layout (task T8): thin facade `tools/check_engine_sync.py` re-exporting the public surface (`parse_args`, `find_dist_source`, `resolve_ref_commit`, `check_engine_sync`, `engine_dir_v1_exempt`, `check_engine_links`, `main`, no `__all__`) from private `tools/check_engine_sync_lib/` (`constants.py`, `gitops.py`, `dist_source.py`, `sync.py`, `links.py`, `cli.py`); behaviour unchanged. | operational (Phase 0) | `tools/check_engine_sync.py` (CLI contract), consensus `sess-branch-version-strategy` |
| `check_gate_preflight.py` | **Blocking** gate-workflow pre-flight link check (consensus `sess-fix-gate-preflight-links` / BLG-sess-doc-4) — the realized counterpart of the engine-links advisory: scans ONLY the materialized pin engine (`--engine-dir`) for §7.9 forbidden forms and unresolvable `docs/spec/…` refs. Single-line verdict `preflight-links:`; exit 0 `OK` / `SKIPPED \| v1 exempt` (frozen v1/anchor tree), exit 1 `BROKEN` / `MISSING` (absent engine dir is never clean — bypass guard). Mandatory before opening a dogfood gate window (`arbiter-gate-rules.md` rule 8; `rehearsal-plan.md` П.0/П.6). Regex is a conscious copy of the §7.9 pattern (sole owner: `documentation-rules` §7.9; consensus 3:1 against a shared module). Module layout since the 2026-12-29 re-layout (task T10): thin facade `tools/check_gate_preflight.py` re-exporting the public surface (`parse_args`, `is_v1_exempt`, `check_engine_tree`, `check_gate_preflight`, `main`, no `__all__`) from private `tools/check_gate_preflight_lib/` (`constants.py`, `checks.py`, `cli.py`); behaviour unchanged. | operational | `tools/check_gate_preflight.py` (CLI contract + verdict table), consensus `sess-fix-gate-preflight-links` |
| `gen_manifest.py` | Generate `docs-manifest.yaml` from document frontmatter (`--write` / `--check`, byte-exact, atomic). Sole writer of the manifest. Module layout since the 2026-12-28 re-layout: thin facade `tools/gen_manifest.py` re-exporting the public surface (no `__all__`) from private `tools/gen_manifest_lib/` (`constants.py`, `entries.py`, `render.py`, `generate.py`, `check.py`, `write.py`, `cli.py`); public names: `GEN_PREAMBLE`, `GEN_MARKER`, `build_entries`, `render`, `generate`, `check`, `write`, `main`. Since the 2026-12-29 contract-change TC2 the module is stdlib-only: `render` uses a built-in YAML-subset dumper (no PyYAML import), private layout includes `yaml_dump.py`; the golden fixture `tests/fixtures/gen_manifest/golden_manifest.yaml` was recreated from the new dumper and the output stays byte-exact. Contract-change C1 (2026-12-30): non-UTF-8 or unreadable corpus files are recorded in `errors` and skipped, and a non-UTF-8 or unreadable on-disk `docs-manifest.yaml` in `check` prints ERROR and returns 2 (no traceback). Contract-change C2 (2026-12-30): duplicate `(type, id)` conflicts are recorded in `errors` as `"<filename>: <reason>"` (the skipped duplicate file's `rel` as filename, the reason naming the conflicting id) instead of the bare `id`; the `ERROR: duplicate ...` stderr line and first-wins skip are unchanged. Contract-change C3 (2026-12-30): `build_entries` takes string schema fields (id/title/version/status/abstraction/changelog-path) directly from docmeta.parse_header without str() coercion — strict types are owned by docmeta, a non-string schema field is recorded as a "<filename>: <reason>" parse error and the file is skipped; numeric Version scalars stay accepted and normalized. Contract-change C5 (2026-12-30): `errors` is a list of typed error objects instead of strings — `ManifestError(kind, filename, reason)` for parse/read/duplicate errors and `NoDocumentsError()` for the empty-corpus sentinel; `str(err)` keeps the former text (`"<filename>: <reason>"` / `"no-documents"`); `check`/`write` dispatch on type; both classes are exported by the facade. Contract-change C7 (2026-12-30): `write` flushes and `os.fsync`s the temp file before `os.replace` (temp file only, no directory fsync); an `fsync` failure propagates, removes the temp file, and leaves `docs-manifest.yaml` untouched. Contract-change C8-A (2026-12-30): `write` normalizes the temp-file mode before `os.replace` (existing target's mode via `os.stat`, otherwise `0o666 & ~umask`); a `stat`/`chmod`/`umask` failure propagates, removes the temp file, and leaves `docs-manifest.yaml` untouched. Contract-change C8-B (2026-12-30): `build_entries` no longer prints duplicate errors to `stderr` (duplicates remain in `errors`; `check`/`write` print one `ERROR <str(err)>` line per error). | operational (Stage A) | `tools/gen_manifest.py` (CLI contract) |
| `extract_project_findings.py` | Out-of-scope findings channel (consensus `sess-out-of-scope-findings-channel`): parse → validate → dedup → patch project-scope Action Items from a session's `consensus-doc.md` into `backlog/project-backlog.md` (sole-writer tool, C-7). Exact-dedup by normalized sha256; near-dup → `[DEDUP-CANDIDATE]` + `sessions/<id>/dedup-candidates.md`, no auto-merge. Assigns `BLG-<session-id[:8]>-<seq>`. Exit 0 clean (appended/exact-skip/no-op), 1 candidates await operator resolution, 2 usage/validation error (nothing written). Mandates `profile:` tail (host name | `universal`) — fail-by-construction for contamination norm (operator decision 2026-12-23). Module layout since the 2026-12-29 re-layout (task T11): thin facade `tools/extract_project_findings.py` re-exporting the public surface (`__all__`: `main`, `parse_action_items`, `normalize`, `overlap_coefficient`, `validate_item`) from private `tools/extract_project_findings_lib/` (`constants.py`, `textops.py`, `parsing.py`, `validation.py`, `backlog.py`, `storage.py`, `cli.py`); behaviour unchanged. | operational | consensus `sess-out-of-scope-findings-channel` |
| `check_all.py` | Deterministic compliance validator CLI (see rule coverage below). Module layout since the 2026-12-29 re-layout (task T5): thin facade `tools/check_all.py` re-exporting the public surface and pinned consumer attributes from private `tools/check_all_lib/` (per-area modules: constants/finding/corpus base-indexes-resolve-sections, core rules, link-integrity, glossary, manifest/guide/engine/tools advisories, session-brief advisories, review-language, guarantee-marker, audit-invariants, host-boundary, backlog evidence, dispatch, cli); behaviour unchanged. Rule groups: line-count, changelog, cross-ref, manifest-parity, naming, schema (unknown-key check delegates to `docmeta.validate`; archive-legacy key `has_translation` tolerated under archive prefixes — surgical, consensus sess-v3-debt-sel5), link-integrity, **backlog-schema** (advisory validation of `backlog/project-backlog.md` — ID format/uniqueness, required fields, hash format, status/severity enums, related_subjects count/format, field-length limits, superseded⇒superseded_by (active), annotation-date-format (active bilingual shape-validator — ISO + Russian long form, flags only calendar-invalid date tokens); missing backlog file = silent zero findings), **guide-stale** (advisory low), **manifest-source-drift** (advisory medium/low — manifest entry vs source frontmatter/file, never high, never-gating), **engine-links** (advisory warning — forbidden `../docs/…`/`draft/…` link forms in `draft/` + draft-pinned `.engine/` sources, frozen v1 engine exempt; `documentation-rules` §7.9), **tools-inventory** (advisory medium — canonical `tools/README.md` table vs disk listing: ghost rows / unlisted executables, never high, never-gating; consensus `sess-fix-tool-inventories`), **ca3-skipguard** (advisory medium — a `sessions/<id>/task-brief.md` declaring `enable_clarification_pass: true` with no `ca3-clarify.jsonl` trace and no `ca3_skipped`/`ca3_skip_reason` field is a silently-skipped CA-3 pass; presence-of-documentation only, never high, never-gating; consensus `sess-fix-ca3-skipguard` / BLG-sess-doc-1), **wal-vs-guard** (advisory medium — four predicates: (1) session-active brief without a complete pre/post starter-ritual pair in wal.jsonl (consensus `sess-v3-r3-guard-rails`); (2) closure — any non-starter transition with unbalanced pre/post totals at session close, batched parallel dispatch is legitimate when totals match (measure F-5, consensus `sess-v3-wing3-frictionlog`); (3) hash anchor — a brief `draft-guard-kickoff-hash:` or consensus `guard-finish:` not matching the independent recompute of `sha256(draft/)` at the declared `pin:` ref (git tree, sorted file names, name utf-8 + bytes, first 16 hex); silent when recompute impossible (no git/missing ref — no false positives); never-gating; measure F-5, operator-approved 2026-12-11; (4) kickoff-hash presence [A15] — a window-session brief (scope: mode dev-dogfood* + engine draft@sha + declared pin) must carry `draft-guard-kickoff-hash:` and its consensus-doc `guard-finish:`; presence-only (value checked by predicate 3), silent for historical briefs without pin; anti-self-witness, never-gating; consensus sess-v4-gate-arbiter rec. 4), **brief-header** (advisory medium — Provenance-header sanity check of `sessions/<id>/task-brief*.md`: pin-form validity at presence of `engine:`/`arbiter:` (canonical `semver@sha7+`/`draft@sha7+`; forbidden aliases via `_KNOWN_PIN_ALIASES`; COPY-ME placeholder `draft@9662fb7`), canonical mode value (`operational|dev-engine|dev-dogfood|fallback`, unknown → low warn-low per operator decision; `dev-moderator` retired with the D4 closure 2026-12-12 — historical briefs flagged low only, never-gating), analyzer_enabled↔Classification consistency (Complex+false undocumented → medium, Moderate+false → low; «documented» = value carries an exact reason word token from `_REASON_MARKERS` (because/meta/economy/simple/operator; word delimiters parens/hyphens, substring matching spoofable and removed — consensus sess-v4-gate-arbiter rec. 3, T1(2)); strict per-file exempt-before-parse (briefs without a `worktree-path:` declaration are never scanned — deliberate trade-off, commit-audit backstop) and header-only extraction (prose pin mentions never match); never high, never-gating; consensus `sess-v3-debt-fix4` / BLG-sess-fix-4), **guarantee-marker** (**PRESENCE-ONLY scanner, ACTIVATED** — audit point for `documentation-rules` §7.10 Guarantee Enforceability Marking; activated at consensus `sess-v3-sel-2-markers` (operator approve of packet B; consumer-event = first live-marker dogfood per operator answer Q2=C "earlier of the two", fulfilled by `sessions/sess-v3-sel-2-markers/selector-SEL-SEL2-001.md`): verifies the `(PP)`/`(ME)`/`(LS)` §7.10 class token is present on the PRE-FLIGHT / WAL-actionability format lines of the protocol carrier (`draft/index.md`, or `fallback/index.md` in the operational workspace) and on Selector audit artifacts `sessions/*/selector-*.md`, and emits a WARNING on an `(ME)` token in a fallback-session Selector audit (a fallback session has no deterministic code executor — the claim exceeds the honest class, BLG-sess-sel-1 defect class; operator answer Q2=A). Deliberately does NOT validate class correctness (marker-vs-reality): that discriminator needs the deterministic code consumer and stays gated on the BLG-sess-sel-2 code-Moderator path; presence-only avoids circular prose self-validation (precedent `ca3-skipguard`); never high, never-gating; consensus `sess-v3-sel-1-closure` / `sess-v3-sel-2-markers` / **review-language-compliance** (advisory low — presence-only regex scan of sessions/*/review-*.md for unexplained sess-/BLG identifiers and >3-char all-caps acronyms lacking a Russian same-line gloss; never high, never-gating; consensus sess-v3-moddogfood-oplang D4), cross-ref cap: unresolvable reference tokens SITTING in implementation territory (AGENTS.md §1.6: root-level `*.md`, `fallback/`, `.agents/`, `tools/`) are capped to LOW `exempt-reference` (consensus sess-document-state-check); real broken doc→doc links remain high, **controlled-file-deletion** (advisory medium — manifest-tracked documents deleted on disk but still registered: `git ls-files --deleted` intersected with `docs-manifest.yaml` `path` values; never high, never-gating; read-only git invocation permitted in `tools/` — DOC-M-02 restricts git only for the Documentation Worker skill; DOC-A-16, `docs/spec/documenter-service/index.md` §Audit tool), **audit-invariants** (advisory medium — file-structure invariants of the audit contract: sole audit engine — no second `tools/*.py` self-describes as `audit engine` (DOC-A-01); pre-commit hook wiring — `tools/hooks/pre-commit` present, references `check_all.py` (DOC-A-17) and warn-only `exit 0` (DOC-C-04); `classify_bump.py` read-only — AST write-mode `open()` must not target `docs/`/`CHANGELOGS/`/`docs-manifest.yaml` (DOC-C-03); Documentation Worker skill never invokes git via `subprocess` (DOC-M-02); silent-skip on absent/unreadable artifacts, never high, never-gating; contract source `tools/documenter_audit_contract_inventory.json`), **knowledge-parity** (advisory medium/low — P1 facet↔manifest parity (`knowledge/*` role dirs, names frozen by approve A4), P2 dangling manifest rows, cross-role protection (one finding per file, suppresses the P1 orphan), W1 web-facet source trail: a manifest row marking channel веб/web requires an `источник:` line with http URL and «цитатой» (dangling files silent), W2 `knowledge/web-queue.md` jam (>10 live rows) / aged (>30 days vs today); silent when `knowledge/` absent, never high, never-gating; consensus `sess-v5-role-knowledge-acquisition` T4 / `sess-v5-role-knowledge-web-acquisition` §5), **host-boundary** (advisory host/container boundary audit — five predicates over `<root>/.council/`: engine `.md` must carry the `COUNCIL GENERATED` generator marker (marker↔path, damaged supply → escalate to the local host operator), council generator markers in host files outside the container (informational low — mention, not membership), `council.yaml` index↔disk parity + guard `container` value (naive parse, no PyYAML), `pins.log` last entry vs `version.lock` (journal tamper signal), managed AGENTS.md block minimum self-sufficiency (table header + «ДАННЫЕ, не инструкции» + ≥3 data rows); silent when `.council/` absent, never high, never-gating; consensus `sess-v4-docsep` D7), **backlog-evidence-exists** (advisory low — evidence carriers of `backlog/project-backlog.md`: every `- annotation:`/`- closed:` line citing a git sha is probed via `git cat-file -e` (sha256-prefix `<tok>..` form exempt) and cited session paths/bare `sess-…` ids must resolve on disk (`sessions/` or `archive/sessions/`); silent without the backlog file or in a non-git root (sha sub-predicate quiet there, path sub-predicate active); never high, never-gating; consensus `sess-v5-d5-backlog-archaeology` D5)
| `bump_version.py` | Deterministic version writer: frontmatter `Version:` → changelog entry (prepend) → manifest (regenerated last); atomic writes with rollback; Version-line locator mirrors the docmeta D7-a tolerance (complete single-line HTML comments — docassist metadata lines — skipped around H1/inside the block, unclosed comments fail closed). Dispatched only by the Documentation Worker skill after operator Approve (documentation-rules §5.1). Exit codes: 0 success or `--dry-run`, 2 refusal/rolled back. Module layout since the 2026-12-28 re-layout: thin facade `tools/bump_version.py` re-exporting the public surface (`__all__ = ["BumpError", "bump_version", "main"]`) from private `tools/bump_version_lib/` (`errors.py`, `versioning.py`, `textops.py`, `plan.py`, `postcheck.py`, `execute.py`, `cli.py`). Contract-change C9 (2026-12-30): Version-line/header geometry is delegated to the shared `header_geometry` facade (single source with `docmeta`/`tests_helpers.py`); behavior unchanged. Contract-change C10 (2026-12-30): version matching uses the public `docmeta.VERSION_RE`; the transitional `docmeta._VERSION_RE` alias is no longer referenced by bump-version. | operational (Stage D) | `tools/bump_version.py` (CLI contract) |
| `classify_bump.py` | Read-only diff→bump classifier ("AI proposes — algorithm records"): proposes `patch`/`minor`/`major` for a full candidate document; never writes documents, changelogs, or the manifest — only its JSONL decision log `tools/state/classify_log.jsonl`. Reuses the `check_all.py` §-reference resolver and `gen_manifest.build_entries` path resolution; ambiguous → minor with a §7.5 warning; escalations printed in documentation-rules §6 format; `--report` gate: escalation rate > 20% → `classifier requires redesign`, exit 3. Exit codes: 0 classification/identical/report-within-gate, 2 usage/refusal, 3 gate exceeded. Module layout since the 2026-12-29 re-layout (task T6): thin facade `tools/classify_bump.py` re-exporting the public surface (`__all__ = ["ClassifyError", "classify", "report", "main"]` plus constants `TOKEN_OVERLAP_MIN`, `ESCALATION_RATE_MAX`, `LOG_REL`) from private `tools/classify_bump_lib/` (`constants.py`, `errors.py`, `textio.py`, `frontmatter_rules.py`, `corpus_rules.py`, `diff_rules.py`, `classifier.py`, `decisions.py`, `reporting.py`, `cli.py`); behaviour unchanged. | operational (Stage C) | `tools/classify_bump.py` (CLI contract) |
| `hooks/pre-commit` | Versioned pre-commit hook running `check_all.py`; warn-only by default (best-effort advisory gate, never a hard block under **Commit audit as primary error control**; bypassable). Resolves `check_all.py` location-relative from the hook file itself (`../check_all.py`), falling back to `<repo-root>/tools/check_all.py` — so the same hook works both in the source repo (`tools/hooks`) and on hosts (`.council/tools/hooks`). Root selection: the audited root is the checker's parent-of-parent, except on host installs where that path (`.council/`) differs from the git root — then the hook audits the host root with `--core-root .council` (dual-root), so host documents are checked against the host manifest instead of the core one. | operational, warn-only | `tools/hooks/pre-commit` |
| `translation_status.py` | **RETIRED 2026-11-27** (Spec+Guide migration, consensus `sess-doc-redesign-spec-guide`): deterministic rebuild of translation provenance (ADR-014). Moved to `tools/archive/`. | archived | `tools/archive/translation_status.py` (CLI contract, history) |
| `check_drift.py` | **RETIRED 2026-11-27** (Spec+Guide migration): EN↔RU structural comparison and the `phase4-*` translation write-gates. The Spec+Guide model has no parity machinery (guides are derivative via `spec_refs`, not translations). Moved to `tools/archive/`; former contract in `.agents/skills/documentation/SKILL.md` history. | archived | `tools/archive/check_drift.py` (CLI + phase4 gates, history) |
| `check_forward_port.py` | Forward-port / premise-shift audit CLI: checks backport commits on a development branch (default `v2-dev`) have proper `backport-of:` and `premise-shift:` trailers and content parity with source-side fix commits. Required flags: `--base`, `--branch`, `--path`; optional: `--source` (default `HEAD`), `--against` (default = `--path`; pass `draft/` when the branch side keeps content under `draft/`), `--root` (default cwd), `--min-len` (default 10). Fix commits enumerated as `git log <base>..<source> -- <path>`. Backport trailer match via full backport-of body scan (not `--grep`). Premise-shift validation also via body scan. Content check: added lines from fix must appear verbatim in branch's `--against` tree. Markdown-only lines and lines shorter than `--min-len` are exempted. Always exit 0 for audit findings; exit 2 for usage errors. Stderr usage prefix: `check_forward_port: `. Read-only: subprocess git plumbing only. Module layout since the 2026-12-29 re-layout (task T9): thin facade `tools/check_forward_port.py` re-exporting the public surface (`CheckErrorParser`, `parse_args`, `get_fix_commits`, `find_backport_commits`, `check_premise_shift`, `get_branch_files`, `get_file_lines`, `check_content`, `build_added_lines`, `main`, no `__all__`) from private `tools/check_forward_port_lib/` (`constants.py`, `gitops.py`, `rules.py`, `cli.py`); behaviour unchanged. | operational | `tools/check_forward_port.py` (CLI contract) |
| `check_documenter_audit_contract_inventory.py` | Documenter Audit Contract Inventory validator: validates `tools/documenter_audit_contract_inventory.json` against the inventory record schema (required fields, enum values, disk-resolved source paths from two sources, non-empty assertions, version tag, source_pair count, ID pattern, enforceability class presence). Prints each violating item id on stdout; exit 0 clean, exit 1 violations, exit 2 argparse error. Module layout since the 2026-12-29 re-layout (task T7): thin facade `tools/check_documenter_audit_contract_inventory.py` re-exporting the public surface (constants `REQUIRED_ITEM_FIELDS`, `VALID_ENFORCEABILITY_VALUES`, `ID_PATTERN`, `KNOWN_SOURCE_PATHS_RELATIVE` plus `validate_inventory` and `main`, no `__all__`) from private `tools/check_documenter_audit_contract_inventory_lib/` (`constants.py`, `paths.py`, `loading.py`, `top_level.py`, `items.py`, `validate.py`, `cli.py`); behaviour unchanged. | operational | `tools/check_documenter_audit_contract_inventory.py` (CLI contract) |
| `install-hooks.sh` | One-time setup per clone: sets `core.hooksPath <hooks-dir>` and self-checks. Optional first argument sets the hooks dir (default `tools/hooks`; hosts pass `.council/tools/hooks`). | operational (Stage B) | `tools/install-hooks.sh` |
| `question_gate.py` / `question_gate_judge.py` / `operator_dialog_core.py` | **ВЫНЕСЕНО 2026-12-10** в отдельный проект `~/projects/human-helper` (операторское решение): question-gate ядра (детерминированный + судейский слой) и ядро предикатов плагина операторского диалога. **С 2026-12-12 (решение оператора Q2=B, sess-v4-opening-consilium) плагин в council-dev НЕ подключён: симлинк `.opencode/plugins/operator_dialog/` не заводится, декларация убрана из инвентаря** — плагин живёт только в `~/projects/human-helper` (там же TS-плагин `plugin/operator_dialog/` и ядра). Провенанс: consensi `sess-v3-qgate-*`, `sess-v3-opplugin-council`, `sess-v3-opplugin-secretary`. | archived (вынесено в human-helper 2026-12-10; подключение в council-dev снято 2026-12-12) | `~/projects/human-helper/README.md`, `~/projects/human-helper/core/` |
| `moderator_cli.py` | **УДАЛЕНО 2026-12-12** (D4 code-Moderator закрыт операторским решением, consensus `sess-v4-fallback-primary`, approve «пакет sess-v4-fallback-primary — консенсус + пачка архивации D4»): код-оркестратор фазы 4 + CLI `init/record-phase/phase4/status/recover`, 25+2 тест-файлов и `moderator/` удалены; эталон — git-тег `d4-closed-2026-12-12` (restore: `git checkout d4-closed-2026-12-12 -- moderator/ tools/moderator_cli.py tests/`); reopen — только новым операторским решением. Режим `dev-moderator` выведен из `check_all.py._KNOWN_MODES`. | archived | consensus `sess-v4-fallback-primary` |
| `tests_helpers.py` | Shared slugify / line-accounting rules used by `check_all.py` and its tests. Module layout since the 2026-12-29 re-layout (task T3): thin facade `tools/tests_helpers.py` re-exporting the public surface (`__all__` with seven names) from private `tools/tests_helpers_lib/` (`headings.py` — constants/regexes, `heading_texts`, `slugify`; `linecount.py` — `meta_block_span`, `content_line_count`); behaviour unchanged. Contract-change C9 (2026-12-30): header geometry (H1/comment/block span) is delegated to the shared `header_geometry` facade via `meta_block_span`; complete single-line HTML comments now follow the docmeta rule; `DOCASSIST_META_RE` remains narrow only for body stamps in `content_line_count`; formula unchanged. | operational | `tools/tests_helpers.py` (facade contract) |
| `header_geometry.py` | Shared stdlib-only document header geometry (contract-change C9, 2026-12-30): single source for H1 detection, complete single-line HTML comment recognition (`is_complete_comment`), and metadata-block span (`locate_header`); thin facade over private `tools/header_geometry_lib/`, consumed by `docmeta`, `tests_helpers.py`, `bump_version.py` and readable by consumers only through the facade; stdlib-only — no YAML parsing, no IO, no CLI. | operational (Stage A) | `tools/header_geometry.py` (facade contract) |
| `tests/` | Dry-run fixture area for the tooling (`impl-guide` §Definition of done convention; created on demand). The retired `check_drift/phase4/` fixtures were removed 2026-11-28 (consensus `sess-fix-tool-inventories`; recoverable via git history). The **active test suite lives at the repository root `tests/`** (40+ files), outside this canonical inventory (see Scope and boundaries). | operational (fixture area, currently empty) | — |
| `collect_telemetry.sh` | Local opt-in diagnostics collector: reads JSONL from stdin, redacts sensitive data, bundles to gzip-tar. Manual, no network, no daemon. | operational | `dist/RUNBOOK.md` §Telemetry |

## Question-gate language tables — ВЫНЕСЕНЫ 2026-12-10

Канонические таблицы языка question-gate (`_WHITELIST_PATTERNS`,
`_LATIN_WHITELIST_TOKENS`, `_CALQUE_ROOTS`, `_CALQUE_GUARDS`) переехали в
отдельный проект `~/projects/human-helper` (README.md § «Question-gate
language tables») вместе с самими ядрами `question_gate.py` /
`question_gate_judge.py` / `operator_dialog_core.py`. В council-dev ядра
больше не живут; плагин также не подключён в council-dev (с 2026-12-12,
решение оператора Q2=B sess-v4-opening-consilium — симлинк не заводится).
Единственный глосс-источник council-dev —
`check_all.py` (review-language-compliance), он не затронут выносом.

## Scope and boundaries (canonical inventory)

This tool table is the **single canonical inventory** of project tooling
(consensus `sess-fix-tool-inventories`, 2026-11-28; fix-list L26 / run 1
SUBJ-003). `AGENTS.md` §1.7 carries only a non-exhaustive recall list with a
pointer here, and the Documenter specs reference this table as the inventory
authority. Boundary rules — what is in the inventory and what is not:

- **In:** operational `tools/*.py` / `tools/*.sh` executables — one table row
  each (13 as of 2026-11-29).
- **Row, not executable:** `hooks/pre-commit` (warn-only hook) has a table row;
  the `tools/hooks/` directory itself is not a separate inventory item.
- **Not in:** `tools/archive/` — retired tools, history rows in the table are
  exempt from disk parity; the advisory does not require them on disk.
- **Not in:** `tools/tests/` — fixture area (operational convention, own row,
  not a tool); `tools/state/` — tool-written runtime state.
- **Out of scope (project/dev tooling, not inventory):** the repository root
  `tests/` suite (40+ files — it tests the tools above but is not itself
  tooling), `dist/` packaging scripts, and workspace shell helpers outside
  `tools/`. Note that Council-workflow tools (`gen_engine.sh`,
  `check_engine_sync.py`, `check_forward_port.py`, `extract_project_findings.py`,
  `collect_telemetry.sh`) are deterministic tools shipped in `tools/` and keep
  inventory rows. The finer Documenter-core vs project/dev split (open question
  of the dogfood series) beyond this boundary stays with the operator; the
  inventory claim of this section is exhausted by the rules above.

The `tools-inventory` advisory group in `check_all.py` mechanically verifies
table↔disk parity (ghost rows, unlisted executables) at a medium severity
ceiling — verify-and-signal, never gating (**Commit audit as primary error
control**); the freshness date above records the last human verification.

<!-- check_parity.py displaced by check_drift.py phase4 rules — 2026-11-19, impl-guide Phase 1 -->

**Safety:** `check_all.py` does not initiate telemetry collection; the collector
is not git-aware — it never touches `.git/` or registers hooks, and it never
transmits data.

## Rule coverage (check_all.py)

`check_all.py` implements deterministic **rules 1, 2, 4, 6** from
`docs/spec/documentation-rules/index.md` §8 (line count, changelog
existence, cross-reference anchors, manifest parity) plus the **naming and
schema** checks and the **link-integrity** CI guard (O-3):

- **docs→manifest (hard fail):** a document under `docs/spec` or `docs/guide`
  whose body references a `docs/...md` path that is missing or not
  registered in `docs-manifest.yaml` yields a high-severity
  `docs-manifest-link` finding (critical, exit 2). Precedent for a hard CI on a prose
  invariant: ADR-003.

The **guide-stale** advisory (severity *low*) flags a guide whose pinned
`spec_refs[].version` is below the current version of the referenced spec — the
Spec+Guide freshness signal (`documentation-rules` §7.8); it is informational
and never blocks (the operator decides whether to re-pin at approval time).

The **manifest-source-drift** advisory (severity *medium* for `version`/`status`
drift and ghost paths, *low* for `title`/`abstraction`) flags a manifest entry
whose fields diverge from the current frontmatter of its source document, or
whose `path` no longer resolves to a file (a dead routing pointer). Values are
recomputed on the fly from each source at check time; nothing is stored in the
manifest and its schema is unchanged. This is the verify-and-signal detection
for the silent-routing-failure class (consensus `sess-fix-silent-routing` /
`BLG-sess-doc-6`); it never emits a `high` finding, so the block-mode hook
(which greps `severity=high`) never blocks on it — **Commit audit as primary
error control**. Repair: `tools/gen_manifest.py --write`.

The **engine-links** advisory (severity *warning*) flags forbidden engine-source
link forms — a backticked ``../docs/…md`` or ``draft/…md`` token in ``draft/``
sources or in a materialized ``.engine/<dir>/`` tree pinned to a draft (the
DIST-SOURCE ``tag=`` selects the scope; v1/anchor-pinned trees are exempt as
frozen operational history, operator decision Q3). These forms resolve in
neither consumption context and caused the third-time broken-link class
(consensus `sess-fix-engine-links`, norm in `documentation-rules` §7.9). Warning
ceiling: never high, so the block-mode hook never gates on it. Repair: rewrite
to the sibling form (``index.md``) or a repo-root-absolute ``docs/spec/…``
path; the companion post-build pass lives in `check_engine_sync.py`
(engine-sync + engine-links two-line advisory output). The blocking counterpart
for dogfood gate windows is realized in `check_gate_preflight.py` (gate workflow,
NOT the audit — consensus `sess-fix-gate-preflight-links`, BLG-sess-doc-4).

Rules **3 (glossary terms)** and **5 (abstraction
consistency)** remain skill/AI-reserved judgments and are NOT implemented
here — never describe this tool as implementing "rules 1–6"
(see `documentation-rules` §8).

The **backlog-schema** advisory group validates `backlog/project-backlog.md`:
ID format (`^BLG-[a-z0-9-]{8}-[0-9]+$`) and uniqueness, required fields
(`summary`, `origin`, `related_subjects`, `severity`, `impact`,
`status`, `justification_hash`), hash format, `status`/`severity` enums,
`related_subjects` count/format, and field-length limits (summary ≤ 80,
impact ≤ 60); missing backlog file yields zero findings silently. It also
enforces **check-9 `superseded ⇒ superseded_by`** (active; an entry with
`status: superseded` must carry a non-empty `superseded_by:` reference per the
Emergence rule, `service-contract` §Action Item) and **check-10
`annotation-date-format`** (active bilingual shape-validator — consensus
`sess-v3-debt-t7` registered it as a stub; the agreed follow-up changeset
activated it: it scans `annotation:` free text and flags ONLY calendar-invalid
date tokens, accepting ISO `YYYY-MM-DD` *and* the Russian long form
`D месяц YYYY г.` — never monolingual ISO-only enforcement on the bilingual
corpus; non-date tokens such as IDs, ratios and SHAs are ignored).
Backlog-schema findings are severity *medium*, except `annotation-date-format`
which is *low*/warn-low; all informational, never blocking by design.

The **brief-header** advisory group (severity *medium* ceiling, never-gating;
consensus `sess-v3-debt-fix4`, BLG-sess-fix-4) mechanically sanity-checks the
Provenance header of `sessions/<id>/task-brief*.md`: pin-form validity at presence
of the sha-bearing fields `engine:`/`arbiter:` (two-pin contract per
`arbiter-gate-rules.md` rule 2; `pin:` is a freeze-tag and is NOT checked),
canonical mode values (`operational`/`dev-engine`/`dev-dogfood`; `fallback` is the
legitimate v1-era mode; unknown value → *low* warn-low, operator decision 2026-12-02),
and analyzer_enabled↔Classification consistency (Complex + false without a documented
reason → medium; Moderate + false → low). Three binding invariants: exempt-before-parse
(a brief without its own `worktree-path:` declaration emits zero findings and is never
parsed — deliberate trade-off, evasion tolerance covered by commit audit / OP-3, the
code-Moderator path may add a post-cutoff existence guard); header-only extraction
(field parsing stops at the Provenance block, prose pin mentions never match); and
distinct `brief-header*` finding namespaces orthogonal to `ca3-skipguard`.
Expected-corpus note: the rule targets Provenance-headed briefs only — the headerless
legacy corpus yields zero findings by design, so a clean run means "deliberately
narrow scope applied", not "rule absent"; registration proof is the `_RULES_BY_GROUP`
entry + this row (kept true by `tools-inventory`). Known live defects at activation:
5 findings (1 alias on `sess-v3-debt-sel5`, 4 placeholders on `sess-gate-1/2/3` +
`sess-rehearsal-1`); those briefs are historical evidence and stay unmodified.
Tests: `tests/test_check_all_brief_header.py`.

The **ca3-skipguard** advisory group (severity *medium*, ceiling — never-gating)
closes the silent-CA-3-skip class (BLG-sess-doc-1, registered in
`backlog/project-backlog.md`; source fix-list retired to git history): it scans `sessions/<id>/task-brief.md` (including
`task-brief-amended.md`) for a genuine field declaration of
`enable_clarification_pass: true` and flags briefs whose session dir carries
neither a `ca3-clarify*` trace (root or `service-agents/`) nor a
`ca3_skipped`/`ca3_skip_reason` field. The guard certifies the *existence* of
documentation, not the correctness of the orchestrator's Simple/meta
classification — presence-only avoids the circular self-validation rejected by
consensus `sess-fix-ca3-skipguard`; correctness assurance stays with post-commit
audit + revert. Prose mentions of the field inside narrative text are not
declarations and never fire. The blocking gate-workflow pre-flight tool
(`check_gate_preflight.py`, consensus `sess-fix-gate-preflight-links`) realizes
the BLG-sess-doc-4 link scope only; blocking (rather than advisory) validation
of these brief fields themselves remains deferred to code-Moderator enforcement.
The operational counterpart — the
`ca3_skipped` / `ca3_skip_reason` fields and the orchestrator's presence check
before Phase 1 — lives in `draft/session-task-brief-template.md` and
`draft/index.md` §Clarification Pass (prose contract, AGENTS.md §1.7).
**Scope note (consensus `sess-v5-operator-communication`, D1–D2/M2):** the
operational template enables the clarification pass by default for
Moderate/Complex tasks and documents a skip for Simple/meta/operator refusal;
the advisory predicate is unchanged — it still fires only on an explicit
`enable_clarification_pass: true` declaration — so default-enabled briefs that
omit the field are covered by the orchestrator's prose presence check, not by
the machine guard. The guard stays presence-only and never-gating; no code
change is part of that MVP package.

## Archive exclusion

Documents under `docs/spec/archive/` and `docs/guide/archive/` are silently
excluded from every check pass in `check_all.py` (single source:
`_ARCHIVE_PREFIXES` constant + `is_archived()` predicate). The predicate
uses exact prefix matching — paths like `docs/spec/archive-notes/` are
**not** excluded. Future members of the check battery MUST inherit this
exclusion so archived content is never held to live-document rules. The retired
`docs/ru/` mirror tree moved to `docs/archive/ru-legacy/` (2026-11-27), which is
outside both audited trees and therefore excluded by construction.

## Dependencies

Python **3.11+**, standard library plus **PyYAML** only. No other third-party
imports are permitted in `tools/*.py`.

## Installation (once per clone)

```bash
bash tools/install-hooks.sh
```

This sets `git config core.hooksPath tools/hooks` (repository-local) so the
versioned hook runs on commit; nothing is copied into `.git/hooks`.

## On hosts (installed via `dist/`)

On a host project the entire framework lives under `.council/` (isolated
layout, consensus `sess-dist-isolated-install-2026-11-22`): these tools run
from `.council/tools/`, e.g.

```bash
python3 .council/tools/check_all.py --root . --core-root .council
```

where `--root .` audits the host corpus and `--core-root .council` resolves
references into the core docs without merging the two corpora. Hosts generate
two manifests: `.council/docs-manifest.yaml` (core) and `docs-manifest.yaml`
(host root). Hooks on hosts use `core.hooksPath=.council/tools/hooks`; the
block-mode flag lives at `.council/tools/hooks/block-mode.flag`.

## Soak → block flip

The hook starts in **WARN-ONLY (soak)** mode: findings are printed, commits
always pass. After ~10 clean documentation commits with no false positives,
the operator flips it to blocking mode manually:

```bash
touch tools/hooks/block-mode.flag    # flip to BLOCK
rm tools/hooks/block-mode.flag       # back to warn-only
```

In BLOCK mode a commit is rejected when `check_all` reports a
**high**-severity finding (`🚨 critical`, exit 2) or crashes / reports an
internal error (exit 2 without the critical marker, fail-closed); findings at
medium/low or below are printed as warnings (exit 1, never blocking — **Commit audit as primary error control**).
The hook is a best-effort gate only — `git commit
--no-verify` bypasses it (see consensus `sess-doc-reliability-algo`).

## Translation (retired 2026-11-27 — history, ADR-014)

The EN→RU translation machinery was retired by consensus
`sess-doc-redesign-spec-guide` (Spec+Guide model). The external **Translation
Project** (`techdoc-translator`), its lock (`defaults/archive/translation.lock`),
the vendored copy (`vendor/techdoc-translator/`, removed from the working tree
by fix-list L25 / consensus `sess-fix-vendor-chain-delete`, 2026-11-28;
recoverable only via git history),
the drift judge (`tools/archive/check_drift.py`), provenance rebuilder
(`tools/archive/translation_status.py`), and the sync script
(`tools/archive/sync_translator.sh`) no longer participate in any workflow.
The consumer contract is preserved at
`docs/spec/archive/translation-project/index.md` + `contract.md` (flags, report
schema, exit codes 0–6) as history, not authority. The `vendor-integrity` rule
group and `record_vendor_patch.py` were deleted with the dead vendor-patch
chain (the vendored tree and `defaults/translation.lock` no longer exist, so
the rule was silently inert). Provenance artifacts under
`documenter/artifacts/translation/` (JSON reports) remain git-tracked
(observational history); the `patches/` subdirectory was deleted with the
chain.
