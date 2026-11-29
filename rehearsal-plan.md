# Rehearsal → Gate Plan (двухэтапный протокол dogfood-окон)

Version: 1.0.0
Status: active (execution pending operator start)
Owner: operator; исполняет agent-оператор сессии
Anchors: consensus `sess-branch-version-strategy` (`/home/pn/projects/council/sessions/sess-branch-version-strategy/consensus-doc.md`), `arbiter-gate-rules.md`, `switch-over-procedure.md`
changelog-path: none (implementation file, outside Documenter scope per AGENTS.md §1.6)

## Зачем

`draft/` содержательно пока == операционный `fallback/` v1 (отличается только
баннерами: `index.md` 6+/5−, три файла по 1+1−, коммит `178e63a`). Freeze и
gate на таком пине дали бы формальный PASS без покрытия v2 (решение №3
консенсуса требует: v2 уходит в production, проверенный на **собственных**
правилах). Поэтому — два этапа: репетиция механизма на пустом черновике,
настоящий gate на содержательном.

## Схема

```
Этап R (репетиция)                          Этап G (настоящий gate)
draft@808d5bb                               draft@<B> (после v2-контента)
  │ правок в draft/ нет ──► окно 2–3 сессии  │ freeze ──► окно 3–5 сессий
  │ + gate-сессия арбитра                    │ + gate-сессия арбитра
  ▼                                          ▼
consensus-doc: purpose: rehearsal            GATE VERDICT: PASS ──► switch-over
  -- NOT a switch-over gate                  (по switch-over-procedure.md, 7 шагов)
```

## Пинов (разрешённые значения, никогда алиасы)

| Объект | Пин | Разрешение |
|---|---|---|
| Движок этапа R | `engine: draft@9662fb7` | перезапин с `808d5bb` (правило 38): `draft/` получила 10 коммитов с момента `draft-rehearsal-1`; тег `draft-rehearsal-2` проставлен на `9662fb7`; pre-flight OK, engine-sync OK |
| Арбитр (оба этапа) | `arbiter: v0.6.1@3d29792` | `v1-latest`/`v1-stable` peel = `3d29792` |
| Движок этапа G | `engine: draft@9662fb7` | freeze на `9662fb7` (draft-freeze-1); 10 substantive commits in `draft/` since R; pre-flight OK |

## Правила (чтобы R не подменил G)

1. Разные теги: `draft-rehearsal-<N>` / `draft-freeze-<N>`. Не смешивать.
2. Каждый consensus-doc этапа R: строка `purpose: rehearsal — not a switch-over gate`.
3. Арбитр репетиционной gate-сессии: вердикт `ADVISORY PASS/FAIL`, не `PASS`.
4. Пин G ≠ пин R: обязателен коммит с содержательными правками `draft/`
   (не баннеры). Если к моменту G черновик не изменился — G не запускается.
5. Находки R правятся в `arbiter-gate-rules.md` / `switch-over-procedure.md`
   / этом плане **до** freeze G (это не `draft/`, на пин не влияет).
6. Сессии R не входят в счётчик «3–5 completed» окна G (правило 3 арбитра:
   единый пин окна).
7. Правка `draft/` внутри активного окна = FAIL этого окна, новое окно,
   счётчик не переносится (правило 3/6 арбитра).

## Арбитр: bounded прецедент (ADJUDICATION-1)

<!-- sourced from ADJUDICATION-1, arbiter-gate-rules.md ## Precedents -->
<!-- canonical: sessions/sess-gate-arbiter-1/consensus-doc.md §Adjudications -->

При оценке MODE-формы gate-сессии арбитр проверяет ВСЕ условия ниже (conjunctively;
частичное совпадение исключения не даёт):

- [ ] каноническая `MODE:` отсутствует или имеет неканоническую форму (form-gap)
- [ ] пин `engine:` присутствует, разрешённое значение (не алиас)
- [ ] пин `arbiter:` присутствует, разрешённое значение (не алиас)
- [ ] пины согласованы между собой и с фактическим движком окна
- [ ] семантическое объявление режима сессии присутствует
- [ ] причина — документированный defect engine-skeleton (есть артефакт-доказательство:
      diff/ссылка на дефектный исходник, не утверждение арбитра)

Примечание: исключает wholly absent mode/pins/artifacts ⇒ не засчитывается по rule 2.
Полный канонический текст: `arbiter-gate-rules.md` §Precedents (ADJUDICATION-1).

## Pending-freeze amendment candidates (registered, not enforced)

| # | Candidate | Target | Status | Review trigger |
|---|-----------|--------|--------|----------------|
| R-1 | Rule-2 canonical MODE строка: расширить канон с `dev-dogfood/...` до двух префиксов `dev-dogfood/*` ∪ `operational/v2.x.y@*`; явно зафиксировать, что санкция non-counting scoped к «Отсутствие артефакта или пина» и MODE-form predicate в санкцию не входит (remediable formatting по ADJUDICATION-1) | `arbiter-gate-rules.md` rule 2 | `pending-freeze` (register-not-apply; контрольная сессия `sess-switch-over-control`, approved 2026-11-29) | next freeze или следующий council cycle — что наступит раньше |

