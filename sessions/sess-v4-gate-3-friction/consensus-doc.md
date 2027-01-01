# Consensus Document — sess-v4-gate-3-friction

## Provenance (копия шапки task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v4@1759b5ba
- **engine:** draft@1759b5ba
- **arbiter:** v3.0.0@3b7ea06
- **pin:** draft-freeze-4
- **draft-guard-kickoff-hash:** b31ab46abe45685d — **guard-finish: b31ab46abe45685d** (независимый пересчёт `_draft_tree_hash_at` на пине; `draft/` за сессию не изменялся, kickoff==finish; witness: none (fallback) — пересчёт тем же оркестратором, честная оговорка арбитру)
- **verdict:** conditionally resolved (Phase 4: support×3, статусы agree×2 + concerns×1, ноль blocked, ноль незакрытых critical; оператор approve «Conditionally resolved для sess-v4-gate-3-friction» 2026-12-21)

## Status
completed · 1 discussion round (Moderate) · roster: Core-трио (Architect, Reliability & Security, Human-Centric Designer), analyzer off (meta exemption), CA-3 skipped (meta) · сессия 3 из 3 окна G — квота ≥3 completed закрыта этой сессией

## Decision

**Реестры находок сессий 1–2 (позиции 1–15) полны внутри своего предмета (тексты регламента draft-слоя), но трение окна шире их: систематизированный реестр трения дал пополнение в классе «устная практика окна» и «implementation-слой окна» (`rehearsal-plan.md`, команды ритуала, порядок WAL); критичного блокиратора нет, но одна позиция (stale-пины П.0) требует операторской правки ДО арбитра, т.к. арбитр читает stale-текст первым.** Схема передачи арбитру (конвергенция HCD, принята): без новой нумерации — поправки [A10]–[A15] к существующим позициям плюс lettered класс G3-R1…R4 («implementation-слой окна») с таблицей перекрёстных ссылок. Правила окна (`arbiter-gate-rules.md`, `rehearsal-plan.md`) в этой сессии — только данные; их правки — вне draft-пачки (implementation-файлы вне Documenter, AGENTS.md §1.6).

## Реестр трения G3 (поправки к реестрам 1–15 + новый класс; вход арбитру)

### Поправки к существующим позициям
- **[A11]** реестр 11 (COPY-ME саморечие) — **усилен**: ручная подстановка COPY-ME стала стандартом процесса во ВСЕХ ТРЁХ сессиях окна (нарушение канона нормализовано; HCD восстановил по артефактам). Порядок починки flip (R&S, HCD принят условно): pattern-set предикат ПЕРВЫМ, легитимизация подстановки в прозе — вторым; kickoff/finish-строки guard-хэша входят в COPY-ME обеих копий шаблона одним синхронным коммитом (draft-слой, пост-gate пачка).
- **[A12]** реестр 12 (неименованные поля) — расширен: поле `draft-guard-kickoff-hash` получает носителя через COPY-ME-канал (не отдельной секцией); владелец команды пересчёта — `tools/guard_hash.sh` (tools-контур, третья нога носителя).
- **[A14]** реестр 14 (cost-baseline форма) — масштаб уточнён: дрейф `phase2_wall=…` против контрактной `duration=…` повторялся во всех трёх сессиях (системный, не разовая импровизация); починка — форма в draft-секции «Ритуальные команды и формы» (носителе ниже).
- **[A15]** реестр 15 (spoofable) — усилен механикой R&S: `wal-vs-guard` молчит при ОТСУТСТВИИ поля kickoff-hash (`check_all.py` ветка `if declared:`) — omission проходит все предикаты; нужен presence-предикат (не merged в 12: класс «верификатор-молчун» отдельен от «поля без владельца», отказ R&S от merge принят).

