# Rehearsal → Gate Plan (двухэтапный протокол dogfood-окон)

Version: 2.1.0 (window-prep ritual перенесён с Assistant на оркестратора + определения окон как единственный владелец — consensus `sess-v4-opassistant-rework`, 2026-12-19)
Status: active (execution pending operator start — этап G цикла v3)
Owner: operator; исполняет agent-оператор сессии
Anchors: consensus `sess-branch-version-strategy` (`/home/pn/projects/council/sessions/sess-branch-version-strategy/consensus-doc.md`), `arbiter-gate-rules.md`, `switch-over-procedure.md`
changelog-path: none (implementation file, outside Documenter scope per AGENTS.md §1.6)

> **История v2-цикла.** Текст версии 1.0.0 (этапы R/G для v1→v2, пины
> `draft-rehearsal-*`/`draft-freeze-1`, арбитр v0.6.1@3d29792) исполнен полностью:
> R#1 `sess-rehearsal-1` (2026-11-29), этап P.4 пропущен по операторскому решению,
> G = `draft-freeze-1 @ 9662fb7` → gate PASS → switch-over v2.0.0. Полный текст —
> git history этого файла (до коммита replay 2026-12-11) и
> `council/sessions/sess-switch-over-control/`.

## Зачем (для цикла v3)

Двухэтапный протокол R→G был нужен для v2, когда `draft/` был пустым (баннерный
diff от операционного `fallback/` v1) — формальный PASS на пустом черновике не
покрывал v2-контент (решение №3 консенсуса `sess-branch-version-strategy`).

Для цикла v3 **этап R не проводится**: `draft/` содержательно наполнен заранее
(консилиумы и догфуд-сессии 2026-12-01…12-10: role analyzer, complexity threshold,
grill/clarifications/out-of-scope каналы, норма операторского диалога, koda
execution mode и т.д.), прошёл dogfood-окна 2026-12-01…12-07 (включая окно 1 на
`draft-freeze-2 @ 8251ec8`, 3/3 completed). Основание сразу выходить на этап G —
операторское решение по WIP «v3 phase sequencing» (Phase 2).

## Схема цикла v3

```
draft@a833b97 (после уборки следов плагина)
  │ freeze draft-freeze-3 (propose → approve[tag+sha] → execute)
  │ pre-flight + engine-sync
  ▼
Окно G: 3–5 completed dogfood-сессий, единый пин engine: draft@<sha-freeze>
  │ + gate-сессия арбитра на операционном движке v2
  ▼
GATE VERDICT: PASS ──► switch-over-procedure.md (v3 replay, 7 шагов)
```

## Пинов (разрешённые значения, никогда алиасы)

| Объект | Пин | Разрешение |
|---|---|---|
| Движок окна G | `engine: draft@<sha-freeze-3>` | freeze-tag `draft-freeze-3` ставится на HEAD `v3-dev` на момент freeze (после `a833b97`, последнего содержательного коммита `draft/`); до freeze — любой сдвиг `draft/` сдвигает пин и требует нового propose |
| Арбитр окна G | `arbiter: v2.0.0@0229e50` | операционный движок v2 (`v2-latest` peel = `0229e50` в `/home/pn/projects/council`); арбитр ведёт сессию на движке v2, locked Core |
| Движок dogfood-сессий окна | `engine: draft@<sha-freeze-3>` | материализация: `bash tools/gen_engine.sh draft-freeze-3 --path draft/`; проверка: `python3 tools/check_engine_sync.py --engine-dir .engine/<dir> --ref draft-freeze-3` |

## Правила (общие для окон)

1. Теги freeze: `draft-freeze-<N>` (rehearsal-теги цикла v2 — история). Ставится по
   двухшаговой процедуре autonomy matrix: propose (оркестратор) → approve
   оператора (tag+sha verbatim) → execute оркестратором.
2. Окно G: каждая сессия — `task-brief.md` + `consensus-doc.md`, два пина в шапке,
   каноническая `MODE:`, без purpose-пометки репетиции.
3. Пин окна неизменен: правка `draft/` внутри активного окна (Фаза 1 → consensus-doc)
   = сессия `invalid` (правило 4 арбитра); правка `draft/` в окне gate = FAIL окна,
   новое окно, счётчик не переносится (правила 3/6 арбитра).
4. Находки предшествующих окон/сессий правятся в `arbiter-gate-rules.md` /
   `switch-over-procedure.md` / этом плане **до** freeze (это не `draft/`, на пин
   не влияет). Replay 2026-12-11 закрыл этот пункт для текстов процедуры.
