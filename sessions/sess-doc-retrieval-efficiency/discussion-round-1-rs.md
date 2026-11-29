# Reliability & Security Specialist — Round 1

## Reaffirmed
**Rec1 (manifest freshness hook at agent startup)** stands. Per-subagent hash comparison on session start is structurally necessary — the manifest is the single path-resolver; its corruption/degradation is the root cause of SUBJ-001/SUBJ-003 failures. This remains essential regardless of how we implement the signal mechanism. Rec4 (prose-contract verification tool) also reaffirmed: unverified prose contracts caused prior regression (sess-translate-automation); automated detection is a minimal viable control that does not conflict with advisory-only exit codes.

## Adjusted
**Rec2 revised:** Reject my original "make check_all exit codes gating." The operator principle "Commit audit as primary error control — exit codes NEVER gating" (AGENTS.md §1.5/§2) is non-negotiable architecture policy. Instead: **verify-and-signal**. `check_all.py` continues exit 0/1/2 advisory, but its output format includes structured `manifest_hash_expected` / `manifest_hash_actual` fields. Agents compare at startup; on mismatch, emit explicit structured alert (`security_integrity_warning: true`) before proceeding. This preserves advisory semantics while giving agents a detectable signal to refuse or flag stale data. Severity adjusted from HIGH→MEDIUM for the gating-specific aspect; underlying silent-routing concern stays HIGH because detection via agent diligence alone is insufficient.

## Counters
IRE's per-entry **source_sha256 + REJECT-on-mismatch**: reject the REJECT half. Per-entry hash is adopted (see Compromises below), but rejecting reads on local-file hash mismatch introduces gating — exactly the pattern the operator principle prohibits. Filesystem operations under git are committed-audited; a transient state between edit+commit where hash differs is expected and normal. An agent refusing to read during that window creates denial-of-service on documentation access. Hash-detection is vital; enforcement is not.

## Compromises
Adopt **per-entry source_sha256** computed by `gen_manifest.py` (aligns with IRE defect-B), stored alongside existing metadata. Agents verify before use — mismatch triggers the verifiable-warning structure from adjusted Rec2, not abort. C-3 mitigation becomes: detect → signal → agent-decide, never block.

For SA's ghost-dependency (#3): severity is **HIGH, confirmed**. 18 files reference an absent path with zero structural signaling. In production mode (`../council/`), `fallback/index.md` exists; in dev mode, it's replaced by `draft/`. The current design works operationally but is fragile: any new workspace or agent unaware of dev-mode routing encounters silent failure. Mitigation: annotate absent-path prose refs with `[mode:dev|archival]` tags (SA's rec3 direction) so failure is *signaled*, not swallowed. This doesn't fix the cross-workspace inconsistency but prevents silent degradation.

HCD's "stale entries point to wrong/archive content" is **speculation, not verified drift**. Archive entries point to archive paths — that is correct manifest behavior, not stale routing. No evidence that `gen_manifest.py` has produced false path assignments. This reduces HCD's severity contribution from critical to LOW-MEDIUM for archive discoverability (already raised by R&S at LOW-MEDIUM independently).

## Position Delta
From "gating required for reliable enforcement" → "advisory-with-structured-signals suffices under commit-audit model"; per-entry hashes adopted without REJECT semantics; ghost-dependency confirmed HIGH due to silent-routing nature rather than immediate operational impact.
