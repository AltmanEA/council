# Consensus Document — sess-v3-control-procfix

## Session Provenance

- worktree-path: /home/pn/projects/council
- MODE: operational/v3.0.0@3b7ea06
- engine: v3.0.0@3b7ea06
- arbiter: n/a (operational control session, switch-over step 7.4)

## Decision

**Correct step 5 of `switch-over-procedure.md`** (documentation-only; `dist/*.sh` untouched). The
live-discovered failure mode — `dist/test-dry-run.sh` invokes `build.sh` twice, each run starting
with `rm -rf "$OUT_DIR"` (build.sh:37), so the documented order build → dry-run → `ls` guarantees
the release artifact is destroyed before the gate — is closed by: (1) dry-run strictly BEFORE the
release build (causal comment makes the order self-documenting), (2) release build last (bare
invocation, exact-tag guard preserved), (3) post-build verification gates from repo root:
`sha256sum -c`, embedded-version-vs-tag check, and a final named `ls` as human evidence.

### Consolidated step-5 block (agreed text)

```bash
cd /home/pn/projects/council
git status --porcelain                     # должно быть пусто; вывод есть ⇒ стоп, решение [O] (релиз-тайм чистота)
bash dist/test-dry-run.sh                  # однократно, зелёный; строго ДО build — пересоздаёт dist/out/ smoke-артефактами
git tag -a v3.0.0 -m "v3.0.0: first operational v3 (switch-over)"
bash dist/build.sh                         # bare-вызов: exact-tag guard; финальный писатель dist/out/
(cd dist/out && sha256sum -c SHA256SUMS)   # успех: exit 0, одна строка OK; иначе ⇒ стоп, решение [O]
[ "$(cat dist/out/council-dist/version.txt)" = "$(git describe --tags --exact-match)" ]   # версия внутри == тег; иначе ⇒ стоп
ls dist/out/council-dist-v3.0.0.tar.gz dist/out/SHA256SUMS   # подтверждение: ровно два файла версии v3.0.0
```

Prose bullets under the block: (a) success criterion per line («Успех шага 5: porcelain пуст;
dry-run — DRY-RUN PASSED; sha256sum -c — OK/exit 0; version-сверка exit 0; ls — ровно два имени.
Любой иной исход — стоп, решение [O]»); (b) threat-model sentence («sha256sum -c доказывает
согласованность архива и суммы внутри данного билда; это не подпись — якорь доверия есть чистый
tagged checkout»); (c) tag-scope note («Тег фиксирует релизную точку шага 5; коммиты шагов
7.1/7.2 land после него намеренно»).

## Task Findings

| Subject | Outcome | Basis |
|---|---|---|
| SUBJ-001 (step 5 ordering / false pass) | **agreed** | 3/3 agree, support. Root cause confirmed in all three reviews (build.sh:37 rm -rf; two smoke builds inside dry-run). Reorder mandatory; verification gates are the load-bearing element (Architect KF-2); checks run from repo root to avoid cwd-dance failure cascade (HCD R2-1); version-check via staged `council-dist/version.txt` (RelSec R2-4, verified live: file exists, contains `v3.0.0`) |
| SUBJ-002 (rollback safety under Appendix A) | **agreed** | 3/3 agree, support. Rollback commands order-independent; cleaner final state of dist/out/ improves pre-ship defect detection; Appendix A gains one line: after rollback `rm dist/out/council-dist-v3.0.0.tar.gz dist/out/SHA256SUMS` (stale-deployable hazard, RelSec KF-6ii accepted by Architect; HCD no objection) |

Role reservations (non-blocking):
- Architect: exclusivity-count retained as *optional* footnote, not block line; bare-invocation of
  build.sh must stay bare (only that path enforces exact-tag).
- RelSec: self-referential-checksum limitation stated in prose instead of the exclusivity count;
  count is defense-in-depth, droppable under Minimum Simplicity.
- HCD: every check line carries an explicit observable success criterion; failure branches always
  read «⇒ стоп, решение [O]»; no automated-abort framing.

## Project-Wide Findings

- [ ] BLG-<tbd> · [low] · dist/README.md §Releasing lacks the verify pair (sha256sum -c + version-vs-tag) that step 5 now carries; mirror it there · why: host and releaser channels should tell a symmetric integrity story · approve/dismiss/defer?
- [ ] BLG-<tbd> · [low] · test-dry-run.sh writes smoke artifacts into dist/out/ (mktemp staging exists for $WORK); relocate to temp to remove destructive coupling at source · why: removes the footgun class instead of ordering around it · approve/dismiss/defer?

## Action Items

- [ ] Rewrite `switch-over-procedure.md` step 5 with the agreed block + prose bullets; add the
  Appendix A cleanup line (scope: task; this session, after operator approve).
- [ ] Same correction is dev-workspace history only (`council-dev/` frozen) — no paired edit;
  procedure file now owned by operational workspace (scope: task; recorded decision on HCD OQ-3).

## Open Questions (resolved inline)

- Exclusivity count: kept as optional footnote, not a gate line (consensus R2).
- Archive-internal version check vs filename check: staged `version.txt` form agreed (RelSec R2-4).
- Procedure ownership: `switch-over-procedure.md` owned by `council/` master post-switch-over;
  dev-workspace copy frozen (no Documentation Worker routing — root implementation file).

## Critical findings downgraded

None.

---

Backlog visibility: — No cross-session findings resolved since previous session; two candidates
await the operator verb block (APPROVE/DISMISS/DEFER).
