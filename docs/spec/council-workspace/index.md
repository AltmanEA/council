# Council Workspace and Regulation Conventions

id: council-workspace
Version: 0.2.0
Status: active
Abstraction: protocol
changelog-path: CHANGELOGS/council-workspace.changes.md

---

## Purpose and Scope

This specification owns the Council-workspace norms that were extracted from the
shared documentation-rules canon (`boundary:documentation-rules`) at the step-1
boundary refactor: the operational fallback scope, the migration protocol for
large reorganizations, the engine artifact link conventions, and guarantee
enforceability marking. The shared documentation rules, the Documenter
specification and implementation guide, the document-format library and the
document-domain glossary are owned by the document home (`council-docs`) and
cited through the cross-project reference registry of
`boundary:project-boundaries` §4.6.

## Operational Fallback Scope
<!-- @id: E-ZGFY3DK1MT | @annotation: fallback/ subagent mode status as an implementation file excluded from the manifest -->

When the code-based Moderator is not yet implemented, the file `fallback/index.md`
(operational file at repository root, frozen per `AGENTS.md` §1.5) defines the
substitute procedure using named subagents launched through this agent harness.
It covers role assignment, output structure, phase sequence, and conflict
aggregation rules. Refer to it whenever executing a Council session without
tooling support.

Session workspace files produced during fallback-mode sessions (`task-brief`,
reviews, consensus docs, discussion transcripts) reside in `sessions/<id>/` and
are outside the Documentation Worker / Documenter documentation scope (they are
not manifest-tracked project documents under `docs/`); cleanup and archival are
the operator's responsibility (see the Session workspace convention in `fallback/index.md`).

## Migration Protocol (structural reorganizations)
<!-- @id: E-354QBMNZ7J | @annotation: Procedure for split/merge/rename reorganizations of governed documents -->

*Atomicity principle.* When migrating document layout, declaration and
implementation must occur atomically: at the moment of commit N+1, the
filesystem must match what commit N declared.

*Protocol.* When a single-commit migration is impractical (diff beyond the
reviewability bound ≈1500 lines), a structural migration SHALL execute as a
sequence of commits, each satisfying the atomicity principle above, within a
single operator session under a frozen window: no council sessions may start
between migration commits. Before each commit, the agent verifies:
`tools/check_protocol.py` and `tools/check_docs.py` report zero critical findings;
`python3 tools/gen_manifest.py --check` builds a non-empty manifest (no
structural corruption); engine regeneration is clean (`check_engine_sync.py`
OK). On any failure: abort all remaining migration commits and `git revert` to
the pre-migration HEAD; no retry within the same window. The window is closed by
a marker commit titled `[migration] COMPLETE`.

## Engine Artifact Link Conventions
<!-- @id: E-2QQ00WCKV5 | @annotation: How engine artifact files are linked: sibling names plus repo-root paths -->

Engine artifacts (the council regulation files materialized by `tools/gen_engine.sh`
from a source tree such as `draft/` into `.engine/<pin>/`) are consumed from two
locations — the source directory and the materialized engine directory — so
every cross-reference inside them MUST use one of exactly two canonical forms:

1. **Intra-engine references** (to another engine artifact) use the **sibling
   form** — bare file name (`index.md`, `session-complexity-threshold.md`). The
   generator strips the source-path prefix, so engine files always materialize
   as siblings; the sibling form resolves identically from both consumption
   contexts.
2. **Project-specification references** use repo-root-absolute paths
   (`docs/spec/<id>/index.md`). The repository root is the implicit base-URI:
   repo-root-absolute paths are their own base, and every consumer (agent, tool)
   knows the root; no per-artifact `base-uri` declaration is introduced.

Forbidden forms in engine sources: `../docs/…` (resolves outside both contexts)
and source-prefixed links (`draft/…`) to sibling artifacts (double prefix from
the source directory; absent directory from the materialized tree). External
workspace anchors (e.g. `../council/…` operational pointers in MODE
annotations) are intentional cross-workspace references, not engine-internal
links, and are exempt. The frozen v1 tree (`fallback/`, per `AGENTS.md` §1.5)
is likewise exempt from scanning: legacy forms there are accepted operational
history.

Each engine source file carries a one-line pointer to this section beneath its
MODE annotation (discoverability for agents editing sources; the pointer flows
into materialized copies automatically). Compliance is surfaced advisories only,
never gates: `tools/check_engine_sync.py` link-check pass (draft-pinned
materialized engine tree + `draft/` working copy) and the `check_protocol.py`
engine-link advisory pattern (engine sources: `draft/*.md` plus materialized
trees of draft-pinned engines — see `tools/README.md`); blocking pre-gate
validation, if ever built, belongs to the gate workflow, not to this audit
(consensus `sess-fix-engine-links`, 2026-11-28).

