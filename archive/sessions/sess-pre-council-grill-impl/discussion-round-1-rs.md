# Reliability & Security Specialist Discussion Round 1

## Position Adjustments
- Reaffirm: all HIGH findings are valid; guards evolve but failure modes persist without explicit contracts.
- Adjust SUBJ-003 hash-chain guard: accept single-canonical `task-brief.md` with archive under `brief-archive/v<N>.md`; `brief_snapshot_hash` binds to current `task-brief.md` SHA-256 at amend-time, validated at every Phase 1 role invocation boundary. A simultaneous atomic batch-write of overwrite + archive copy is required to prevent crash-between-write gaps.
- Adjust fallback trace: consolidate Ops' `ca3-synthesis.jsonl` request and HCD's `grill-session.md` convenience into a single mandatory fallback artifact set — the `.jsonl` carries structured audit data; the Markdown is cosmetic only.

## Resolutions

1. **Brief artifact layout:** Single canonical `task-brief.md` with atomic overwrite and archive of prior versions under `sessions/<session-id>/service-agents/brief-archive/v<N>.md`. Hash-chain guarantee shifts from filename-matching to `brief_snapshot_hash` validation: at CA-3 answer merge time, compute `sha256(task-brief.md)` and record it in every `ca3-clarify.jsonl` record (`brief_snapshot_hash` field). At the start of each Phase 1 role invocation, recompute `sha256(task-brief.md)` and compare against the stored hash; mismatch → `PROT.003:broke_brief_chain`, session blocked from proceeding to Individual Review until operator resolves. The archive files themselves carry no chain-integrity responsibility—they exist only for audit review and post-mortem reconstruction.

2. **State machine reuse:** Accept `awaiting-operator` shared state. Minimal manifest marker: add `clari_pass_active` (boolean) to SessionManifest — when `true` during `awaiting-operator`, the runtime knows the pre-phase block ran and Phase 1 resumes on resolution receipt (no re-running CA-2/CA-3). Add `resume_phase: 1` in the operator response envelope. Crash-sequence guarded by: (a) `clari_pass_active` prevents CA-2 replay, (b) `brief_snapshot_hash` in `ca3-clarify.jsonl` proves brief was amended before crash, (c) on resume, the orchestrator reads `ca3-clarify.jsonl` + `answers.md` (or their fallback equivalents), skips re-collection, proceeds directly to Phase 1. Atomic batch-write: `task-brief.md` overwrite AND `brief-archive/v1.md` copy must succeed together (temp→fsync→rename pair, both committed or neither).

3. **CA-3 failure escalation_reason:** Use `information-gap` — CA-3 technical failure produces exactly the same operational situation as operator non-response relative to protocol flow: roles cannot proceed to Individual Review because critical input is missing, and the operator must choose between providing alternative input (re-run), accepting raw signals, or aborting. Distinguishing automated vs human-caused blocking via enum extension risks future abuse (any service-layer fault could claim its own reason). The `actor.kind = service` field on the `escalation.opened` event already carries the provenance signal without bloating the frozen enum. The `precheck.unavailable` stub (service-contract line 205) further confirms this pattern — reserved future faults map to existing reasons, new enumerations are deferred. Guard: mandate `on_ca3_failure` scenario parameter defaults to `escalate_to_operator` with implicit `escalation_reason: information-gap`; operator may override to `abort` (blocks session) but never to `proceed_role_signals_verbatim` without explicit `operator_approval: true` flag in the manifest.

4. **Fallback trace minimum:** One artifact suffices for structural audit — `sessions/<session-id>/ca3-synthesis.jsonl` containing all records from a single CA-3 run (role signals, synthesized questions, trace entries), with monotonically increasing `sequence_id` integers starting at 1 per session. Write-once semantics (append-only, no rewrite). The optional `grill-session.md` is purely operator-facing presentation. `check_all.py --phase4` validates sequence-gaps, monotonicity, and that every `sequence_id` has a corresponding `output_hash` matching a stored artifact. This satisfies the R&S audit requirement (tamper-detectable append log) while meeting Ops' O(1) file-count constraint and HCD's single-edit model.

5. **Finding closure status:**
   - CLOSED by guards: High finding [SUBJ-003] hash-chain integrity (atomic overwrite + `brief_snapshot_hash` + archive batch-write provides equivalent protection to versioned files).
   - REMAINING open: [SUBJ-001] CA-3 synthesis failure (mitigated by `information-gap` escalation + `operator_approval` override gate, but silent-proceed vector still exists if the orchestrator ignores the mandate — requires tooling enforcement).
   - REMAINING open: [SUBJ-002] crash/resume mid-pass (fully resolved by `clari_pass_active` marker + hash-chained evidence reading on resume).
   - REMAINING open: [MEDIUM] consensus document binding (SUBJ-003) — still requires adding `preceding_consensus_sha256` to task brief header; unchanged position.
   - REMAINING open: [MEDIUM] fallback provenance gap — resolved by `ca3-synthesis.jsonl` with monotonic `sequence_id`; unchanged position on audit sufficiency.

## Remaining Disagreements

- Architect's atomic batch-write promise (overwrite + archive in one operation) is correct in principle but unspecified in practice: what concrete mechanism guarantees both files land together? A rename is atomic for a single file; two renames require either a hardlink trick or the orchestrator treating both as one logical write unit. Without specifying the mechanism, a crash between the two renames creates divergence. This must be codified before commit.

- HCD's `grill-session.md` consolidation proposal conflicts with the mandatory `ca3-synthesis.jsonl` structure: if Grill merges signals, synthesis, and answers into one Markdown file, the JSONL becomes redundant for fallback mode unless we define a clear boundary (JSONL = audit record, Markdown = operator view). Need explicit statement that both may coexist without contradiction.

## Status
concerns

## Escalation Reason
risk-threshold-breach