5. Файлы вне `draft/` (планы, правила, WIP) правятся и во время окна — запрет
   касается только `draft/`.
6. Подготовка окна (AGENTS.md §1.8, window preparation ritual): каждая сессия окна
   открывается подготовкой оркестратора по чеклисту П.0 — pre-flight линия
   (`PRE-FLIGHT · … · proceed`) обязательна (отсутствие линии = сессия
   невалидна, кроме явно зафиксированного per-session решения оператора);
   window-сессии — с draft-integrity guard kickoff hash. Сводки окна помечаются
   `WINDOW STATUS · … · not a verdict`.

## Определения (единственный владелец текста — этот файл; consensus `sess-v4-opassistant-rework`, D9/Q1=B)

- **Квалифицируемое окно** — окно с единым пином: после freeze текущего
  `draft-freeze-<N>`, один пин на все сессии окна, все сессии `completed`,
  0 prep-инцидентов.
- **Prep-инцидент** — инцидент подготовки сессии (ритуал, материализация
  движка, пины), обнаруженный до `consensus-doc.md` и потребовавший фикса
  вне `draft/`.

Порог автономии (5 квалифицируемых окон / 0 инцидентов) и его счётчик удалены
тем же консенсусом (D9/Q4=B) до решения о Moderator; определения сохраняются
для статусов самих окон. AGENTS.md и WIP ссылаются на них по пути (names only).

## Pending-freeze amendment candidates (registered, not enforced)

| # | Candidate | Target | Status | Review trigger |
|---|-----------|--------|--------|----------------|
| R-1 | Rule-2 canonical MODE строка: расширить канон с `dev-dogfood/...` до двух префиксов `dev-dogfood/*` ∪ `operational/v2.x.y@*` ∪ `dev-moderator/v3@*`; явно зафиксировать, что санкция non-counting scoped к «Отсутствие артефакта или пина» и MODE-form predicate в санкцию не входит (remediable formatting по ADJUDICATION-1). **Уточнение 2026-12-12:** префикс `dev-moderator/*` выведен из кандидатов — D4 code-Moderator закрыт операторским решением (consensus `sess-v4-fallback-primary`), режим не регистрируется; остальные префиксы в силе | `arbiter-gate-rules.md` rule 2 | `pending-freeze` (register-not-apply; контрольная сессия `sess-switch-over-control`, approved 2026-11-29) | next freeze или следующий council cycle — что наступит раньше |

## Чеклист исполнения (для новой сессии)

### П.0 Подготовка (agent-оператор, ~5 мин)
- [ ] Операторское решение Phase 1 закрыто (WIP «v3 phase sequencing»), лимит окон подтверждён.
- [ ] Forward-port чист: `python3 tools/check_forward_port.py --base v2-stable --source HEAD --path fallback/ --branch v3-dev --against draft/` (из `council-dev/`) → пустой вывод.
- [ ] Freeze: propose → approve оператора (tag+sha) → `git tag -a draft-freeze-3 <sha> -m "freeze: draft-freeze-3 — v3 gate"`; исполняет оркестратор.
- [ ] Смоук старт-чеклиста: `bash tools/gen_engine.sh draft-freeze-3 --path draft/` → engine built;
      `python3 tools/check_engine_sync.py --engine-dir .engine/<dir> --ref draft-freeze-3` → engine-sync OK + engine-links OK;
      `python3 tools/check_gate_preflight.py --engine-dir .engine/<dir>` → preflight-links OK.

### П.1–П.3 Окно G (3–5 сессий)
Каждая сессия: Mode B `dev-dogfood`, `engine: draft@<sha-freeze-3>`,
`arbiter: v2.0.0@0229e50` в шапке, подготовка оркестратором по П.0 (pre-flight
линия + draft-guard kickoff==finish), статус `completed` с consensus-doc.

### П.4 Gate-сессия арбитра
- [ ] Одна сессия на движке v2 (`arbiter: v2.0.0@0229e50`), locked Core,
      вход — completed-сессии окна G со всеми пинами.
- [ ] Вердикт-секция: `GATE VERDICT: PASS|FAIL` + таблица статусов + обоснование
      (формат — `arbiter-gate-rules.md` правило 7).
- [ ] Находки → правки `arbiter-gate-rules.md`/`switch-over-procedure.md`/плана;
      вердикт утверждает оператор.

### П.5 После PASS
- [ ] `switch-over-procedure.md` (replay v3) — отдельное операторское расписание,
      7 шагов; открытые решения Р1/Р2 — approve оператора при исполнении.
