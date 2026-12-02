# Operations Engineer Review

## Summary Position
Hybrid A+ adds bounded operational cost — approximately 4–8K tokens and one extra pass before Phase 1 for non-simple sessions — and is production-sustainable provided skip rules are enforced strictly and stale cross-references are updated atomically with protocol changes.

## Key Findings

- [low] **Token cost is bounded.** Each of N activated roles emits ≤2 single-pass concerns (~500–1500 tokens total input per role, one short LLM call). Core (3 roles) = ~3–6K tokens + CA-3 synthesis (~2K input, ~1K output). Extended roles add proportionally. This is negligible vs. Phase 1 Individual Reviews (~80–120K tokens) and consistent with the post-council Clarification Round precedent (~6–24K for one learning round across fewer roles, `sess-post-council-questionnaire-v2`). Latency impact: one extra interstitial pass before Phase 1; worst-case ~3–8s wall-clock on typical harness concurrency, assuming synchronous sequential role invocations in fallback mode. Parallel subagent launches would halve this.

- [medium] **File-count growth scales linearly with active roles.** Under fallback layout (§Session workspace convention), a full grill adds: `ca3-signals-<role>.md` × N (or consolidated `ca3-signals.jsonl` / `ca3-clarify.jsonl`), plus `task-brief-v2.md` (amended brief), plus `answers.md` equivalents (operator Q&A). For 3 Core roles → 4–5 extra files; with Extended → up to 7–9. This is acceptable but grows unbounded if roles proliferate beyond the current cap of 5; recommend a single consolidated artifact (`ca3-synthesis.jsonl` containing both signals and synthesized questions) rather than per-role signal files to keep session directory size O(1) relative to role count.

- [medium] **Skip rules are the primary cost guardrail.** Session economy (§Service Agents) already skips CA-1/CA-2/CA-3 for Simple tasks (all D1–D4 green) and meta-tasks, even with `enable_clarification_pass: true`. This must remain an unconditional guard in the Moderator state machine: `if (session_class == simple || session_class == meta) { skip_all_pre_phases() }`. Without this guard, every trivial task accrues ~5K tokens and one extra round-trip for zero marginal insight, violating the diminishing returns principle stated in §Role Activation Rules. Fallback mode must replicate this guard explicitly in `draft/index.md`.

- [high] **Audit trail size worst case grows per-session.** Each grill session adds: one `ca-run.jsonl` record per role signal (N entries), one CA-3 trace entry, one `ca3-clarify.jsonl` output, one `task-brief-v2.md`, one answers artifact, and one modified manifest. Over hundreds of sessions, `ca-run.jsonl` (shared global append log) becomes the dominant file — it already records every service-agent invocation. Mitigation: ensure `check_all.py` validates trace integrity periodically (not just advisory at commit time) and consider partitioning `ca-run.jsonl` by session or year to avoid single-writer lock contention on append under load.

- [medium] **Crash/resume semantics undefined for interrupted clarification pass.** The execution-runtime §Crash Semantics supports resume at phase boundaries only; the Hybrid A+ grill is a Pre-Phase 0 step (between CA-2 and Phase 1), not a phase boundary. If the Moderator crashes after collecting role signals but before writing the synthesized questions, the next run may re-collect signals (wasting tokens) or fail validation. Recommendation: write role signals to durable artifacts *before* invoking CA-3, so resume can detect partial progress and skip re-collection.

- [medium] **SUBJ-005 propagation hygiene has concrete gaps.** `execution-runtime` §Phase State Machine table and surrounding text mention only CA-1/CA-2 — CA-3 is absent from state machine prose despite being documented in `protocol-core` §Pre-Phase 0 step 5. `planned-architecture/layer-1.md` does not exist in `draft/planned-architecture/` (file was not found, confirming it's either outside `draft/` or not yet created — agent MUST check alternate locations). Task-brief template field `enable_clarification_pass` exists in the task-brief (confirmed present), but `draft/session-task-brief-template.md` likely lacks this field — needs verification and inclusion in the same atomic changeset as the protocol update. All propagation fixes must be part of the same commit as the CA-3 contract change to avoid drift.

## Recommendations

- Consolidate CA-3 inputs into a single `ca3-synthesis.jsonl` artifact (role signals + synthesized questions + traces) rather than spawning per-role signal files; this keeps session directory growth O(1) and simplifies crash-resume detection.
- In fallback mode, codify the simplified grill procedure explicitly in `draft/index.md`: scenario-preview approval → one parallel pass per role (≤2 bullets each) → orchestrator synthesizes ≤5 tagged questions → operator answers → amend brief → proceed to Phase 1. Prohibit any multi-turn iteration. Store results as `sessions/<id>/ca3-synthesis.jsonl` + `task-brief-v2.md`.
- Enforce the simple/meta skip rule at the orchestration layer (Moderator code path AND fallback procedure) with an explicit early-return, and record `skipped_because: simple_session` in the manifest.
- Add a pre-check in the crash-resume logic: if `ca3-synthesis.jsonl` exists and is valid, skip role signal collection on resume. Write signals durably before calling CA-3.
- Update ALL stale references (execution-runtime state machine text, planned-architecture docs, template fields) in the same atomic commit that lands the CA-3 contract in `protocol-core`; use `check_drift.py --phase4` plus `gen_manifest.py --check` to verify consistency before committing.

## Open Questions

1. Should `enable_clarification_pass` be scenario-default (`true`) or opt-in per-scenario? Defaulting `true` ensures coverage but adds tokens to every session; defaulting `false` reduces cost but requires explicit operator intent. Current consensus implies `true` for relevant scenarios — confirm this is scoped.
2. What is the exact hash-chain link point for `task-brief-v2.md` relative to the original brief? Does the manifest `brief_version` increment start at 1 (original) or 2 (first amendment)? The post-council precedent uses `brief_version++`, implying the original is v1.
3. How does the fallback orchestrator handle CA-3 synthesis when operating without an LLM-backed `[draft]` clarifier contract? Can the deterministic moderator generate the ≤5 prioritized questions from raw role signals without LLM assistance, or is a minimal LLM call always required in fallback?

## Status
concerns

## Escalation Reason
risk-threshold-breach — undefined crash-resume semantics for the grill pass could cause silent state divergence (duplicate signals, lost operator answers) in production runs; requires explicit durable-artifact gating before escalation threshold is reached.
