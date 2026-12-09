# Documentation Agent Instructions (AGENTS.md)
Version: 3.7.0
Status: active
changelog-path: CHANGELOGS/agents.changes.md

This file is the **context router** for AI agents working in this repository. It is not part of the framework itself — it governs the *documentation process* only. The normative documentation rules were relocated to `docs/spec/documentation-rules/index.md` (section numbering §2–§8 preserved); this file keeps only what every agent needs: how to *read* documentation, the single write rule, and the safety guards. The documentation model is **Spec + Guide** (consensus `sess-doc-redesign-spec-guide`, 2026-11-27): formal specs under `docs/spec/` (English, authoritative) and human guides under `docs/guide/` (Russian, derivative via `spec_refs`); they are not translations of each other.

---

## 1. Context for All Agents (Reading Documentation)

- The **manifest** (`docs-manifest.yaml`) is the generated index and single source of truth for documentation layout: every project document with path, title, `type` (`spec` or `guide`), version, status, and (for specs) abstraction; guides may carry `spec_refs`. Read documentation **only via manifest paths**; do NOT scan the filesystem blindly. Frontmatter is the truth; the manifest is its printout (§2.2 in `documentation-rules`).
- Specs under `docs/spec/<id>/` (English) are authoritative; guides under `docs/guide/<id>/` (Russian) are derivative convenience. When documents conflict, apply the Content Authority and Precedence rules in `documentation-rules` §2.7.
- Read the glossary (`docs/spec/glossary/index.md`) before using domain terms verbatim; its Russian equivalents are the terminology source for guides.

## 2. The Write Rule (All Changes Go Through the Documentation Worker)

**Binding rule:** all changes to documentation artifacts — files under `docs/`, the manifest `docs-manifest.yaml`, and `CHANGELOGS/` — are made exclusively through the Documentation Worker skill (`/.agents/skills/documentation/SKILL.md`, invoked via `skill("documentation")`), and only after the operator's step-(5) Approve of the proposed changeset. No exceptions — even typo fixes require the go-ahead after the propose step. Agents MUST NOT edit these files directly, hand-edit the manifest, or dispatch `tools/` write-scripts on their own authority.

Exemption: `WIP.md` (§1.9) is an implementation file, not subject to this rule; its updates are not documentation changes.

