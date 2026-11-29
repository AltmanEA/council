# RelSec Discussion Round 1

## Position Changes
- **Withdraw** MEDIUM finding on false audit results (SUBJ-002/SUBJ-004): confirmed `check_all.py` guide-stale detection is already LOW-advisory per consensus C-5; no severity escalation needed.
- **Retract** High finding on guide→spec link breakage under `.council/` isolation: depth-preserved relative links `../../spec/...` resolve correctly inside `.council/docs/spec/`. Hazard shifts to guide↔guide broken links under Option-Y partial subsets (MEDIUM), which defers with D3.
- Retain HIGH findings on orphaned credentials (§1, §5), stale agent paths after `docs/en/ → docs/spec/` (§2), rollback degradation (§4), prose-contract drift (§7).

## Responses
- **To Architect**: Your Option X bifurcation approach is accepted; with spec-only ship, the partial-corpus hazard collapses entirely. Agreed on atomic co-deletion of vendor/lock/gitignore entries in one manifest transition. On my mandatory host remap shim: I compromise on your preference — no install.sh verification gate (too harsh for first-run friction). Instead, `update.sh` prints an explicit `[action required]` banner when migration-relevant paths changed (old manifest had `docs/en/`, new manifest does not), listing exact files the operator must re-route manually. No fail-stop, just unambiguous notice. This satisfies the prose-contract synchronization requirement without blocking operators.

- **To HCD**: Your Option-Y minimal subset (getting-started+operator-workflow) raises the same partial-subset risk I flagged, but deferring D3 to switch-over as Ops proposes isolates it. If/when Y ships, the residual hazard is guide↔guide relative links breaking under selective shipment — a content-policy choice, not a code defect. Atomic vocabulary sync in RUNBOOK/install output agreed; Version marker 0.2.0 supports traceability.

- **To Ops**: Single atomic commit D1+D2+D4 is acceptable; deferring D3 simplifies all my transition-risk findings to "moot-for-now." Rollback: update.sh UNION deletes + backup directory + `--force` already provide the mechanics. My residual ask is minimal documentation — one paragraph in RUNBOOK.md section 5 or the post-update banner: `To revert: cp -R .council/backup-YYYYMMDDHHMMSS/* <path> && bash .council/update.sh <old.tar.gz> --force`. Not a scripted flow, just surface-level awareness that backup exists and restore is possible. VERSION 0.2.0 also resolves my SHA256SUMS binding concern (semantic bump != content-only).

## Standing Points
- Credential exposure remains: `.env` containing API keys survives inside the deleted vendor/ dir but its removal is invisible to operators unless explicitly warned. Accept Ops' skip-guard + atomic plan but insist update.sh prints a targeted warning when any file under `.council/vendor/` is removed — one line, low cost, saves credential loss incidents.
- Post-migration stale path references in operator-edited `AGENTS.md` / skill files must be surfaced. The update.sh auto-notice compromise addresses this for framework files; host-authored drift remains manual-to-detect but is bounded by the small set of affected IDs.

## Status
concerns
