# Consensus Document — Out-of-Scope Findings Channel (Idea 3)

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
session-id: sess-out-of-scope-findings-channel
date: 2026-11-26
status: resolved

## Decision and Rationale

The Council adopts the **Project-Wide Action Item channel**: the sole cross-session
carrier is the Action Item in the Consensus Document extended with
`scope: task | project` (default `task`) — Variant C, single-carrier. There is **no
`project_wide` field on the Finding schema at any level** (wire, session, or internal
convention); roles signal project-wide concerns via prose annotation only
("Project-Wide: <text>") in their reviews. Promotion happens at one gate — Phase 5
consolidation, operator-curated — and approved items are appended by the orchestrating
agent to a git-tracked implementation file `backlog/project-backlog.md` in the same
atomic commit as the consensus document (sole-writer rule, WIP.md/Documenter §2
precedent). CA-5 Backlog Synchronizer and Cross-Session Orchestrator (Variants A/B
machinery) are REJECTED for MVP per Maximum Simplicity; a deterministic extraction tool
plus advisory `check_all.py` validation substitute for code-based moderation.

This satisfies the operator mandate (channel will exist, part of v2 architecture) at
minimal cost: one enum field on an existing artifact schema, one markdown file, two
tool responsibilities — consistent with Principle 5 (Code over instruction: field now,
code later) and with the statelessness invariant (the session never reads the backlog
to decide anything; the backlog lives outside the session loop).

### The flow (fallback mode = first-class)

1. **Capture (Phase 2–3, free).** Any role may annotate a finding/recommendation with a
   prose "Project-Wide:" marker. No schema field, no cap at capture — marking is signal,
   not decision (C-4 anti-bloat: default-negative, roles actively promote).
2. **Two-zone Phase 5 view.** The Consensus Document separates `## Task Findings`
   (primary zone, decides now) from `## Project-Wide Findings` (secondary zone, defer
   later), preventing the "critical task disagreement buried among project observations"
   failure mode. Each secondary-zone line: `BLG-… · [severity] · <summary ≤80> · why: <≤60>`.
3. **Promotion gate (operator, single step).** The operator (fallback moderator) collects
   all project-wide marks, applies per-session cap **≤3 total, severity-first**, and
   responds once with batched verbs per C-10: `APPROVE: 1 3 · DISMISS: 2 · DEFER: 4`.
   Approved items become Action Items with `scope: project`. Dismissed items never enter
   the backlog but are logged in the Phase 5 footer ("N marks received, M retained").
   Deferred items enter with `status: deferred` (visible, never hidden — anti-black-hole).
4. **Append (orchestrator + tool).** After consensus lock the orchestrating agent runs
   `tools/extract_project_findings.py --session-dir sessions/<id>/ --backlog-file
   backlog/project-backlog.md`: parses `scope: project` Action Items, validates schema,
   runs dedup (exact normalized-hash → skip with note; near-duplicate → `[DEDUP-CANDIDATE]`
   flag for operator judgment, no auto-merge, no LLM), assigns `backlog_id`, emits a
   structured patch. Operator reviews the diff; orchestrator commits patch + consensus doc
   in ONE atomic commit. Tool crash / invalid entries → artifact set incomplete, operator
   adjudicates manually before commit.
5. **Visibility loop (statelessness-compatible).** Every subsequent session's Consensus
   Document footer carries a one-line backlog mention: active `BLG-…` IDs with status,
   and IDs resolved since the previous session (or `— No cross-session findings.`).
   ~1 line, no new phase, no state machine — the minimum viable feedback keeping the
   channel trusted rather than a black hole.
6. **Emergence.** A backlog entry is raised as a future task brief by copying it into a
   new task brief whose header carries `backlog_id: BLG-<...>` cross-reference. Entry
   status → `resolved` on closure, or `superseded` (with `superseded_by:` reference,
   e.g. when a duplicate of higher severity survives).

## Subjects with Outcomes

