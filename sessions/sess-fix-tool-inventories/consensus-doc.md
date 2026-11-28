# Consensus Document — Fix #7: Tool inventory divergence across four sources (SUBJ-003, run 1; fix-list L26)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **session_id:** sess-fix-tool-inventories
- **protocol:** облегчённый (операторский прецедент фиксов #4–#6): Core-4
  (Architect, R&S, HCD, Ops), без Pre-Phase 0 analyzer, без CA-3, 1 целевой раунд.

## Decision
Находка `dogfood-findings-fix-list.md` L26 (SUBJ-003, run 1, high; операторское
решение серии Q3=A / action A-4) закрывается как **DEFECT** (4/4). Четыре
параллельных перечисления инструментов (`tools/README.md`, `AGENTS.md` §1.7,
`impl-guide.md` Component matrix, `documenter-service/index.md` L90 «Surviving
tooling») расходятся; строка README L25 (`tests/ … removed`) ложна на диске
(22 фикстуры `tools/tests/fixtures/check_drift/phase4/`) и по факту корня
(40 активных `.py`) — реализованный instance класса BLG-sess-doc-3. Канон —
`tools/README.md`; остальные три источника деградируют до указателей.

### Changeset (единый атомарный коммит)

**Канон `tools/README.md` (implementation file):**
1. Секция **«Scope and boundaries»** сразу после таблицы инструментов — короткий
   параграф + 5 буллет-строк, задающих ГРАНИЦУ инвентаря (Ambiguity 1, 4/4):
   операционные `tools/*.py|*.sh` = инвентарь таблицы; `hooks/` — warn-only
   pre-commit (отд. строка таблицы); `tools/archive/` — retired (история, не
   инвентарь); `tools/tests/fixtures/` — данные, не инструмент; корневой `tests/`
   (40 файлов) и `dist/` — project/dev tooling, ВНЕ инвентаря канона, граница
   «Documenter-core vs project/dev tooling» описана здесь, письменно (закрывает
   open-question серии в объёме A-4; дальнейшая экспансия — вне скоупа).
2. **Freshness-маркер** над таблицей: `> Inventory verified against disk:
   2026-11-28 (see tools-inventory advisory).` (Ambiguity 3; авто-проверка —
   п.6, ручная дата — дешёвое дополнение для человека).
3. Строка **`tests/`** → честно: каталог существует; содержит fixtures retired
   drift-машинерии; корневые тесты — вне канона (см. Scope).
4. Поправка claim-vs-truth буквы находки: «14 на диске» → **12** операционных
   инструментов (vendor-цепочка удалена `41f21be`); фиксируется в README и
   аннотации fix-list (прецедент L19).

**Спеки (через Документатора, step-(5) approve, §2):**
5. `docs/spec/documenter-service/impl-guide.md`:
   - L162 DoD-ссылка `tools/tests/fixtures/` переформулирована (контракт остаётся
     convention-ссылкой, но не утверждает содержимое); **мёртвые фикстуры
     `tools/tests/fixtures/check_drift/phase4/` (22 файла) удаляются** —
     recoverable via git (прецедент L25) (Ambiguity 2; Ops MATERIAL[1] решён:
     спека правится в том же changeset, не `[draft-only]`-аннотацией).
   - Component matrix: добавляется оговорка, что матрица — распределение компонентов
     Документатора, НЕ инвентарь `tools/`; канон инвентаря — `tools/README.md`.
   - bump версии + CHANGELOG (bump_version.py).
6. `AGENTS.md` §1.7 (implementation file): список остаётся **recall-памяткой**,
   но снимается претензия на исчерпывающуюсть; добавляется явный указатель
   «полный инвентарь — канон `tools/README.md`» (Ambiguity 1 / Q3=A).
7. `docs/spec/documenter-service/index.md` L90 «Surviving tooling» (через
   Документатора, тот же bump-контур): деградирует до указателя на канон
   (четвёртый источник, найден Architect) — перечисление сворачивается, детальная
   проза остаётся.

**Механический детект (implementation file, never-gating):**
8. `tools/check_all.py`: новая advisory-группа **`tools-inventory`** (~20 LOC):
   сверка строк таблицы README с фактическим листингом `tools/` (ghost-row →
   medium; disk-файл без строки → medium; потолок **medium**, never-gating,
   блок-хук grep `severity=high` не задевается — прецедент `manifest-source-drift`).
   Тесты `tests/test_check_all_tools_inventory.py`.
9. `tests/test_dist_composition.py` — проверено Ops: ни один тест не asserts на
   содержимое README; dist копирует README verbatim, remap его не трогает →
   dist-учёт в changeset НЕ нужен.

**v1 / master — НЕ трогать:** `premise-shift: none` (прецеденты #1–#6; §1.8
v1 frozen; AGENTS/README/specs — dev-workspace артефакты).

**Прочее:**
10. `dogfood-findings-fix-list.md` L26 → `[x]` с аннотацией (включая поправку
    «14→12»); CHANGELOGS.

## Rationale
- Convergent (4/4): DEFECT; канон README + деградация остальных до указателей —
  корректная sole-source структура (Q3=A исполняется).
- Convergent (4/4): ложная строка README L25 — реализованный instance класса
  BLG-sess-doc-3; требует truth-коррекции в том же changeset.
- Convergent (4/4): boundary-буллет = короткий письменный параграф ПРЯМО в README
  (Maximum simplicity; Ops/HCD/R&S), не отдельный документ.
- Convergent (4/4): never-gating неоспорим; любая инвентарная проверка ≤ medium.
- Divergence resolved (3:1): freshness = **автоматическая** advisory
  `tools-inventory` (Arch/R&S/Ops) поверх дешёвой ручной даты; чисто ручной
  маркер HCD отклонён — деградирует молча, не делает дрейф видимым. HCD
  аргумент учтён: дата остаётся как человекочитаемое дополнение.
- Divergence resolved (2:2 → компромисс): AGENTS §1.7 — список остаётся
  recall-слоем (HCD: быстрое узнавание) НО без ложной полноты + pointer на
  канон (Architect: нет четвёртого конкурирующего источника). Убирает и
  «ложную полноту», и стоимость поддержки.
- Convergent (4/4): Ops MATERIAL[1] решён — impl-guide L162 правится синхронно
  (не аннотацией), фикстуры удаляются, DoD-разрыв закрывается в одном коммите.
- Convergent (4/4): zero test-baseline impact (Ops, fresh run); newly-red = 0.

## Findings Ledger
- [high] README L25 `tests/ removed` ложна на диске и по корню — instance
  BLG-sess-doc-3. SUBJ-003-A.
- [high] четыре конкурирующих перечисления (README/AGENTS §1.7/impl-guide
  matrix/index.md L90). SUBJ-003-B.
- [medium] 22 мёртвых фикстуры phase4 + DoD-контракт спеки на них. SUBJ-003-C.
- [medium] отсутствие письменного boundary-критерия Documenter-core vs
  project/dev tooling. SUBJ-003-D.
- [low] буква находки «14 на диске» устарела (было 13+README до `41f21be`).
  SUBJ-003-E.
- [rejected] чисто ручной freshness-маркер (HCD) — деградирует молча. SUBJ-003-F.
- [rejected] `[draft-only]`-аннотация impl-guide L162 вместо правки (Ops) —
  оставляет DoD-разрыв. SUBJ-003-G.

## Project-Wide Findings
— None — (дальнейшее обогащение boundary-критерия — вне скоупа A-4, open-question
серии остаётся открытым для более широкого определения; регистрируется оператором
при желании как BLG-кандидат.)

## Post-Council Clarifications
— None — (Ambiguities 1–3 разрешены голосованием ролей +sole-source/never-gating
критериями; MATERIAL[1] Ops закрыт решением править спеку синхронно.)

## Escalation References
— None —

## Downgraded Critical Findings
No moderator-forced downgrades.

## Footer
Backlog (active): BLG-sess-doc-1..8, BLG-sess-fix-3, BLG-sess-fix-4.
Resolved since previous session: none.
Gate log: 0 marks received, 0 retained.

Status: **Resolved** (4/4 agree, 1 целевой раунд; расхождения freshness (3:1) и
AGENTS §1.7 (2:2→компромисс) записаны, статус не затронут).
