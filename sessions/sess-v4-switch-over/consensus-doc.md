# Switch-Over v3 → v4 — Procedure Record (steps 0–7.3)

Date: 2026-12-21 · Procedure: `switch-over-procedure.md` (replay v4) · Executed by: orchestrator (council-dev session), operator approvals in chat · Advisory per **Instant operator approval**: every go/stop decision — operator.

## Протокол исполнения

| Шаг | Действие | Evidence | Исход |
|---|---|---|---|
| 0 | Предусловия | freeze `draft-freeze-4` → `1759b5ba` = last `draft/` commit; gate PASS (ниже); incomplete — только маркированная `sess-context-curation-v2-2026-11-20`; engine-sync OK; council чист, dev dirty = pre-existing implementation-файлы, допущены оператором [O] 2026-12-21 | PASS |
| 1 | Архив sessions | `council/archive/sessions/council-dev-2026-12-21/` — 140 каталогов, diff пуст | PASS |
| 2 | Forward-port аудит | `check_forward_port.py` — 3 MISSING-TRAILER (seed/switch-over коммиты, documented advisory noise, принята оператором; прецедент v3); hotfix-аудит пуст | PASS (advisory) |
| 3 | Сверка пинов | 3 window-сессии `draft@1759b5ba` == freeze peel; `v3.0.0@3b7ea06` == v3.0.0 peel; post-freeze сессии на операционном пине; расхождений нет | PASS |
| 4 | Merge | `58697b5` merge `v4-dev → main` (--no-ff, «merge: v4-dev -> main (switch-over v4.0.0)», без конфликтов); 4a `5b6650f` rename `draft/ → fallback/` (Р1); 4b check_all exit 0 (baseline low) | PASS |
| 5 | Release | status пуст; `DRY-RUN PASSED` (env `COUNCIL_DOCASSIST_REPO=/home/pn/projects/docassist` — адаптация среды: build-дефолт `~/projects/documenter` мёртв с переезда репо, дефект в пачку T/D/C; A9 lock+vendor byte-identical); tag **`v4.0.0`**; `build.sh` bare (exact-tag guard); `sha256sum -c` exit 0, одна строка OK; version.txt == `v4.0.0`; ровно два релизных имени | PASS |
| 6 | Maintenance pointer | `v3-maintenance` @ `3b7ea06` (от `v3-stable`) — аварийный указатель экстренного фикса v3 | PASS |
| 7.1 | Баннер | `e9d2a68` — `fallback/index.md` Version 4.0.0/active, баннер «ОПЕРАЦИОННАЯ ВЕРСИЯ v4.0.0 — правки только по подтверждённым дефектам», `MODE: operational/v4.0.0`; хелперы (task-brief-template, consolidation-prompt, koda-execution-mode, complexity-threshold 0.9.1-draft→0.9.1) — operational MODE-строки вместо draft-баннеров с битыми `../council/` указателями; changelog-аннотация | PASS |
| 7.2 | AGENTS.md | `33a926c` — §1.8 из v4-dev-роутера в операционный (main = sole operational source; council-dev/v4-dev frozen как evidence цикла v4; pointer на пост-gate пачку в council-dev zone1-modea consensus-doc); §1.9 `draft/→fallback/`; v3 emergency pointer (`v3-stable` 3b7ea06 + `v3-maintenance`); Version 3.11.0→4.0.0 | PASS |
| 7.3 | Якорь отката | зафиксирован ниже — ДО контрольной сессии | PASS |

## Rollback anchor (шаг 7.3)

- **HEAD якорь:** `33a926c71a214d8fb4b04cba2a0d7734be039867` (main, после 7.2)
- **Релизный тег:** `v4.0.0` (peel `5b6650f` — точка шага 5 по модели процедуры: коммиты 7.1/7.2 намеренно после тега)
- **Откат (Appendix A, только решение [O]):** `git reset --hard v3-stable` (`3b7ea067ce3fa1073ee7086b9c3118ce3d0a5698`); `v3-maintenance` остаётся; stale-артефакты `dist/out/council-dist-v4.0.0.tar.gz` + `SHA256SUMS` убрать; хосты — на последний v3.0.x артефакт.
- Триггеры отката: критический дефект v4 в контрольной сессии; бракованный релизный артефакт; подтверждённая невозможность работы по v4.

## Шаг 7.4 — контрольная сессия (слот результата)

- Сессия: `sess-v4-op-control` (council root, `MODE: operational/v4.0.0`, `engine: v4.0.0@<sha>` — заполняется при запуске).
- Результат: _awaiting_ — провал ⇒ решение [O]: точечный фикс+повтор или откат Appendix A. Автоматического revert нет.

## Post-conditions (состояние на момент записи)

- `council-dev/` сохраняется до закрытия post-go-live сессий (в т.ч. пост-gate пачка T/D/C исполняется там же по согласованному плану).
- Направление слияний: `main(v4) → v3-maintenance` только экстренно; `v4-dev` замораживается как evidence (якорь `v4-pre-dev`); следующий цикл (v5) — новый consilium по той же схеме.