| Subject | Outcome | Decision |
|---------|---------|----------|
| SUBJ-001 Carrier object | Agreed | Single carrier: Action Item `scope: task \| project`. `project_wide` on Finding RETIRED at every level (Architect R3 addendum; Ops objection resolved). Roles mark via prose only. `origin_review_id` (e.g. `review-operations`) closes the traceability chain. |
| SUBJ-002 Capture & promotion | Agreed | Free prose marking at Phase 2–3; single promotion gate at Phase 5, operator-curated, cap ≤3 per session total (severity-first), dismissed-excess footer logging. |
| SUBJ-003 Backlog artifact & dedup | Agreed | `backlog/project-backlog.md`, repo root, git-tracked implementation file (AGENTS.md §1.6), OUTSIDE the manifest. `backlog_id` = `BLG-<first-8-of-session-id>-<seq>`, seq = max existing suffix for the prefix + 1 (value-based, race-safe across sessions). Regex `^BLG-[a-z0-9]{8}-[0-9]+$`. Dedup pre-append inside extraction tool; candidates adjudicated by operator. |
| SUBJ-004 Lifecycle | Agreed | Entry `status` enum: `open / deferred / resolved / superseded`; operator-touched, prose-level in fallback, enum validity checked by tool. Emergence via `backlog_id` cross-reference in new task-brief header. No state machine; statelessness preserved (session never reads backlog for decisions). |
| SUBJ-005 Anti-abuse & audit | Agreed | Default-negative marking + session-level cap at gate (not per-role capture cap) + footer logging + mandatory provenance (`origin_session`, `origin_role`, `origin_review_id`, `justification_hash` = sha256 of summary+justification at capture time) + git atomic-commit integrity + `check_all.py` advisory backlog-schema group. Trust rests on provenance, not completeness; residual risks (fuzzy-dedup misses, delayed status updates) accepted. |
| SUBJ-006 Consolidated recommendation | Agreed | The flow above; Variant C core adopted, Variant B reduced to ID-linkage idea, Variant A's registry flag and CA-5 rejected. |

## Mandatory Implementation Constraints

| # | Constraint | Source |
|---|-----------|--------|
| C-1 | Sole carrier is Action Item `scope: enum(task,project)` (default `task`) on the Consensus Document schema. NO `project_wide` field on the Finding schema anywhere. Roles mark project-wide concerns by prose annotation only. | Architect R3 ↔ Ops convergence; all roles |
| C-2 | Single promotion gate at Phase 5: operator curates marks, per-session cap ≤3 (aggregate across roles), severity-first ordering; footer logs "N marks received, M retained" for dismissed excess. No per-role capture caps. | HCD cap analysis; R&S R2 fork-1 (per-role capture cap rejected — suppresses valid signal) |
| C-3 | Consensus Document gains a two-zone findings structure: `## Task Findings` and `## Project-Wide Findings`; secondary-zone line format `BLG-… · [severity] · summary ≤80 · why ≤60`. Hash fields never appear in the operator-facing Phase 5 block (audit-only, collapsed in file). | HCD; Ops cost check (+~20% consolidation lines, accepted) |
| C-4 | Batched operator verbs at the gate, single numbered reply per C-10 precedent: `APPROVE: … · DISMISS: … · DEFER: …`. DEFERRED entries enter backlog `status: deferred`, visible; DISMISSED never enter, footer-logged only. | HCD; C-10 precedent (sess-post-council-questionnaire-v2) |
| C-5 | Backlog = `backlog/project-backlog.md` at repo root: git-tracked, manifest-EXCLUDED (implementation-file territory, §1.6; governance note in file header). Entry fields (9): `backlog_id`, `summary ≤80`, `origin: <session-id>/<role>`, `related_subjects` (≥1 SUBJ-XXX, ≤3), `severity`, `impact ≤60`, `status`, `justification_hash`, `link_to_task_brief` (nullable, hidden when empty). ≥1 originating `SUBJ-XXX` is mandatory — orphan entries invalid. | HCD reconciled schema; R&S `blocking_subject` rule; manifest-exclusion (R&S R2 fork-4, Ops OQ1) |
| C-6 | `backlog_id` format `BLG-<first-8-chars-of-session-id>-<seq>`, seq = max suffix + 1 for the prefix (value-based, safe across aborted/parallel sessions). Regex `^BLG-[a-z0-9]{8}-[0-9]+$`. Global monotonic counter REJECTED (read-modify-write race). | Architect R3 ↔ Ops fork-3 |
| C-7 | Write path: orchestrating agent is SOLE writer; appends only via `tools/extract_project_findings.py` patch, reviewed by operator as diff, committed atomically WITH the consensus doc. Manual prose-append by any agent PROHIBITED; operator typing from scratch PROHIBITED. Tool failure = incomplete artifact set, manual adjudication. | Ops (R1 sole-writer, R2 hybrid); silent-corruption failure mode |
| C-8 | Dedup pre-append inside the extraction tool: exact match = normalized-text sha256 (lowercase, punctuation stripped, whitespace collapsed) → skip with note; near-duplicate = flagged `[DEDUP-CANDIDATE]`, operator decides (approve/merge/dismiss); no auto-merge, no LLM/semantic similarity at MVP. | Ops fork-2; R&S R2 fork-3 (semantic dedup without LLM rejected as non-deterministic noise) |
| C-9 | `justification_hash` = sha256 over the originating finding's summary+justification text captured at marking time; timestamp provenance = original review time, not promoter time (no backdating). `check_all.py --backlog-schema` advisory group validates: ID format/regex, uniqueness, required fields, hash hex-format, enum-valued `status`, optionally hash-reachability ±2 sessions. Exit 0/1, never blocking. | R&S provenance rule + anti-backdating caveat; Ops tooling division |
| C-10 | Visibility: each session's Consensus Document footer includes the one-line backlog mention (active IDs + resolved-since-last, or "No cross-session findings"). No new `phase_state` values, no new protocol phase, no state machine. | HCD fork-4; C-2 precedent (no new enum values) |
| C-11 | Rejected for MVP: CA-5 Backlog Synchronizer (persistent agent = deleted-statefulness machinery); Cross-Session Orchestrator / sibling sessions; `out-of-scope-finding` escalation reason (escalation stays blocking-semantics only); `origin_backlog_id` schema field (header cross-reference suffices); severity-adjusted auto-dedup (operator ties severity breaks). | Ops R1 critical; R&S OQ2; unanimous |

