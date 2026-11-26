# Reliability & Security Specialist Review

## Summary Position

The Hybrid A+ pre-council clarification pass introduces non-trivial failure surfaces across three areas—synthesis reliability, crash-recovery gaps, and hash-chain provenance—that are currently underspecified and must be closed before implementation.

## Key Findings

- [HIGH] **CA-3 Synthesis Failure Mode (SUBJ-001)**: When CA-3 fails to produce output (LLM outage, prompt violation, timeout), the protocol lacks an explicit fallback decision tree. The task brief asks "proceed with role concerns verbatim? skip pass?" but neither option is codified. Without a deterministic default, the orchestrating agent could silently drop concerns *or* leak un-filtered role outputs into Phase 1 as de-facto brief content. Guard: mandate `on_ca3_failure: escalate_to_operator` as the only safe default, presenting raw role signals to the operator with a recommendation to either accept them or abort the clarification pass entirely. This converts a silent corruption vector into an explicit operator choice.

- [HIGH] **Crash/Resume Mid-Pass Gap (SUBJ-002)**: The execution-runtime §Crash Semantics provides resume-at-phase-boundary only, but the CA-3 clarification pass straddles the `0→1` boundary as an atomic block: CA-2 output → role signals → CA-3 synthesis → human answers → brief_version bump → Phase 1. A crash after CA-2 completes but before brief_version is bumped leaves the session at Phase 0 with locked core roles valid but stale—resuming re-runs CA-2, producing different results (LLM non-determinism), potentially yielding different roles or a different brief_version base. Guard: persist a `pre_phase_0.complete` marker in `manifest.json` (as a boolean flag under `artifacts`, e.g., `clari_pass_complete: false`) so the runtime knows the pre-phase block already ran and skips CA-2 replay on resume; require atomic `brief_version` bump coupled with artifact rename (`task-brief-v{N}.md`) using the same temp→fsync→rename pattern as phase files (§Persistence Mechanics).

- [HIGH] **Hash-Chain Integrity Across Brief Versions (SUBJ-003)**: When `brief_version` transitions from 1 to 2, the manifest's `previous_manifest_hash` chain continues normally—but nothing binds the CA-3 answers file to its originating brief version in the hash chain. An adversarial operator (or corrupted file) could replace a `task-brief-v2.md` with modified text while leaving `brief_version: 2` intact. The existing `consensus_hash` mechanism (service-contract §ConsensusVerdict) cross-checks `brief_version` *at resolution*, not at brief amendment time. Guard: include a hash of the brief file body in the `ca3-clarify.jsonl` record (field `brief_snapshot_hash`), and validate it against `sha256(task-brief-v{brief_version}.md)` at the start of every Phase 1 role invocation. Any mismatch immediately flags `PROT.003:broke_brief_chain`.

- [MEDIUM] **Consensus Document Binding Ambiguity (SUBJ-003)**: The consensus document from `sess-pre-council-grill-v2` declares Hybrid A+ as DECIDED, but the brief for `sess-pre-council-grill-impl` binds to engine `v0.6.1@ab9ae1f` and references the consensus doc as a premise. There is no manifest-level linkage between the consensus document's hash and the task brief's origin. If the consensus document is edited post-commit (e.g., via manual drift), the implementing session still runs against stale premises. Guard: record `consensus_document_ref` (path + sha256) in the SessionManifest's `task_ref` field alongside `task-brief.md`, making the binding auditable by `check_all.py`.

- [MEDIUM] **Provenance Gap in Fallback Mode (SUBJ-004)**: Fallback sessions lack `events.jsonl` (§Namespace Rule exemption), meaning the trace infrastructure (`ca-run.jsonl` with `{timestamp, agent, input_hash, output_hash, decision, operator_overridden}`) has no event log anchor. In fallback mode the orchestrating agent writes `ca-run.jsonl` manually; there is no mechanism to prevent duplicate entries, tampering, or loss during concurrent edits (the `.lock` advisory lock covers JSON persistence but fallback bypasses it). Guard: in fallback mode, adopt a simplified append-only log with monotonic sequence numbers written to `sessions/<id>/ca-run.jsonl` using write-once semantics (append, never rewrite); enforce read-back verification via `tools/check_drift.py --phase4`.

## Recommendations

1. Add an explicit `[on_ca3_failure]` configuration entry to the scenario schema defining exactly one deterministic behavior (reject recommended: `escalate_to_operator`), removing any ambiguity from the orchestrator's interpretation.

2. Extend the manifest schema with a `pre_phase_0` object containing `{state: pending|complete, completed_at: timestamp, brief_version_before: int}` so crash-resume knows whether the full clarification block executed.

3. Require `brief_snapshot_hash` (sha256 of the brief body at time of CA-3 answer merge) in both `ca3-clarify.jsonl` records and the `TaskClarifierOutput` artifact, validated at the start of each Phase 1 role invocation.

4. Bind the consensus document reference into the task brief header as a mandatory field (`preceding_consensus_sha256:`) and propagate it into SessionManifest for audit tooling.

5. Define a minimal fallback-mode trace contract: even without `events.jsonl`, `ca-run.jsonl` must carry sequential monotonically-increasing `sequence_id` integers, and `check_all.py` must verify no gaps or reversals.

## Open Questions

- Should CA-3 synthesis failures be treated identically to operator non-response (both route to `awaiting-operator`), or should a CA-3 technical failure carry a different `escalation_reason` (e.g., `service-unavailable`) to distinguish automated vs human-blocked paths?

- Does the single-pass constraint for role signals (≤2 concerns each) provide sufficient anti-stall protection, or should a token/capacity guard exist on the total synthesized output (not just question count)?

- How does the brief versioning mechanism interact with the post-council Clarification Round's own `brief_version++` increment? Two consecutive `++` operations within the same session lifecycle: do we risk collisions between `task-brief-v2.md` (pre-council) and `task-brief-amended.md` (post-council)?

## Status
concerns

## Escalation Reason
risk-threshold-breach
