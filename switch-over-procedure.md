# Switch-Over Procedure (v2 → v3)

Status: pending execution (v3 cycle) · Owner: dev workspace (`council-dev/`, branch `v3-dev`)
Origin: consensus `sessions/sess-branch-version-strategy/consensus-doc.md`, 7-step procedure (Operations) + operator decisions №1–№4, 2026-11-23. Replay for v3: 2026-12-11 (v1→v2 исполнение 2026-11-29 — история в git master и `sessions/sess-switch-over-control/`; пути того текста `/home/ea/...` неактуальны).
Advisory per **Instant operator approval**: every check informs; the operator makes every go/stop/rollback decision in chat. No automated gating.

Executant legend: **[O]** — operator, **[A]** — agent, **[AO]** — agent executes, operator confirms result.

Рабочие пути цикла v3: dev-workspace `/home/pn/projects/council-dev` (ветка `v3-dev`,
объект обсуждения `draft/`), операционный workspace `/home/pn/projects/council`
(ветка `master` = v2.0.0, операционный `fallback/`).

Rehearsal mode (этап R перед настоящим gate): see `rehearsal-plan.md` — dogfood-окна с
`purpose: rehearsal — not a switch-over gate` и вердиктом арбитра `ADVISORY PASS/FAIL`
не являются основанием для switch-over; только окно этапа G (freeze `draft-freeze-<N>`,
единый пин, вердикт `PASS`) открывает шаг 1 ниже. Для цикла v3 этап R не проводится
(содержательный `draft/` накоплен заранее — см. `rehearsal-plan.md`, секция «Цикл v3»).

## Pre-conditions (шаг 0) — all must hold before step 1

| # | Check | Command / evidence | Hold condition |
|---|---|---|---|
| 0.1 | Feature freeze объявлен на `draft/` | тег `draft-freeze-3` (или следующий `draft-freeze-<N>`) на последнем коммите `draft/`; с этого момента `draft/` не меняется до конца gate-окна | [O] объявляет, freeze-tag ставится по двухшаговой процедуре (propose → approve(tag+sha) → execute, autonomy matrix оператора-ассистента) |
| 0.2 | Gate пройден | `GATE VERDICT: PASS` в consensus-doc арбитра по `arbiter-gate-rules.md`, утверждён [O] | PASS + операторское approve |
| 0.3 | Нет in-flight сессий | `ls sessions/*/task-brief.md` vs наличие `consensus-doc.md` (оба workspace) | ни одной начатой незавершённой сверх маркированных incomplete |
| 0.4 | Движок синхронен | `python3 tools/check_engine_sync.py` | `engine-sync: OK` |
| 0.5 | Оба дерева чистые | `git status --short` (`/home/pn/projects/council`, `/home/pn/projects/council-dev`) | пусто (untracked sessions/archive допустимы) |

## Шаг 1 — Pre-flight [AO]

```bash
cp -a /home/pn/projects/council-dev/sessions/ /home/pn/projects/council/archive/sessions/council-dev-<DATE>/
```

- Обязателен **до** любых git-операций (сессии dev-worktree не все в git — без архива потеря доказательной базы).
- Незавершённые сессии (нет `consensus-doc.md`): добавить `status: incomplete` + archival-note в task-brief; НЕ блокировать процедуру (консенсус: «дождаться всех» нереализуемо).
- Успех: архив существует, количество каталогов совпадает.

## Шаг 2 — Forward-port / premise-shift аудит [A]

Исполняется детерминированным `tools/check_forward_port.py` (TDD cycle 2026-11-23T16-30-00-04).

```bash
cd /home/pn/projects/council-dev && python3 tools/check_forward_port.py --base v2-stable --source HEAD --path fallback/ --branch v3-dev --against draft/
```

- **Пустой вывод = проход** (exit 0). Вывод = список нарушений (`MISSING-TRAILER` / `MISSING-CONTENT` / `BAD-PREMISE-SHIFT`) ⇒ стоп: доделать парные forward-port коммиты в `v3-dev` (трейлеры `backport-of: <sha>`, `premise-shift: none|affects=<session-id>`), повторить шаг.
- Аудит по содержимому, не только по трейлерам (консенсус R3/Reliability): добавленные строки фикса `fallback/` (v2-master) ищутся в `draft/` ветки `v3-dev`.
- Скрипт advisory (**Мгновенное утверждение оператором**): non-zero смысла не имеет, всегда exit 0, кроме usage-error exit 2.
- Отдельно проверить: все `fallback/`-коммиты master с момента пина `.engine/v2-latest` (`0229e50`) отражены в `draft/` или помечены `backport-deferred` (AGENTS.md §1.8, v2 hotfix flow — с 2026-11-29 хотфиксов v2 не было, ожидается пустая проверка).

## Шаг 3 — Сверка engine-пинов [A]

- N = все сессии gate-окна + сессии после freeze в `council-dev/sessions/`.
- Для каждой: `engine:` пин из task-brief vs freeze-коммит тега `draft-freeze-<N>` (для арбитражной сессии — vs операционный пин `v2.0.0@0229e50`).
- Допустимое несоответствие: задокументировано в consensus-doc + помечено [O]. Иначе ⇒ стоп.

## Шаг 4 — Merge [O]

```bash
cd /home/pn/projects/council && git merge --no-ff v3-dev -m "merge: v3-dev -> master (switch-over v3.0.0)"
```

