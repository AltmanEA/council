# Target Task — brief-header rule group in check_all.py

Operator-approved via WIP task #3 + consensus `sessions/sess-v3-debt-fix4/consensus-doc.md`.

## Goal

Add advisory rule group `brief-header` to `tools/check_all.py` that mechanically
sanity-checks the Provenance header of session task briefs. Advisory, ceiling medium,
NEVER gating.

## Whitelist (writable)

- NEW: `tests/test_check_all_brief_header.py` (unittest; default whitelist `tests/test_*.py`).
  For iteration 2 the operator explicitly authorizes ADDING tests T11/T12 to this same
  file (append-only; existing 18 tests must not be altered).
- EXISTING, operator-listed in WIP task #3: `tools/check_all.py`
- EXISTING, operator-listed in WIP task #3: `tools/README.md` (prose contract, AGENTS.md §1.7)

All other paths read-only. Deny list in path-gate.sh always wins.

## Required behavior (from consensus SUBJ-004 / SUBJ-005)

Register `brief-header` as a new rule group, special-cased in `scan()` (no `_Corpus`,
like ca3-skipguard), reusing `_brief_files_under_sessions()` and the helpers.

Target files: `sessions/<id>/task-brief*.md` **that carry a Provenance header**
(a `worktree-path:` field line, same anchor as `_has_session_provenance`).

THREE MANDATORY INVARIANTS:
1. **exempt-before-parse** — if a brief has NO Provenance header (no `worktree-path:`
   field line), emit ZERO findings for it and do NOT run any field parsing on it.
2. **header-only extraction** — read fields only from the Provenance header block,
   stopping at the first blank-line-then-`##` section / first `###`/`##` heading after
   the header. Prose occurrences of a pin token later in the file MUST NOT match.
3. **distinct finding namespaces** — every finding id is prefixed `brief-header*`
   (e.g. `brief-header-alias`, `brief-header-placeholder`, `brief-header-mode`,
   `brief-header-analyzer`); never collide with `ca3-skipguard` / `wal-vs-guard`.

Check A — pin form, at presence of a sha-bearing field — **ONLY `engine:` and
`arbiter:`** (two-pin contract, consensus SUBJ-001 / arbiter-gate-rules rule 2).
DO NOT check `pin:`: the template documents `pin:` as the freeze-tag `draft-freeze-<N>`
(e.g. `draft-freeze-1`), a legitimate non-sha form; checking it is out of scope.
- canonical form: `(semver|draft)@<7+hex>`, i.e. value token matches
  `^(v?\d+\.\d+\.\d+|draft)@[0-9a-fA-F]{7,}` (a trailing parenthetical note is allowed).
- value `n/a ...` is legal (non-gate sessions) → not a finding.
- **alias** rejection: a value beginning with a forbidden alias prefix
  (`v2-latest@`, `v1-latest@`, `latest@`, `master@`) → finding `brief-header-alias`
  (medium). The alias set MUST be a module-level constant `_KNOWN_PIN_ALIASES` (a set)
  with a one-line origin comment per entry; iterate membership, no inline hardcoding.
- **placeholder** rejection: value exactly `draft@9662fb7` (COPY-ME stub) → finding
  `brief-header-placeholder` (medium). Distinct id from alias.
- any other non-canonical, non-`n/a`, non-alias, non-placeholder value → finding
  `brief-header-pin-form` (medium).
- Missing `arbiter:`/`engine:` is NOT a finding (narrow scope; template owns optionality).