## Rejected Alternatives

- **Variant A (Finding `project_wide` registry + CA-5)** — dual-carrier truth duplication;
  CA-5 re-introduces stateful service machinery explicitly deleted in the v2
  reconstruction. The flag survives nowhere, not even as internal convention.
- **Variant B (escalation reason + sibling sessions)** — heavyweight for MVP; requires
  Cross-Session Orchestrator. Its one useful piece — ID-based linkage from finding to
  future task brief — is kept as the `backlog_id` ↔ task-brief-header reference.
- **Global monotonic `BLG-NNN`** — read-modify-write race in a stateless protocol.
- **Per-role capture caps** — perverse incentive to suppress valid findings; cap belongs
  at the promotion gate.
- **Post-session dedup sweep** — replaced by pre-append dedup (undeduplicated pollution
  is permanent).

## Reservations

None. All four roles concluded `agree` (Ops moved concerns → agree after Architect's
Round 3 retirement of `project_wide`; Architect moved concerns → agree after single-carrier
convergence).

## Open Questions (deferred, non-blocking)

1. Whether a future Moderator hard-enforcement pass should also forbid a `scope: project`
   Action Item whose `justification_hash` does not resolve (currently ±2-session
   reachability is optional/advisory).
2. Whether `created_at` should be re-added as a 10th field for trend analysis (dropped in
   HCD's schema merge in favor of `impact`; date is derivable from session provenance).
3. Backlog rotation policy at scale (when `project-backlog.md` gets large enough to need
   an archive file + split convention).

## Action Items

1. `docs/en/service-contract/index.md` — Action Item schema: add `scope: enum(task,project)`
   (default `task`) + provenance fields (`origin_session`, `origin_role`, `origin_review_id`,
   `justification_hash`); Consensus Document two-zone findings sections; footer backlog-mention
   line requirement. NO Finding schema change.
2. `docs/en/protocol-core/index.md` — Phase 5 promotion-gate semantics: prose marking
   convention, ≤3 severity-first cap, APPROVE/DISMISS/DEFER batch verbs, footer logging,
   one-line visibility mention. (Draft-side wording for v2; EN docs per Documentation
   Worker after operator approval.)
3. `draft/index.md` (+ consolidation prompt / task-brief template as needed) — fallback
   procedure: two-zone layout, batch verb block example, orchestrator write path steps 1–5,
   governance note in backlog file header, `backlog_id:` header field on task briefs raised
   from backlog.
4. `tools/extract_project_findings.py` (new) — parse → validate → dedup → patch per C-7/C-8;
   exit codes: 0 clean patch, 1 candidates awaiting operator resolution.
5. `tools/check_all.py` — new advisory `backlog-schema` rule group per C-9.
6. `backlog/project-backlog.md` — create seed file with governance header
   (git-tracked, manifest-excluded, sole-writer rule stated).
7. WIP.md — task entries for items 1–6 (orchestrator, this session's commit).

## Downgraded Critical Findings

- Ops [critical] "dedup at scale requires an active agent" — RESOLVED by design
  (pre-append tool + operator adjudication), not by downgrade; the demanded "active
  agent" became a script, preserving the finding's substance while rejecting CA-5.
- R&S [critical] "inflation attack / untraceable entries" — RESOLVED by design
  (gate cap + footer logging + mandatory provenance/hash), substance retained in C-2/C-9.
