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

- [x] BLG-sess-v3-control-procfix-1 · [low] · dist/README §Releasing lacks verify pair (sha256sum -c + version-vs-tag) · why: releaser and host integrity stories asymmetric · APPROVED 2026-12-11
- [x] BLG-sess-v3-control-procfix-2 · [low] · test-dry-run.sh smoke archives clobber dist/out/; relocate to temp · why: footgun class removed at source, not ordered around · APPROVED 2026-12-11

Operator verb block (single reply, 2026-12-11): `APPROVE: 1 2` (verbatim). 2 marks received, 2 retained.

## Action Items

- [ ] dist/README.md §Releasing lacks verify pair (sha256sum -c + version-vs-tag)
  `scope: project · origin: sess-v3-control-procfix/reliability-security-specialist · review: review-reliability-security · subjects: SUBJ-001 · severity: low · summary: dist/README §Releasing lacks verify pair (sha256sum -c + version-vs-tag) · impact: releaser and host integrity stories asymmetric · hash: sha256:46a1e42935abdbe52307e3f1823f828fd5dd7d0e0de2d31a1182c25af753c9a7`
- [ ] test-dry-run.sh smoke archives clobber dist/out/; relocate to temp
  `scope: project · origin: sess-v3-control-procfix/architect · review: review-architect · subjects: SUBJ-001 · severity: low · summary: test-dry-run.sh smoke archives clobber dist/out/; relocate to temp · impact: footgun class removed at source, not ordered around · hash: sha256:5a7ae444ee6b56c1b22c02fae25ab5f7037ea274942c218eeeb7b5fa4a2386eb`
- [ ] Rewrite `switch-over-procedure.md` step 5 with the agreed block + prose bullets; add the
  Appendix A cleanup line (scope: task; **DONE 2026-12-11** — operator-approved, commit 5c9534c).

## Open Questions (resolved inline)

- Exclusivity count: kept as optional footnote, not a gate line (consensus R2).
- Archive-internal version check vs filename check: staged `version.txt` form agreed (RelSec R2-4).
- Procedure ownership: `switch-over-procedure.md` owned by `council/` master post-switch-over;
  dev-workspace copy frozen (no Documentation Worker routing — root implementation file).

## Critical findings downgraded

None.

---

Backlog visibility: active `BLG-sess-v3--17` (open), `BLG-sess-v3--18` (open) — promoted this
session (operator APPROVE: 1 2); resolved since previous session: —.
