# Session Task Brief — Control Session v3.0.0 (switch-over step 7.4)

## Session Provenance

- **worktree-path:** /home/pn/projects/council
- **MODE:** operational/v3.0.0@3b7ea06
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (operational control session, not a gate window)

## Session Goal

Verify the operational v3 protocol end-to-end (control session per `switch-over-procedure.md` step 7.4) on a real task: correct step 5 of `switch-over-procedure.md` so the release order cannot produce a false pass (discovered live 2026-12-11: `dist/test-dry-run.sh` overwrites `dist/out/`, wiping the release artifact and SHA256SUMS built before it).

### Subjects

- SUBJ-001: step 5 ordering in `switch-over-procedure.md` (build vs dry-run vs ls-gate)
- SUBJ-002: rollback safety of the changed step under Appendix A

### Focus Areas

- Whether the reordered sequence (dry-run → build → explicit `ls`/`sha256sum -c` gate) closes the false-pass failure mode.
- Whether any other step depends on artifacts `test-dry-run.sh` touches.
- Documentation-only change: no tool code edits in scope.

### Constraints

- `switch-over-procedure.md` is an implementation file at repository root (operator-approved edits); no draft/engine edits.
- Advisory per Instant operator approval; the resolution goes to the operator for approve.

### Analyzer Settings

- `enable_clarification_pass: false` (simple procedural fix, meta-adjacent task; skip documented: `ca3_skipped: true`, `ca3_skip_reason: simple`)
- Self-assessed complexity: simple → Pre-Phase 0 analyzer skipped per `session-complexity-threshold.md`; base Core roster only (Architect, Reliability & Security Specialist, Human-Centric Designer).
