# Reliability & Security Specialist Review

## Summary Position
The migration is architecturally sound but carries high-risk transient failure modes during the update transition; orphan cleanup, stale agent paths, and partial-corpus audit artifacts require explicit handling before rollout.

## Key Findings

- [HIGH] **Orphaned `.council/vendor/` + stale `.env` on update**: `update.sh` UNION-based deletion (line 185) removes `vendor/techdoc-translator/` when migrating core-manifests, leaving behind any host-created `.council/vendor/techdoc-translator/.env` (operator-configured API key). While `install.sh` line 468–471 checks `.env.example` before printing the translation hint—so *new* installs stay clean—existing hosts receive a silent `[removed]` with no remediation step. The `.gitignore` block (`test_dist_isolated_layout.py:473`) still references `techdoc-translator/.env`, creating a contradiction between gitignore policy and shipped content. A post-migration check_all on such a host could flag orphaned `.env` containing credentials if it enters VCS. (**SUBJ-003**)

- [HIGH] **Stale agent path references after `docs/en/ → docs/spec/` remap**: `remap_host_paths.py` prefix rewrites (`FRAMEWORK_DOC_IDS` at line 29–36, including `translation-project`) target paths like `docs/en/<id>/` → `.council/docs/en/<id>/`. Under the new model these become `.council/docs/spec/<id>/`. Any host-side `AGENTS.md` or skill SKILL.md that was NOT yet remapped (e.g., on hosts skipping intermediate versions) retains `docs/en/` or `tools/` paths that no longer resolve post-update. Agent sessions crash with "path not found" errors until manually corrected. (**SUBJ-001**)

- [MEDIUM] **False-green / false-red in `check_all.py` on partial host corpora (Option Y)**: If selected RU guides ship to hosts alongside specs, their `spec_refs` pins (e.g. `getting-started` → `docs/spec/operator-workflow/index.md@v0.4`) expect specific spec versions on the host. With Option X (no guides), this is moot—but under Option Y, hosts with older or missing spec versions cause `check_all.py` spec-ref resolution failures. The tool exits with non-zero (critical), misleading operators into thinking the host corpus is broken rather than recognizing incomplete shipment. This cascades: agents refuse to run Council sessions citing audit failures. (**SUBJ-002**, **SUBJ-004**)

- [MEDIUM] **Silent rollback degradation**: `update.sh` backs up before every operation (line 129–156) and writes `restore-instructions.txt`, but restoring a pre-migration state requires manual intervention (`cp -R .council/backup-*/* .council/`). There is no atomic "roll back dist migration" single-command flow. Crucially, restoring the old core-manifest does NOT re-create the old schema's structural assumptions (e.g., `docs/en/archive/` guard entry); the restored manifest would reference deleted archive paths that won't exist, causing a second `update.sh` invocation to fail with unexplained file-not-found errors. (**SUBJ-007**)

- [MEDIUM] **Host-side `.env` credential persistence across updates**: An operator who populated `.council/vendor/techdoc-translator/.env` on an existing host has API keys stored inside the framework directory. When update.sh deletes the parent `vendor/` dir via manifest diff, those credentials are irrevocably removed from disk—unrecoverable unless the operator independently backed them up. The backup mechanism (line 129–152) *does* preserve them (they're in the UNION of old+new manifests), but this is not communicated in the update output; operators see only `[removed] <path>` without knowing sensitive data was involved. (**SUBJ-003**)

- [LOW] **Prose-contract drift between RUNBOOK/README and operational reality**: Per AGENTS.md §1.7, prose contracts in `dist/RUNBOOK.md` and `dist/README.md` must sync with behavior changes in the same changeset. If the migration lands documentation updates separately from dist script changes (two commits), operators following RUNBOOK procedures (e.g., "enable translation via `.env`") encounter paths that no longer exist, causing first-run failures. The atomic-commit invariant (§2 Write Rule exemption for implementation files like dist/) mitigates this, but multi-step migration sequences create windows. (**SUBJ-007**)

- [LOW] **SHA256SUMS version binding gap**: `build.sh` generates `SHA256SUMS` alongside `version.txt` (lines 346–351), and `update.sh` verifies checksums (lines 48–61). However, if the version scheme bumps semantically (e.g., v1.x to v2.x) due to format change rather than content-only change, hosts performing idempotent re-runs may incorrectly skip the update because the version number alone drives the skip decision (line 121: `$CURRENT_VERSION == $NEW_VERSION`), but the *structural* change (old manifest → new manifest) was necessary. The `--force` flag exists but is not surfaced in the success banner, potentially leaving hosts in a liminal state indefinitely. (**SUBJ-007**)

## Recommendations

1. **Add a post-orphan-removal credential advisory**: When `update.sh` detects deletion of files under `.council/vendor/techdoc-translator/`, print an explicit warning: `WARNING: Translation vendor directory removed. Your .council/vendor/techdoc-translator/.env (if it existed) is preserved in backup <dir>. Restore manually if needed.` This surfaces the sensitive-data fact that current `[removed]` lines hide. (**SUBJ-003**)

2. **Ship a mandatory `remap_host_paths.py --run-on-host` shim in the new core-manifest**: Include a one-shot script or documented command that hosts MUST run once post-update to remap any stale `docs/en/`, `tools/`, or `vendor/` references in their local `AGENTS.md` and skill files. Fail `install.sh` verification until acknowledged. This prevents agents operating on deleted paths. (**SUBJ-001**, **SUBJ-004**)

3. **For Option Y: emit `spec_refs` validation as advisory (exit 1 only on missing frameworks, not missing pin targets)**: `check_all.py` should distinguish between "core framework doc absent" (critical) and "pin target version absent on host" (advisory). Currently both likely exit critical, causing unnecessary session aborts on partially-shipped hosts. Document the distinction in the RUNBOOK. (**SUBJ-002**, **SUBJ-004**)

4. **Provide an explicit rollback procedure in update.sh output**: After the migration update, append to the success banner a block: `To revert to previous layout: cp -R .council/backup-*/ <old-manifest-path> && bash .council/update.sh <old-archive.tar.gz> --force`. Store the old archive hash (if available) in the backup for traceability. (**SUBJ-007**)

5. **Remove `defaults/translation.lock` and `.gitignore techdoc-translator` rule atomically with vendor/**: Ensure all references to the translation subsystem are co-deleted in a single manifest transition—never leave behind stale `.gitignore` rules, hardcoded installer hints, or changelog seeds referencing retired machinery. (**SUBJ-003**)

## Open Questions

1. What is the expected proportion of existing hosts running the current dist version? Is a staged rollout (N hosts → verify → N+M hosts) feasible, or are hosts typically air-gapped/infrequently updated, requiring a big-bang approach with stronger rollback guarantees?

2. For Option Y: which specific guide IDs ship to hosts, and what is the minimum spec subset each guide depends on (i.e., the closure of `spec_refs` pins)? This determines the minimal core-manifest set required for valid guide operation on a host.

3. How do hosts with custom modifications to `docs/en/<framework-id>/` files behave when `update.sh` deletes and recreates them? The backup mechanism handles known manifests, but custom edits outside the manifest are lost silently—is this acceptable risk per the "core files are not hand-edited" assumption, or is a divergence-detection strategy needed?

## Status
concerns