### Новый класс G3-R (implementation-слой окна; вне draft-пачки)
- **G3-R1** [high] **Stale-пины `rehearsal-plan.md` без владельца обновления на цикл**: табло пинов и чеклист П.0 (строки 33/46–48/95–107) несут числа v2/v3-цикла (`draft-freeze-3`, `arbiter: v2.0.0@0229e50`, branch `v3-dev`); правило 2 карает и несовпавший пин (строка 56) → novice, следующий stale-чеклисту, получает non-countable сессию → квота недостижима → рестарт окна (самый дорогой фикс). Фикс: операторская правка implementation-слоя ДО арбитра (оператор approve 2026-12-21: «Правка П.0 → Mode A → арбитр»); ожидание gate здесь само есть риск — арбитр читает stale-текст первым.
- **G3-R2** [medium] **Невидимые импровизации порядка**: пара `starter-ritual` раньше `phase2-dispatch` в WAL всех трёх сессий — порядок нигде в текстах не зафиксирован (Architect: отдельная позиция — конфликт/пробел двух текстов `index.md`, а не отсутствующий владелец; починка в draft-текст ритуала, пост-gate пачка).
- **G3-R3** [medium] **Дыра верификации guard-хэша**: `_draft_tree_hash_at` пересчитывает по ЗАКОММИЧЕННОМУ дереву пина (`git ls-tree`, docstring) — незакоммиченные mid-phase правки `draft/` невидимы предикату; практика окна (`git status --porcelain -- draft/`) закрывает дыру устно. Фикс: явные kickoff/finish шаги `git status --porcelain -- draft/` в носителе ритуала + `git status` в guard-хелпер (tools-контур).
- **G3-R4** [low] **Интерфейс `check_gate_preflight.py`**: точная команда с `--engine-dir` в П.0 ЕСТЬ (строка 99; самокоррекция HCD по фактчеку оркестратора), но нет интерпретации выходов `MISSING`/`SKIPPED` — голый запуск читается как «гейт упал» (случилось живьём на старте этой сессии). Фикс: строка-расшифровка выходов в П.0 (implementation-слой, вместе с G3-R1).

### Носитель устной практики (конвергенция 3/3, трёхслойный раздел по слоям/срокам)
1. **Сейчас (implementation, до арбитра):** точные строки команд и расшифровки выходов → чеклист П.0 `rehearsal-plan.md` (G3-R1 + G3-R4 вместе).
2. **Пост-gate (draft-пачка, обе копии шаблона синхронно):** секция «Ритуальные команды и формы» в `session-task-brief-template.md` (WAL-имена переходов фазовой гранулярности — увязано с реестром 10; форма cost-footer; kickoff/finish-строки в COPY-ME) + текст порядка starter-ritual в `index.md` (G3-R2).
3. **Tools-контур (implementation-цикл):** `tools/guard_hash.sh` (пересчёт guard + `git status --porcelain -- draft/`), WAL-writer, presence-предикат kickoff-hash, pattern-set предикат `[A11]` (интерфейс ошибок — self-documenting, §6.1; не карать легальные non-gate формы).

## Subjects with outcomes
- `SUBJ-001` (импровизации vs реестры): **agreed** — полнота подтверждена внутри предмета 1–15; пополнение через [A11]/[A12]/[A14]/[A15] + G3-R2.
- `SUBJ-002` (ручные error-prone шаги): **agreed (conditionally)** — G3-R3, G3-R4, tools-нога носителя; разногласие merge-vs-separate закрыто в пользу раздельности (R&S).
- `SUBJ-003` (правила окна vs практика): **agreed** — G3-R1 (high, до арбитра); правило 1 `arbiter-gate-rules.md` понижено до low (текстовая пометка «для окна v3», калибровка по grep-фактчеку оркестратора).
- `SUBJ-004` (completeness-сводка): **agreed** — схема [A10]–[A15] + G3-R принята оркестратором для досье арбитра.

## Role reservations (tied to subjects)
- R&S (SUBJ-002): порядок «предикат до прозы» в [A11] обязателен; маршрутизирующее правило: ошибка возможна при верном тексте → предикат; ошибка от отсутствия/гниения текста → носитель/правка.
- Architect (SUBJ-003/004): stale-механика П.0 (нет владельца обновления на цикл) — high именно поэтому, а не из-за устаревших чисел как таковых.
- HCD (SUBJ-002): независимого свидетеля finish-пересчёта в fallback нет — постоянная строка `witness: none (fallback)` с presence-проверкой вместо ложной верификации.

## Task Findings
См. «Реестр трения G3» (поправки [A11]–[A15], класс G3-R1…R4, носитель; ролевая атрибуция — в отзывах r1/r3).