## Guarantee Enforceability Marking
<!-- @id: E-A0W0A57QWG | @annotation: Guarantee enforceability markers (ME/PP/LS) and the honest-limitation clause -->

A **guarantee claim** is a statement in a project document that a protection or
control is *enforced* (assertions of the form "enforced", "verified", "clamped",
"checked by the tool/runtime" about the mechanism itself, as opposed to an
ordinary `MUST`/`SHOULD` obligation on behavior). Every guarantee claim MUST
carry exactly one enforceability-class marker:

- **[MACHINE ENFORCED]** — a deterministic component rejects or clamps a
  violation;
- **[PROSE POLICY]** — stated in a spec/skill/role document but not
  machine-checked;
- **[LLM SELF-MONITORED]** — relies on the LLM role behaviorally complying.

An agent, tool output, or document MUST NOT present a guarantee as a higher
class than it holds, and MUST NOT claim `[MACHINE ENFORCED]` for a
`[PROSE POLICY]` or `[LLM SELF-MONITORED]` guarantee in a call path that does
not dispatch through the deterministic component that enforces it. Class is
form-dependent: the same guarantee may be `[MACHINE ENFORCED]` on one
invocation path and `[PROSE POLICY]` on another; the marker states the class
*for the path in scope*.

**Ownership (no body duplication).** This section is the canonical home of the
requirement and the marker vocabulary for the whole project. A document that
enumerates its guarantees in detail (the canonical instance: the Selector
Guarantees matrix, `docs/spec/selector/index.md` §Guarantees matrix) remains the
sole owner of its per-guarantee class assignments and links here for the
requirement itself; carriers other than the detailed owner link, never restate
the matrix (the principle-citation form in `boundary:documentation-rules`
applies). **Drift reserve (BLG-sess-fix-7, consensus `sess-v3-win1-backlog`)**
anti-drift of pointers is carried by this ownership rule plus the single-writer
discipline (`AGENTS.md` §2); no mechanical anti-drift predicate is built in
advance — at the first audit-detected case of a pointer re-growing a duplicate
body, a `check_protocol.py` predicate reproducing that failure mode is opened as a
reopen item (prevention now, detection on first incident).

**Operator-facing output surfaces.** One-line operator-facing outputs of
prose-enforced procedures (the Starter Ritual `PRE-FLIGHT` line, the WAL
actionability line, Selector audit records) carry the class token `(PP)` /
`(ME)` / `(LS)` — token form fixed by operator decision (consensus
`sess-v3-sel-2-markers`, Q1=A) — and an honest-limitation line making the
absence of an independent verifier visible, so the class is recognizable
without a spec lookup. The canonical honest-limitation text is English (Q3=A):
`no independent machine verifier — class states the call path in scope`.
**Deployment is live as of the first live-marker dogfood** (consumer-event per
operator answer Q2=C, "earlier of the two": code-Moderator / first production
Selector invocation whose audit record carries the marker; fulfilled by
`selector-SEL-SEL2-001.md`, session `sess-v3-sel-2-markers`, consensus
`sess-v3-sel-2-markers`). A prose-only call path (no dispatch through the
deterministic component) MUST carry `(PP)` or `(LS)`, never `(ME)` — an `(ME)`
token without a code executor reproduces the BLG-sess-sel-1 defect class. Until
a line is marker-bearing it follows the honesty-framing convention already in
force (e.g. `ok` means "no anomaly detected", not "verified").

**Audit.** The advisory `check_protocol.py` rule group `guarantee-marker` is the
audit point for this section; **activated presence-only** (consensus
`sess-v3-sel-2-markers`; precedent `ca3-skipguard`): the predicate verifies that
the three output surfaces named in this section carry a class token where their contracts mandate one,
plus one fallback-mode guard finding — an `(ME)` token in a
`sessions/*/selector-*.md` audit file is a warning (a fallback session has no
code executor; operator answer Q2=A). It does NOT validate class correctness
(that requires the deterministic consumer — class-correctness remains gated on
BLG-sess-sel-2's code consumer); presence-only avoids circular
prose-self-validation. Never-gating.

(Motivated by BLG-sess-sel-1 / consensus `sess-v3-sel-1-closure`: prose-only
guarantees mislead as enforced; marking machine vs prose is a project-wide
pattern, not a Selector-local one.)

---

## Cross-References

- `boundary:documentation-rules` — shared documentation rules canon (document home)
- `boundary:documenter-service` — Documenter specification and implementation guide (document home)
- `docs/spec/selector/index.md` — Selector specification and §Guarantees matrix (detailed carrier under §Guarantee Enforceability Marking)
- `tools/README.md` — Council tool inventory and rule coverage
- `fallback/index.md` — operational fallback procedure (frozen v1 tree)
