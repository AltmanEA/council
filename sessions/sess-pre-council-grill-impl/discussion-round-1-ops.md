# Operations Engineer Discussion Round 1

## Position Adjustments

- **Crash/resume (item 1):** Revised. The R&S `pre_phase_0:{state,...}` manifest marker and my "durable signals before CA-3" are **complementary**, not competing. Both are required: manifest gives the state-machine resume gate; disk signals give the token-saving shortcut on re-run. The minimal ordered write sequence is:
  1. Write `ca3-signals-*.jsonl` per active role (role concerns, atomic temp→rename), emit `{agent:ca3-signal-*}` to `ca-run.jsonl`.
  2. If CA-3 succeeds → write `ca3-clarify.jsonl` (synthesized questions), emit trace record.
  3. On operator answer commit → atomic overwrite of `task-brief.md` with archived v1 under `service-agents/brief-archive/v{N}.md`, increment `brief_version` in manifest, set `pre_phase_0.state = complete`.
  4. Resume check: if `pre_phase_0.state == complete`, skip all Pre-Phase 0 steps; if only step 1–2 exist, skip signal collection but re-run CA-3 only if `ca3-clarify.jsonl` is missing/corrupted.

- **Artifact naming (item 2):** Concede — `ca3-clarify.jsonl` is already the canonical path in `protocol-core` §Service Agents. I withdraw the `ca3-synthesis.jsonl` proposal. Role signals can live as separate per-role files during collection (`ca3-signals-<role>.md` or `.jsonl`) and the synthesized output goes into the canonical `ca3-clarify.jsonl` as structured records. The consolidation goal (O(1) session directory growth) still holds for the *synthesis* artifact; raw signals remain per-role only during the transient collection phase. In fallback mode, per-role Markdown signal files are acceptable since they're manually authored.

## Resolutions

1. **Crash/resume durable sequence:** As detailed above — four ordered writes (signal files → ca3-clarify.jsonl → amended brief + manifest bump → pre_phase_0.complete flag). Manifest marker enables crash-resume detection; signal files enable token-saving on resumption after signal collection failure only.

2. **Artifact naming:** Keep `ca3-clarify.jsonl` as the single canonical CA-3 output artifact. Transient per-role signal files are fine for collection. Consolidation applies to synthesis output only.

3. **Open questions resolved:** (a) Scenario schema §Schema line 51 confirms `enable_clarification_pass` defaults to `false` — opt-in by default; (b) `brief_version` starts at 1 for the original brief; CA-3 pre-council bumps to 2, post-council Clarification Round would bump to 3+ — monotonic, no collision; (c) Fallback mode: the orchestrating agent IS an LLM, so synthesis does require a call, but it is a single short pass (~2K input from role signals, ~1K output for ≤5 questions). Total additional cost in fallback: one extra LLM call on top of N role calls. Cost-neutral relative to code-mode where the same `[draft]` prompt contract runs against an advisor model.

4. **ca-run.jsonl partitioning:** Dropped for MVP. Maximum simplicity wins — append-only global log with advisory integrity checks via `check_all.py` suffices at current scale. Revisit only if single-writer lock contention is observed empirically.

5. **Final per-session worst-case budget (core roles, extended off):** Files: `task-brief.md` (overwritten), `ca3-clarify.jsonl` (one file), N× `ca3-signals-<role>.md` transient (≤3), answers area within brief v2 delta note, modified manifest, ca-run.jsonl entries (N+1). Total new persistent files: 5–7. Tokens: ~6–9K total (N×~1.5K role calls + ~3K CA-3 synthesis). Skip-guard for Simple/meta tasks must land in both `execution-runtime` (§Phase State Machine guard row + §Crash Semantics extension) and `draft/index.md` (Pre-Phase 0 procedure block: "if session_class is simple or meta, skip entire clarification pass").

## Remaining Disagreements

- Architect's question about `awaiting-operator` semantic ambiguity between escalation and clarification contexts: Ops side — sharing the value is fine provided `pending_operator_action` distinguishes ("CA-3 clarification questions" vs escalation reason). No new enum needed. Still prefer documenting this explicitly rather than introducing `clarification-pending`.

## Status
agree

## Escalation Reason
(n/a)