**Doctrinal recall (names only, per `documentation-rules` §7.7 — canonical bodies are NOT restated here):** **Instant operator approval** (the approval act is the operator's in-chat `approve` reply; a semantic change must name its object, e.g. `approve: rewrite of the Safety section`), **Maximum simplicity**, **Commit audit as primary error control** (one atomic commit per logical update — the single-commit invariant — plus post-commit audit and `git revert` as recovery; audit never blocks). After approval the primary agent lands the bundle as exactly one commit; the Documentation Worker assembles but never commits on its own.

**Canonical sources (sole owners):** principles and the operating loop (approve grammar, single-commit invariant, never-gating) — `docs/spec/documenter-service/index.md` §Principles and §Operating model; workflow rules and the Approval Card carrier convention — `docs/spec/documentation-rules/index.md` §5; card template canon — `docs/spec/documenter-service/impl-guide.md` §Approval Card. (Consensus `sess-fix-doctrine-duplication`, BLG-sess-doc-7: this section binds by reference; consult the canonical sources for the authoritative text before proposing or executing documentation changes.)

## 3. Working on Documenter — Required Inputs

Documenter is a thin concept, not a service: an approval loop plus one read-only audit engine. Its normative inputs:

| Input | Path | Covers |
|-------|------|--------|
| Documenter specification | `docs/spec/documenter-service/index.md` | operator principles (Instant operator approval, Maximum simplicity, Commit audit as primary error control), operating loop, audit contract, accepted risks, tool inventory |
| Documentation rules (audit target) | `docs/spec/documentation-rules/index.md` | the rules `tools/check_all.py` audits against |

The superseded v0.x suite (service, tiers, policy engine, approval surface, MVP contracts) is archived under `docs/spec/archive/documenter-service/` — history only, not authority.

---

## 1.5 Project Stage

The Documenter design was reconstructed from scratch on 2026-11-19 (consensus `sess-documenter-concept-revision`, operator decision) under three operator principles: **Instant operator approval** (no gating), **Maximum simplicity**, and **Commit audit as primary error control** (commit audit plus revert as primary error control; formerly abbreviated OP-1/OP-2/OP-3). The previous machinery — trust tiers, `documenter_policy.yml`, the dual interlock and readiness sentinel, the Operator Ingress service, the consent terminal, the approval surface, the `documenter_service/` package — was deleted (Commits B/A of the revision). The surviving system is: the Documentation Worker skill (sole writer), the deterministic tools under `tools/`, and the read-only audit engine `tools/check_all.py` (exit codes 0/1/2 are informational, never gating; run advisory pre-commit by the agent, post-commit by the operator on demand). `documenter/` holds archived translation provenance artifacts (retired 2026-11-27; git-tracked history, no active workflow).

The code-based Moderator is not yet built. All Council sessions run in fallback mode until a Moderator adapter is available.

**Fallback is frozen.** `fallback/index.md` is operational and is the working mode for development. Do not modify fallback documents as part of remediation, refactoring, or consistency cleanup. Changes require an explicit operator request and a confirmed critical defect.

---

### 1.6 Documentation Separation

Documentation artifacts are divided into two categories based on their role in the project lifecycle:

**Project documents** — specifications and protocols that describe the developing project (Council framework). Stored under `docs/`, tracked by the manifest. Examples: `docs/protocol-core/`, `docs/project-concept/`, `docs/glossary/`.

**Implementation files** — files for the current temporary operation of the Council system. Stored at repository root, excluded from Documenter control. Examples: `AGENTS.md`, `fallback/`, `documenter-service/`, `.agents/skills/documentation/`, `CHANGELOGS/`, `.opencode/`, `defaults/`, `archive/`, `tests/`, `tools/`, `WIP.md`. External repositories owned by the project are likewise implementation artifacts outside Documenter scope; their internal documentation is governed by their own repository rules. (The formerly pinned Translation Project `techdoc-translator` was retired with the 2026-11-27 Spec+Guide migration; its lock lives in `defaults/archive/` and its contract under `docs/spec/archive/translation-project/` — history, not authority.)

This separation is documented in the consensus document from session `sess-documentation-separation` (2026-11-09). The manifest (`docs-manifest.yaml`) tracks only project documents under `docs/`. Implementation files are explicitly excluded from Documenter scope.

### 1.7 Tooling Separation

**Operational (available now):**
- Documentation Worker skill (`/.agents/skills/documentation/SKILL.md`) — write and audit operations on documentation artifacts per `documentation-rules` rules; the sole write executor (see §2 Write Rule). The agent runs `tools/check_all.py` as the advisory pre-commit audit (mandatory, silent when clean, never blocking); the operator runs it post-commit on demand and reverts bad commits.

- Operator Assistant skill (`/.agents/skills/operator-assistant/SKILL.md`) + registered read-only subagent (`.opencode/agents/operator-assistant.md`) — preparer-not-writer auxiliary layer for launch and lifecycle preparation: pre-flight guard-chain (Starter Ritual line), brief/kickoff prep with §6.1 reference-by-path injection, backlog/WIP candidate data, lifecycle preparation operations under the three-level autonomy matrix (Lifecycle Scope ≠ Moderator; two-step propose→approve→execute for irreversible ops; arbiter verdict and install beyond `dist/out/` absolutely forbidden). The subagent reads only; the orchestrator executes shell and owns commits; sole-writer rules unchanged; spec deferred consumer-gated (consensi `sess-v3-operator-assistant` + `sess-v3-opassistant-lc`, 2026-12-03; contract tests `tests/test_operator_assistant_*.py`).

- Deterministic tools (`tools/`): `check_all.py` (audit engine — dual-tree spec/guide, `guide-stale` advisory, `manifest-source-drift` and `tools-inventory` advisories — medium ceiling, never gating), `gen_manifest.py` (sole manifest writer; `type:`/`spec_refs` schema), `docmeta.py`, `bump_version.py`, `classify_bump.py` (spec classification; guides `skipped-guide`), `tests_helpers.py`. This is a **non-exhaustive recall list**, not the inventory: the canonical, disk-verified tool inventory is the `tools/README.md` tool table (`tools-inventory` advisory keeps it true; consensus `sess-fix-tool-inventories`). Retired with the 2026-11-27 Spec+Guide migration (consensus `sess-doc-redesign-spec-guide`) and archived under `tools/archive/`: `check_drift.py`, `translation_status.py`, `sync_translator.sh` and their tests (EN↔RU drift machinery); `defaults/translation.lock` moved to `defaults/archive/`. There is no fixed numeric ceiling on tooling; the operator judges complexity at approval time under **Instant operator approval**.

**Under development (not yet operational):**
- Code-based Moderator — automated Council session execution. Not yet built (see §1.5); all sessions run in fallback mode.

Prohibition: Do not invoke any `council.*` or equivalent MCP tools while the Moderator is under development. There are no `documenter.*` tools any more — the Documenter service was deleted in the 2026-11-19 reconstruction; do not recreate it (**Maximum simplicity**).

**Prose-contract synchronization.** Behavioral contracts for tools (documented in prose, e.g. the Documentation Worker skill's wrapper contract and `tools/README.md`) are binding: whenever a tool's behavior changes, its prose contracts MUST be reviewed and updated in the same changeset. A prose contract diverging from implementation is a documentation defect (root cause: heading-translation contract breach, sess-translate-automation 2026-11-14; norm ratified sess-prevention-measures 2026-11-14).

### 1.8 v3 Development Workspace

Since the v2 switch-over (2026-11-29, tag `v2.0.0`), this workspace (`council-dev/`, branch `v3-dev`, anchors `v2-stable` / `v3-pre-dev`) is the **development** workspace for the third version of the council regulation. The **operational** source is the sibling workspace `../council/` (branch `master`, `fallback/index.md`, `MODE: operational/v2.0.0`). Routing for agents:

**Workspace routing table:**

| Name | Role | Rule |
|---|---|---|
| `.engine/<version>/` | **чем обсуждаем** — engine, generated from a pin (v2 tag or draft pin) | read-only, never edit; v2 engine: `bash tools/gen_engine.sh v2-latest`; dogfood engine: `bash tools/gen_engine.sh <draft-pin-tag> --path draft/` (see §1.7) |
| `draft/` | **что обсуждаем** — v3 draft, object of review | edit only in approved change commits, never inside an active window or dogfood session |
| `sessions/` | артефакты сессий этого workspace | local; only `consensus-doc.md`/`task-brief.md` tracked; never read `../council/sessions/` as relevant |
| `arbiter-gate-rules.md` | критерии приёмки dogfood gate перед go-live | читается арбитром (сессия на движке v2, двухпиновый контракт) перед вердиктом; единственный владелец текста — этот файл |
| `rehearsal-plan.md` | двухэтапный протокол «репетиция (R) → настоящий gate (G)» | план исполнения dogfood-окон; пины, правила пометок и чеклист — единственный владелец текста этот файл |

**Two session modes (development of v3):**

- **Mode A — `dev-engine` (default for development):** the council is conducted *by the v2 engine* (`.engine/<v2-sha>/`); `draft/` is the object of discussion, never the protocol. Safe when `draft/` is edited between sessions. Brief header: `mode: dev-engine`, `engine: <v2-pin, e.g. v2.0.0@0229e50>`.
- **Mode B — `dev-dogfood` (test councils on v3 edits):** the council is conducted *by the draft itself* (engine materialized from a draft pin: `bash tools/gen_engine.sh <draft-pin> --path draft/`; verify with `check_engine_sync.py --engine-dir .engine/<dir> --ref <draft-pin>`). Brief header: `mode: dev-dogfood`, `engine: draft@<sha>`. A `draft/` edit during an active dogfood session (Phase 1 → consensus-doc) makes the session `invalid` (arbiter rule 4); gate windows additionally FAIL and restart (arbiter rule 3). Gate-window sessions and switch-over rehearsal windows run in this mode per `rehearsal-plan.md`.

Draft lifecycle: substantive `draft/` edits shift the engine pin — the previous gate verdict remains history bound to its pin; a new switch-over requires a new freeze tag (`draft-freeze-<N>`) + a fresh gate window on the new pin.

- **Never** read or modify `../council/fallback/` by absolute path; the operational regulation does not exist under this workspace (`fallback/` is intentionally absent here — it is `draft/` instead).
- Every dev session must start with engine materialization for its mode (Mode A: `bash tools/gen_engine.sh v2-latest`; Mode B: `--path draft/` from the draft pin) and `python3 tools/check_engine_sync.py` (advisory pin check; for draft engines pass `--ref <draft-pin>`); the task-brief must carry `worktree-path: /home/pn/projects/council-dev`, `mode: dev-engine` (or `dev-dogfood`), and `engine: <pin>`; the same header is copied into `consensus-doc.md`.
- **Assistant ritual (operator decision 2026-12-03):** every dogfood/gate-window session starts with preparation via `skill("operator-assistant")` (pre-flight line mandatory, per its SKILL.md guard-chain; window sessions additionally carry the draft-integrity guard kickoff hash). Absence of preparation lines means the Assistant did not participate — permitted only by explicit operator decision for that session, never by orchestrator default. Single ad-hoc sessions outside windows may use the Assistant on operator request.
- **v2 hotfix flow (forward-port):** hotfixes land in `../council/` (master), get tag `v2.0.x`, move `v2-latest`; each requires a paired commit in this branch with trailers `backport-of: <sha>` and `premise-shift: none|affects=<session-id>` (consensus `sess-branch-version-strategy`, 2026-11-23). Before each dev session verify: all `fallback/` commits in master since the last engine pin are reflected in `.engine/` or `draft/`, or marked `backport-deferred`. Audit: `python3 tools/check_forward_port.py --base v2-stable --source HEAD --path fallback/ --branch v3-dev --against draft/`.
- Switch-over (v3 becomes operational) happens only via the documented 7-step procedure (`switch-over-procedure.md`, replayed for v3); until then `master` equals v2.

### 1.9 Work-in-Progress Tracker

The current work state lives in `WIP.md` (repository root, implementation file, outside Documenter). Read `WIP.md` before starting a tracked task so you don't duplicate work already underway.

- `WIP.md` holds one or more **tasks**. Each task block carries a title, an optional `depends-on: <task>` line, and a **plan** — a numbered checklist with nothing else. Tasks whose dependencies are satisfied may be batched into one session; "parallel" is planning notation, not concurrent execution — sessions themselves run one at a time.
- Plan item state is marked in place: `[ ]` pending, `[x]` done. Permitted content: task titles, `depends-on` lines, plan items, and `BLOCKER:` lines. A task with a `BLOCKER:` line is blocked: the reason is stated inline on the line and re-evaluated at the next session.
- Scope: `WIP.md` records *operational* work state (what remains, what is done). It never restates requirements, designs, or specifications — those live in `docs/` (or `draft/` per §1.8). Plan items are tracking entries that reference paths, not directives.
- After each Council session, the orchestrating agent updates `WIP.md` (mark completed items, add discovered ones) as part of the same atomic commit (§2) that records the session's changes; if the session produced no commit, the update stands alone. Subagents do not write to `WIP.md` directly.
- Completed tasks move to a trailing `## Archived` section as one-line entries (`YYYY-MM-DD: <task title>`); the operator prunes periodically (target: quarterly or when the main body exceeds ~50 entries); agents never prune automatically. When `## Archived` grows beyond ~50 entries, the operator moves it to `WIP-ARCHIVE.md` (repository root, implementation file, same §2 exemption); until that threshold the archive remains a trailing section of `WIP.md` (operator decision 2026-11-25).
- `WIP.md` is an implementation file: edited directly by the orchestrating agent, never routed through the Documentation Worker (§2 Write Rule exemption). Routine item updates need no approval; changes to the §1.9 rules themselves do (**Instant operator approval**).

### 1.10 Operator-Request Marker (operator_dialog directive)

When an agent needs operator action to continue (a clarification the agent cannot
self-resolve), it MUST end its turn with a standalone marker line:

```
[OP-GATE] требуется действие оператора
```

This is the two-sided contract of the `operator_dialog` plugin
(`.opencode/plugins/operator_dialog/`, architecture
`sessions/sess-v3-opplugin-council/architecture.md`, consensus
`sess-v3-opplugin-council`): the plugin's detector watches
`session.execution.succeeded` on the main session and, on this marker, opens an
operator-dialog cycle (the plugin forms an RU request, gates it via
`tools/question_gate.py`, delivers it to the operator in the session **chat**
(the native form channel does not render for out-of-turn plugin forms), and
returns a single «Результат уточнения» block injected as a synthetic message;
the RU request and the operator's reply are stripped from the model context by
a session `context` hook). The marker must be **its own line** (exact
match, or a line starting with the `[OP-GATE]` prefix); the literal is owned by
`tools/operator_dialog_core.py` `OPERATOR_REQUEST_MARKER` — keep it, the plugin's
TS mirror, and this directive in sync (§1.7 prose-contract). If the marker is
absent, the plugin does not intervene (never-gating, OP-3). The marker is a
turn-final signal only — it is not a gate verdict and never blocks the agent.

**Channel default (operator decision 2026-12-09).** The operator-dialog plugin is
the *only* channel for a clarification the agent must obtain from the **operator**
(an action/decision the agent cannot self-resolve). An agent MUST NOT route such a
clarification through the native `question` tool or any native form/choice UI: that
path bypasses the request-quality gate (`tools/question_gate.py`), the RU blank, the
verbatim guarantee, and the side-session + durable archive, so the exchange is
recorded nowhere. End the turn with the marker instead; the plugin forms, gates,
and delivers the request and returns the single «Результат уточнения» block. The
native `question` tool stays available only for choices that do **not** require the
operator's authority (in-session technical disambiguation the agent could itself
settle). A native `question` used to ask the operator is a routing defect (root
cause observed sess-v3-opplugin-routing, 2026-12-09). The marker path is always
correct.

---

## Cross-References

- `docs/spec/documentation-rules/index.md` — normative documentation rules (§2 organization/manifest, §3 language policy, §4 glossary, §5 workflow/approval/Migration Protocol, §6 ambiguity, §7 file conventions, §8 compliance)
- `docs-manifest.yaml` — generated index, read-only entry point for all agents
- `.agents/skills/documentation/SKILL.md` — Documentation Worker skill (sole write executor)
- `docs/spec/documenter-service/index.md` — Documenter specification (operator principles, operating loop, audit contract)
- `fallback/index.md` — fallback-mode Council procedure
- `WIP.md` — current work state and task plan (see §1.9)