## Project-Wide Findings
— Нет (реестр живёт в consensus-doc'ах окна; cap ≤3 не тратится — прецедент решения оператора сессий 1–2).

## Open Questions (передаются арбитру)
1. Судьба реестра implementation-слоя: G3-R1/R4 — оператор правит П.0 до вердикта (approve 2026-12-21 дан); подтверждает ли арбитр, что вердикт выносится по ПРАВЛЕНОМУ чеклисту (и тогда в досье — diff до/после), или по stale-снимку с оговоркой?
2. Финальная граница pattern-set предиката (набор форм `pin:`, плейсхолдеров, presence kickoff-hash) — tools-цикл с оператором; арбитру — не превышать ли строгость (легальные non-gate формы `arbiter: n/a`).
3. Самосвидетельство окна (D5-замер, finish-guard тем же оркестратором): достаточно ли честной оговорки `witness: none (fallback)` для вердикта, или арбитр требует второй независимый прогон guard-хэша своей сессией?

## Action Items
- scope: task · реестр G3 ([A10]–[A15] + G3-R1…R4) включён в gate-досье арбитра (сессия `sess-v4-gate-arbiter`) вместе с реестрами 1–15; засчитывание — за арбитром (правило 9).
- scope: project · ДО арбитра: правка пинов/П.0 `rehearsal-plan.md` на цикл v4 (G3-R1/R4) — отдельный propose-коммит implementation-слоя (оператор approve порядка «Правка П.0 → Mode A → арбитр» 2026-12-21).
- scope: task · после PASS арбитра: draft-нога носителя (секция форм, COPY-ME kickoff/finish, порядок starter-ritual, реестры 1–15) в пачку правок `draft/` → новый freeze+окно по §1.8; tools-нога (предикаты, guard_hash.sh, WAL-writer) — отдельным tools-циклом.

## Оркестраторский замер (горизонт D5, редакция 2026-12-11)
Просьб оператора «понять» за сессию: **0** (журнал — эта строка; цитата при N>0).

## References
- Раунды: review-architect.md / review-architect-r3.md, review-reliability-security.md / review-reliability-security-r3.md, review-human-centric.md / review-human-centric-r3.md.
- WAL: wal.jsonl — полные пары starter-ritual, phase2-dispatch, phase3-dispatch.
- Фактчекинг оркестратора: `check_all.py` — ветка `if declared:` (молчание при отсутствии поля), docstring `_draft_tree_hash_at` (committed tree); `rehearsal-plan.md` строки 33/46–48/95–107 (stale-пины v2/v3), строка 99 (точная preflight-команда ЕСТЬ), строка 56 правило 2 (несовпавший пин карается); `session-task-brief-template.md` — git-трекаем в `draft/` (draft-слой); `_draft_tree_hash_at('draft-freeze-4')=b31ab46abe45685d` на finish; `git status -- draft/` = 0.
- Живой материал: `sessions/sess-v4-gate-1-docsep/`, `sessions/sess-v4-gate-2-dogfood/` (данные).

## Термины сессии
(агрегаты блоков ролей; полные таблицы — в отзывах)
- трение — места, где регламент заставил оркестратора импровизировать или рисковать ошибкой.
- устная практика — порядок действий/команды, живущие только в исполнении, без текстового носителя.
- presence-предикат — проверка НАЛИЧИЯ обязательного поля (а не только его значения).
- верификатор-молчун — предикат, молчащий в ветвях, где обязан предупреждать.
- stale-чеклист — чеклист с числами (пины, теги) предыдущего цикла без механизма обновления.
- non-countable — сессия, не засчитываемая в квоту окна (правило 2).
- witness: none (fallback) — постоянная пометка: пересчёт guard-хэша тем же оркестратором, внешнего свидетеля в fallback-режиме нет.

---
Backlog: активно BLG-sess-swi-3 (deferred, deferral_expires 2027-03-07); с прошлой сессии не разрешено ничего; новых записей нет.

cost: phase2_wall=6m43s · phase3_wall=6m30s · rounds=1 · touchpoints(operator replies)=1 · role_outputs=6 · replays=0
