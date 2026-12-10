# Consensus Document — sess-v3-debt-xref-a2

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-xref-a2

## Outcome
**Resolved** — 4/4 roles Status=agree, Stance=support (Phase 2: 4× agree+support; Discussion
Round 1: 4× agree reaffirmed with convergent concessions). Classification: Moderate (per brief);
`analyzer_enabled: false` (meta-task exemption), CA-3 not intended (no trace required).
Roles: Architect, Reliability & Security, Human-Centric Designer, Operations Engineer (extended).

## Decision

Развилка WIP line 130 (option A-2 debt task #6, консенсус `sess-v3-debt-xref`) закрыта решением
**EXECUTE NOW** — один прогон Documentation Worker нормализует numeric cross-ref-ссылки в
working path-form. Явный запрос оператора («проведи консилиум», 2026-12-08) — легитимный
триггер из изначального условия отложения («justified only at reopen-breach **or explicit
operator request**»); reopen-пороги debt #6 (total-low>100 OR single-token>15) при этом НЕ
нарушены — факт зафиксирован честно: основание одна только операторская реплика.

### Ключевая поправка совета (оркестраторский факт-чек, единогласно принята всеми 4)

Форма привязки, которую предполагали все четыре роли в Phase 2
(`docs/spec/documentation-rules §N.N`, в том числе с бэктиками), **НЕ резолвит** — предикат
`_bound_file_before` требует `*.md` токен непосредственно перед `§`; разрешение канонических id
(`_prose_hint_files`) ищет устаревшее дерево `docs/en/<id>/index.md` и не работает в dual-tree.
Единственная работающая форма (проверена прямой симуляцией `_Corpus.section_findings` и
сквозным прогоном `check_all.py` на копии):

    `docs/spec/documentation-rules/index.md` §N.N

Бэктики опциональны (не влияют), суффикс `/index.md` обязателен.

### D-1 · SUBJ-001: исполнять сейчас — **EXECUTE** (unanimous)

Операторский запрос снимает ограничение отложения (Ops: «the operator speaks»); объём тривиален
(12 файлов, prose-only, patch-байм), полностью обратимо (git revert + regenerate манифеста, OP-3).

### D-2 · SUBJ-002: объём и форма — **23 bulk-привязки + 1 surgical skip, all-or-nothing** (unanimous)

- **23 ссылки** из 24 нормализуются в working форму (перечень файлов — в Approval Packet);
  uniform across specs+guides (HCD: uniformity > verbosity trade-off; разделение specs/guides
  создало бы ровно тот mixed-convention дефект, против которого anti-phantom guard).
- **1 surgical skip:** `docs/spec/planned-architecture/decisions/index.md` line 36 (ADR-012,
  provenance-колонка `` `documentation-rules` §3.3 ``): раздел 3.3 ВЫВЕДЕН из
  `documentation-rules` консенсусом `sess-doc-redesign-spec-guide` — привязка к мёртвой цели
  перевернула бы LOW→broken-anchor **HIGH**. Дизпозиция (резервация R&S принята, HCD/Ops
  согласны): **не привязывать**; оставить историческим следом — строка 21 того же файла уже
  содержит аннотацию «the ADR is history … retired by consensus sess-doc-redesign-spec-guide».
  Ожидание приёмки: 1 остаточный unresolved low (исторический след, осознанный).
- Заглушечный косметический коммит запрещён: Approval Card обязана фиксировать точную форму
  (уроки D6/`sess-v3-qgate-rework`: проверка на фактическую схему носителя).

### D-3 · SUBJ-003: pre-check против ложного HIGH — **принят как фильтр осуществимости, не замена гейта** (unanimous)

Pre-check (симуляция всех привязок против текущего индекса заголовков `documentation-rules`)
обязателен ДО propose, фиксирует 23 PASS / 1 intentional skip; НЕ является заменой post-commit
прогона (R&S: pre-check проверяет текущее состояние, не пост-состояние).

### D-4 · SUBJ-004: acceptance-инвариант, маршрут, атомарность — **dual-snapshot + один коммит, без новой backlog-записи** (unanimous)

- Инвариант (OP-3, операторская сверка, не машинный гейт): post-commit `check_all` low ≤ pre
  AND high ≤ pre. Оба снапшота числами — в Approval Packet ДО approve (HCD) и в consensus-doc
  после (R&S audit trail). Ожидаемая post-база: in-scope cross-ref low **58 → 34+1**
  (numeric 24→1 residual, ambiguous 34 без изменений, high остаётся 0, exempt 4, вне объёма —
  без изменений).
- Маршрут: consensus → propose (Approval Packet) → операторский approve → Documentation Worker
  lands prose + patch bump + `gen_manifest.py` regenerate → ОРКЕСТРАТОР проверяет пост-снапшот →
  **один атомарный коммит** (AGENTS.md §2, single-commit invariant).
- Новая backlog-запись НЕ создаётся (Ops, единогласно): дизпозиция аннотирует WIP line 130
  (реестровая строка debt #6: «A-2 EXECUTED <date> via DW run, session sess-v3-debt-xref-a2»).
- Атомарность prose↔manifest (резервация R&S HIGH→принята как процедура): перед коммитом
  оркестратор проверяет, что манифест перегенерирован и пост-снапшот снят с рабочего дерева;
  частичное падение Worker'а → ничего не коммитится, git checkout docs/, повтор.

### D-5 · Норма формы (Architect) — **компромисс: строка нормы в Changeset-описании, не отдельная правка §7** (unanimous)

Рабочая форма НЕ выводима из поведения инструмента интуитивно (директория-путь даёт тихий LOW —
ровно дефект, который чиним). Удовлетворяется all-4 формулировкой в Approval Card Delta /
описании changeset: «норма: кросс-документные numeric §N.N-ссылки на documentation-rules
пишутся `docs/spec/documentation-rules/index.md` §N.N (`.md`-суффикс обязателен для rule-4(b))».
Отдельная структурная правка `documentation-rules` §7 (байм + DW-прогон ради одной строки) —
ОТКЛОНЕНА как ceremony (Maximum simplicity); при накоплении прецедентов — кандидат в будущий
DW-прогон.

## Subjects — outcomes
- SUBJ-001: agreed — EXECUTE NOW (D-1)
- SUBJ-002: agreed — 23 bulk working-form + 1 surgical skip, all-or-nothing (D-2)
- SUBJ-003: agreed — pre-check feasibility filter + mandatory post-commit run-gate (D-3)
- SUBJ-004: agreed — dual-snapshot invariant, DW route, one atomic commit, WIP-only closure (D-4)

## Role reservations (converged, none blocking)
- R&S: pre-check feasibility-only; post-commit run-gate первичен; §3.3 не привязывать ни при каких
  обстоятельствах (мёртвая цель); частичный landing Worker'а = дефект, ловится пре-коммит
  проверкой манифеста.
- HCD: вербосити длинных путей в guides принята как цена uniformity; пакет approve обязан
  содержать pre/post-дельту числами, иначе оператор верифицирует вручную (контра simple).
- Architect: норма формы должна быть записана (компромисс D-5 принят); future-риск: удаление/
  переименование числовых заголовков в documentation-rules сломает привязки — это уже покрывает
  broken-anchor HIGH детектор при следующих аудитах.
- Ops: WIP-аннотация вместо backlog-записи; классификация approve «mechanical».

## Project-Wide Findings
- [ ] BLG-cand-1 · [medium] · `_prose_hint_files` резолвит канонические id только через
  устаревшее `docs/en/<id>/index.md` → мёртвый путь в dual-tree, каноническая id-подсказка
  никогда не резолвится · why: все prose-hint-привязки в репо тихо не работают, будущие авторы
  пишут неработающую форму; чинится одной правкой периката (docs/spec|guide/<id>/index.md) ·
  approve/dismiss/defer?

## Task Findings
- numeric-популяция фактически 23 clearable + 1 retired-target (per D-2);
- бэктики не decisive — `.md` суффикс decisive (поправка к Phase 2 формулировкам R&S/Architect/Ops);
- остаток в 1 low (ADR-012 §3.3) осознанный, не phantom: исторический след с живой аннотацией.

## Open Questions
- (answered in-session) Форма: `.md`-суффикс, бэктики опциональны — решено факт-чеком.
- (deferred to operator) BLG-cand-1 promote/dismiss — ниже в promotion gate.

## Action Items
- scope: task — DW run по D-2 после операторского approve (проза-контракт §1.7: README не
  затрагивается — предикаты не менялись).
- scope: task — аннотировать WIP line 130 (EXECUTED + session ref) и Debt review watch-строку 35
  (58→35 in-scope) тем же changeset-коммитом.
- scope: task — dual-snapshot (pre/post числа) в Approval Packet и в этот consensus-doc post-factum.

## Escalations
— none.

## Downgraded critical findings
— none (критические находки имели конкретные failure modes + subject ids).

## Backlog mention
BLG-sess-v3--6 (resolved) — chained; BLG-sess-sel-2/-sel-3 deferred (unchanged). No new
cross-session findings retained pending gate reply.