- Конфликты ожидаемы: `fallback/` (master) ↔ `draft/` (v3-dev). Разрешение — **v3-сторона**; не отпортированные фиксы (список шага 2) переносятся вручную ДО коммита merge.
- **4a [O]:** после merge — коммит-переименование `draft/ → fallback/` на master (см. «Открытые решения» Р1): имя `fallback/` восстанавливается как операционное, `tools/gen_engine.sh` (hardcode `fallback/`) и перекрёстные ссылки `docs/spec/* → fallback/index.md` продолжают работать без правок.
- **4b [A]:** `python3 tools/check_all.py` — ожидаемо exit 0/1 после 4a (известные medium/high-находки dev-worktree про отсутствующий `fallback/` на master не воспроизводятся; baseline advisory 61 low cross-ref — не блокер).

## Шаг 5 — Release [O]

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

- **Успех шага 5:** `git status --porcelain` пуст; dry-run печатает `DRY-RUN PASSED`; `sha256sum -c` — exit 0 и одна строка `OK`; version-сверка — exit 0; `ls` показывает ровно два имени. Любой иной исход — стоп, решение [O].
- **Release build выполняется последним.** `test-dry-run.sh` вызывает `build.sh` (smoke-версии), а `build.sh` начинается с `rm -rf dist/out/` — поэтому dry-run строго до релизной сборки; иначе release-артефакты уничтожаются до гейта (подтверждено практикой switch-over 2026-12-11, sess-v3-control-procfix). `build.sh` — только bare-вызов: лишь он применяет exact-tag guard.
- **Модель угрозы гейта:** `sha256sum -c` доказывает согласованность архива и суммы внутри данного билда; это не подпись и не происхождение — якорь доверия есть чистый tagged checkout, а не сумма.
- **Тег фиксирует релизную точку шага 5;** коммиты шагов 7.1/7.2 (баннер `fallback/index.md`, `AGENTS.md`) land после него намеренно — тег их не покрывает.
- Опционально (defense-in-depth, вне минимального объёма): `[ "$(ls -A dist/out | wc -l)" -eq 2 ]` — единственность содержимого `dist/out/`.
- Хосты обновляются по dist/RUNBOOK.md (install/update flow) только после зелёного dry-run и зелёного гейта шага 5.

## Шаг 6 — v2-maintenance [O]

```bash
git branch v2-maintenance v2-stable
```

- Назначение (консенсус): **аварийный указатель** — экстренный фикс v2 после go-live v3 без `reset` магистрали. Обычное развитие — master (=v3). Не ветка долгой поддержки.

## Шаг 7 — Переключение [AO]

1. `fallback/index.md` (master, после 4a): баннер → «ОПЕРАЦИОННАЯ ВЕРСИЯ v3.0.0 — правки только по подтверждённым дефектам», `MODE: operational/v3.0.0`; Version: 3.0.0.
2. Root `AGENTS.md` (council/): §1.8 переписывается из dev-роутера в операционный (master = единственный операционный источник v3; dev-worktree для v4-разработки в будущем — по той же схеме, `v3-dev` замораживается). Правка — через Documentation Worker по §2 Write Rule цикла v4 (на master AGENTS.md — implementation file корня, операторское approve достаточно).
3. Якорь отката фиксируется ДО контрольной сессии: `git rev-parse HEAD` (после шага 5) записывается в consensus-файл процедуры.
4. **Контрольная сессия:** одна реальная операционная сессия на v3 из root, пины `engine: v3.0.0@<sha>`.
5. Провал контрольной сессии ⇒ **решение [O]** (**Мгновенное утверждение оператором**): либо фикс точечным коммитом и повтор, либо откат (Appendix A). Автоматического revert нет.

## Appendix A — Rollback

- **Триггеры:** критический дефект v3 в контрольной сессии; бракованный релизный артефакт; подтверждённая невозможность работы по v3.
- **Решение и подтверждение:** только [O] в чате.
- **Команды:**
  ```bash
  cd /home/pn/projects/council
  git reset --hard v2-stable            # зафиксированный якорь (0229e50, v2.0.0)
  git tag -d v3.0.0 || true             # или retain с пометкой в RUNBOOK
  rm -f dist/out/council-dist-v3.0.0.tar.gz dist/out/SHA256SUMS   # убрать stale-артефакты v3 (не «выглядят развёртываемыми»)
  # dist: откатить хосты на последний v2.0.x артефакт (SHA256SUMS)
  ```
- `v2-maintenance` остаётся; post-mortem — обычная сессия на восстановленном v2.

## Post-conditions

- `council-dev/` worktree сохраняется до закрытия post-go-live сессий; удаление — только после `cp -a sessions/ archive/sessions/...` (решение №2).
- Направление слияний после switch-over: `master(v3) → v2-maintenance` только экстренно; `v3-dev` архивна (якорь `v3-pre-dev`).
- Следующий цикл развития (v4) открывается новым consilium по той же схеме (worktree + якоря + draft/ + gate).

## Открытые решения (требуют явного approve [O] при исполнении)

- **Р1 (шаг 4a):** переименование `draft/ → fallback/` на master после merge — сохраняет имена для `gen_engine.sh` и cross-ref ссылок; альтернатива «operational v3 lives in draft/» потребовала бы правки `gen_engine.sh --path` + перекрёстные ссылки в `docs/spec/` через Documentation Worker. (Прецедент исполнения Р1 для v2 — коммит переименования 2026-11-29, git master.)
- **Р2 (шаг 3):** N сессий для сверки пинов = gate-окно + после-freeze (предложено); если [O] хочет фиксированное 5 — заменить.