## Чеклист исполнения (для новой сессии)

### П.0 Подготовка (agent-оператор, ~5 мин)
- [x] `git tag -a draft-rehearsal-1 808d5bb -m "rehearsal pin (re-pinned from 15c5a1e) — NOT a switch-over gate"` (исполнено 2026-11-27; пин сдвинут из-за содержательных правок `draft/` после составления плана)
- [x] `git tag -a draft-rehearsal-2 9662fb7 -m "rehearsal pin 2: draft@9662fb7 — repinned from 808d5bb; NOT a switch-over gate"` (исполнено 2026-11-29; перезапин по правилу 38: 10 коммитов в `draft/` с момента `draft-rehearsal-1`)
- [x] Секция «Rehearsal mode» в `switch-over-procedure.md` (5–6 строк: теги,
      пометка purpose, ADVISORY-вердикт) — фактически уже присутствует
      (switch-over-procedure.md lines 9–12), отдельный коммит не требуется.
- [x] Смоук старт-чеклиста: `bash tools/gen_engine.sh draft-rehearsal-2 --path draft/`
      → engine built; `python3 tools/check_engine_sync.py --engine-dir .engine/draft-rehearsal-2
      --ref draft-rehearsal-2` → engine-sync OK + engine-links OK;
      `python3 tools/check_gate_preflight.py --engine-dir .engine/draft-rehearsal-2` → preflight-links OK;
      `python3 tools/check_forward_port.py --base master --source HEAD --path fallback/
      --branch remotes/origin/v2-dev --against draft/` (из `../council/`) → пустой вывод.

### П.1–П.3 Репетиционное окно (2–3 сессии)
Каждая сессия:

#### Rehearsal #1 (`sess-rehearsal-1`) — выполнена 2026-11-29
- [x] Каталог `council-dev/sessions/sess-rehearsal-1/` с `task-brief.md` + `consensus-doc.md`.
- [x] Шапка брифа: `MODE: dev-dogfood/rehearsal`, `engine: draft@9662fb7`, `arbiter: v0.6.1@3d29792`, `purpose: rehearsal — not a switch-over gate`.
- [x] Старт по чеклисту dev-режима (генерация движка из пина, sync-проверка).
- [x] Задача сессии — не протокол, а обкатка: формат брифа, фазы, роли, фиксация находок **о самой процедуре** в consensus-doc.
- [x] По завершении: статус `completed`, verdict `ADVISORY`, 10 находок (high×2/medium×6/low×2+positive).

#### Rehearsal #2 (`sess-rehearsal-2`) — требуется [ ]

### П.4 Репетиционная gate-сессия арбитра
- [ ] Одна сессия на движке v1 (`arbiter: v0.6.1@3d29792`), locked Core,
      вход — completed-сессии окна R со всеми пинами.
- [ ] Вердикт-секция: `GATE VERDICT: ADVISORY PASS` / `ADVISORY FAIL`
      + список находок процедуры.
- [ ] Находки → правки `arbiter-gate-rules.md`/`switch-over-procedure.md`/плана (коммиты `v2-dev`).

### П.5 Контент для этапа G (параллельно)
Кандидаты содержательных правок `draft/` (оба прямо про регламент, из
консенсуса `sess-council-role-selection`):
- [ ] контракт анализатора ролей (advisory-роль: вход/выход/триггеры);
- [ ] порог сложности (критерии выбора расширенного состава).
Порядок: консилиум-сессии (dogfood-режимом допустимо) → решение оператора →
коммит(ы) в `draft/` вне окна.

### П.4 Репетиционная gate-сессия арбитра — пропущена (операторское решение: переход к G напрямую после R #1)
- [x]  ~~Одна сессия на движке v1~~ (не проводилась).

### П.5 Контент для этапа G — выполнен (10 substantive commits в `draft/` с момента `draft-rehearsal-1`)
- [x] Pre-Council Grill implementation
- [x] Clarification Round implementation
- [x] Out-of-Scope Findings channel
- [x] Role analyzer contract
- [x] Complexity threshold redesign

### П.6 Freeze G + текущее окно
- [x] `git tag -a draft-freeze-1 9662fb7 -m "freeze: draft-freeze-1 on 9662fb7"` (исполнено 2026-11-29).
- [x] pre-flight ссылок: `python3 tools/check_gate_preflight.py --engine-dir .engine/draft-freeze-1` → OK.
- [x] Engine sync: `python3 tools/check_engine_sync.py --engine-dir .engine/draft-freeze-1 --ref draft-freeze-1` → OK.
- [ ] Окно 3–5 completed-сессий, единый `engine: draft@9662fb7` (draft-freeze-1), без purpose-пометки.
- [ ] gate-сессия арбитра → `GATE VERDICT: PASS` ⇒ переход к
      `switch-over-procedure.md` (7 шагов; открытые решения Р1 `draft/→fallback/`
      при merge и Р2 окно сверки пинов — approve оператора при исполнении).

## После switch-over

Операционные сессии пинят `engine: v2.x.y@<sha>` (семантические релизы);
арбитражный пин сдвигается с хотфиксами v1 (`v1.0.x@sha`).
