# Session Task Brief — Switch-Over Control Session (v2.0.0 go-live verification)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council
- **mode:** operational
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (routine operational verification session, not a gate window)

## Session Goal

Verify that the v2.0.0 operational regulation is executable end-to-end from the root
operational workspace: one real, ordinary session conducted by the v2 engine produces a
valid consensus-doc with correct MODE/pin/artifact handling. This session is the
switch-over control gate (procedure step 7.4); its outcome is reported to the operator,
who decides pass vs. fix-and-retry vs. Appendix A rollback.

## Focus Areas

This is a REAL working session on a REAL task, not a meta-audit. It exercises the v2
engine as-is. The task under discussion is chosen by the operator at launch. Minimum
observable correctness criteria (orchestrator self-check, reported, non-gating):
- Engine materialized from `v2.0.0` tag; `check_engine_sync.py` reports `engine-sync: OK`.
- `MODE: operational/v2.0.0` line present in brief and consensus-doc headers.
- Phase flow (Pre-Phase 0 → Phase 1 → ... → Phase 5) completes with a consensus-doc.
- Artifacts (reviews, consensus-doc) written under `sessions/<id>/` per v2 layout.

## Questionnaire per Role

**Architect:**
- Q1: Does the v2 artifact lifecycle hold under a real session (no orphan/lost artifacts)?

**Reliability & Security Specialist:**
- Q1: Any crash-resume or consistency break encountered during the run?

**Human-Centric Designer:**
- Q1: Is the operator-facing flow (checkpoints, approval card) clear and executable?

**Operations Engineer:**
- Q1: Did engine materialization, pins, and paths behave as the v2 regulation specifies?

## Constraints

- Conducted by v2.0.0 tag engine from root `/home/pn/projects/council`.
- No edits to `fallback/` except a confirmed-defect fix (operational mode per banner).
- Rollback decision belongs to the operator only; this session reports, never reverts.