Check B — MODE:
- If a `mode:`/`MODE:` field is present, its first value token must start with one of
  the four known modes: `operational`, `dev-engine`, `dev-dogfood`, **`fallback`**.
  (`fallback` = legitimate v1-era operational mode — the v1 regulation is "Subagent
  Fallback Mode"; flagging it is the alarm-fatigue avalanche forbidden by SUBJ-005.)
- Unknown value token (none of the three is a prefix) → finding `brief-header-mode`
  at **low** severity (operator decision warn-low). A parenthetical suffix after the
  known token is allowed (e.g. `dev-dogfood (arbiter session …)` is OK).
- Absent mode field → not a finding.

Check C — analyzer_enabled ↔ Classification consistency (per BLG-sess-fix-4 annotation):
- Read `analyzer_enabled` and `Classification` fields from the header.
- Classification contains `Complex` (case-insensitive) AND `analyzer_enabled` value
  starts with `false` AND there is NO documented reason on the same line
  (reason = the value line contains any of `—`, `(`, `)`, `because`, `meta`, `economy`,
  `simple`, `operator`, or an em-dash) → finding `brief-header-analyzer` at **medium**.
- Classification `Moderate` + analyzer_enabled `false` (no reason) → same finding at
  **low**.
- Absent either field → not a finding (legacy exempt by construction).
- Use the existing `_field_declaration`-style tolerant parse; low-confidence parse →
  emit nothing (never crash).

Severity ceiling: medium. Never gating. Missing/unreadable files skipped, never crash.

## Test command

`python3 -m unittest tests.test_check_all_brief_header -v`

## Acceptance (deterministic, isolated-tree fixtures — mirror tests/test_check_all_ca3_skipguard.py)

T1 alias: engine value `v2-latest@0229e50` → exactly one `brief-header-alias`, medium.
T2 placeholder: engine `draft@9662fb7` → exactly one `brief-header-placeholder`.
T3 malformed: engine `latest-sha` → exactly one `brief-header-pin-form`.
T4 clean canonical: engine `v2.0.0@0229e50`, arbiter `n/a (не gate)` → 0 findings.
T5 dogfood clean: mode `dev-dogfood`, engine `draft@23a8186`, arbiter `v0.6.1@3d29792`
   → 0 findings.
T6 headerless brief (no worktree-path line, but containing `draft@9662fb7` in body) →
   0 findings (proves exempt-before-parse AND header-only extraction together).
T7 header-only: valid header, but body contains a line `The window pin was
   draft@9662fb7` → 0 findings (proves prose is not scanned).
T8 mode unknown: mode `dev-hotfix` → exactly one `brief-header-mode`, low.
T9 analyzer: Classification `Complex`, analyzer_enabled `false` (no reason) → one
   `brief-header-analyzer` medium; with a reason suffix → 0 findings.
T10 amended: `task-brief-amended.md` checked like task-brief.md.

T11 pin-tag exempt: header `- **pin:** draft-freeze-1` together with canonical
   `- **engine:** draft@23a8186` and `- **arbiter:** v0.6.1@3d29792` → 0 findings
   (pin: carries the freeze-tag, NOT checked; proves pin: is not sha-bearing).
T12 fallback mode exempt: `- **mode:** fallback` + canonical engine → 0 findings
   (v1-era operational mode whitelisted).

Registration / dispatch: registering `brief-header` in `_RULES_BY_GROUP`, `RULE_DISPATCH`,
excluding it from `docs_needing_corps`, and adding `check_brief_header(root)` dispatched
in `scan()`.

LIVE-CORPUS ACCEPTANCE (orchestrator-verified, not a unit test): from repo root,
`python3 tools/check_all.py --rule brief-header` must report EXACTLY 5 findings —
1 × brief-header-alias (sess-v3-debt-sel5), 4 × brief-header-placeholder
(sess-gate-1/2/3, sess-rehearsal-1) — and ZERO brief-header-pin-form, ZERO brief-header-mode,
ZERO brief-header-analyzer, ZERO on any headerless legacy brief. Any deviation = not pass.

## prose contract (same changeset — AGENTS.md §1.7, binding)

`tools/README.md`: add a `brief-header` row to the tool-table rule-groups list (the
long line ~20) AND a row to the §Rule coverage table describing: predicate scope,
severity ceiling medium, never-gating, and an expected-corpus note
(«targets Provenance-headed briefs; 41 headerless legacy briefs yield 0 findings by
design; known live defects = 5 pin-form findings on historical gate/rehearsal briefs»).

## Out of scope

No change to ca3-skipguard / wal-vs-guard code. No docs/ edits. No commits by subagents.
