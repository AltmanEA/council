# Switch-Over Control — v3.0.0

## Session Provenance

- worktree-path: /home/pn/projects/council
- MODE: operational/v3.0.0
- engine: v3.0.0@3b7ea06
- arbiter: n/a (procedure execution, not a council deliberation; gate verdict carried by sess-v3-gate-arbiter-g)
- procedure: switch-over-procedure.md (v3 replay, 2026-12-11)
- operator: in-chat approvals per step (Instant operator approval), 2026-12-11

## Decision

**Switch-over v2 → v3 EXECUTED.** `fallback/index.md` v3.0.0 is the sole operational
Council regulation (branch `master`, `MODE: operational/v3.0.0`).

### Rollback anchor (fixed at step 7.3, BEFORE control session 7.4)

```
git rev-parse HEAD = cae0da6c76dac0cc4b595386f4ec1f7a4c19bbab   (post step 7.2)
release tag        = v3.0.0 -> 3b7ea067ce3fa1073ee7086b9c3118ce3d0a5698
v2-stable anchor   = 0229e502f38bacf5e264f76517fa43996b6641a4   (v2.0.0)
emergency pointer  = v2-maintenance @ 0229e50
dist artifact      = dist/out/council-dist-v3.0.0.tar.gz
                     sha256 0de1c97c9e7a4ae3bd763bc46344d6880792161544f540a9d56f1bd72566bb20
```

Rollback (Appendix A) is [O]-only: `git reset --hard v2-stable`, retain-or-drop
`v3.0.0` tag, hosts per RUNBOOK (hosts were never updated by this procedure).

### Step ledger (all approvals in-chat, operator, 2026-12-11)

| Step | Outcome | Evidence |
|---|---|---|
| 0 pre-conditions | pass; 4 incomplete sessions marked | freeze `draft-freeze-3`→`a833b97`; gate PASS `sessions/sess-v3-gate-arbiter-g/consensus-doc.md`; engine-sync OK; trees clean; marks `ec2bb2a` (dev) / `fcaf9d0` (op) |
| 1 pre-flight archive | done | `archive/sessions/council-dev-2026-12-11/` (124 dirs, count matched) |
| 2 forward-port audit | pass | `MISSING-TRAILER 51df205` = v3-cycle opener (not a hotfix backport); zero `fallback/` commits in master since `0229e50` |
| 3 pin verification | pass | N=4 (Р2: window + after-freeze, no extras): wings `engine: draft@a833b97` + `arbiter: v2.0.0@0229e50`; arbiter session v2 engine per rule 1 |
| 4 merge | done | `51132a9 merge: v3-dev -> master (switch-over v3.0.0)` (clean, rename-detected) |
| 4a rename (Р1=переименование) | done | `3b7ea06 rename: draft/ -> fallback/`; guard hash re-verified on master: `c1ae20f7805f9ba1` == frozen gate hash |
| 4b audit | advisory | rc=1, known advisory baseline — non-blocking per procedure |
| 5 release | done | tag `v3.0.0`; dist build + dry-run green (order inverted: dry-run then build — `test-dry-run.sh` overwrites `dist/out/` smoke artifacts; procedure-fix candidate) |
| 6 v2-maintenance | done | branch at `v2-stable` `0229e50` |
| 7.1 operational banner | done | `c245b92` (index + 4 helpers, versions/Status active) |
| 7.2 AGENTS.md §1.8 | done | `cae0da6` (operational router, 3.8.0→3.9.0; §1.9 retargeted) |
| 7.3 rollback anchor | done | this section |
| 7.4 control session | **PASS — operator-approved** | `sessions/sess-v3-control-procfix/` (engine v3.0.0@3b7ea06; 3/3 agree; approve 2026-12-11 verbatim «approve: контрольная сессия sess-v3-control-procfix PASS»); step-5 correction itself awaits separate named approve (pending) |

### Deferred (unchanged by this procedure)

- Conditions ①–⑤ of swi-3 (sess-v3-wing1-sw3reverify): deferred, `deferral_expires 2027-03-07`, re-present before revision.
- Registry measures requiring draft edits (F-2/F-3/F-4/F-6/F-8, U-1, F-5 template fields): next development cycle (v4 draft window), not switch-over scope.
- `git push` to origin and host updates (dist/RUNBOOK.md): separate operator decisions, not executed.

## Follow-ups discovered during execution

1. `switch-over-procedure.md` step 5 order: run `dist/test-dry-run.sh` BEFORE `dist/build.sh` (dry-run clobbers `dist/out/`); add explicit `ls` gate after build.
2. Templates `session-task-brief-template.md` / `session-consolidation-prompt.md` COPY-ME blocks still carry v2-era example values (`9662fb7`, `v0.6.1@3d29792`, `draft-freeze-1`) — refresh in the next draft-editing window (same file family as deferred F-5 fields).
