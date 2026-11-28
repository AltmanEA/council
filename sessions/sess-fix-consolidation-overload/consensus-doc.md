# Consensus Document — Fix #5: Cognitive Overload of Consolidation Step 4

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **session_id:** sess-fix-consolidation-overload
- **protocol:** облегчённый (решение оператора): Core-4, без Pre-Phase 0 analyzer,
  без CA-3, 1 раунд дискуссии

## Decision
Находка `dogfood-findings-fix-list.md` L20 (когнитивная перегрузка шага 4
консолидации, HCD critical, SUBJ-002/006 run 2) подтверждена claim-vs-truth
верификацией и закрывается changeset'ом из одного оператора-facing файла плюс
prose-контракты:

1. **`draft/session-consolidation-prompt.md`** (ядро):
   - **Step 0 — Inventory**: перед Step 1 оператор перечисляет роли, фактически
     сдавшие обзоры (copy-paste из task-brief), и фиксирует расхождение
     («ожидал N по brief, получил M — продолжаю со всеми M»). НЕ меняет
     формулировку «exactly three roles» (граница с L21, вердикт оператора
     DEFECT vs ADVISORY остаётся отдельным пунктом).
   - **Шаг 4 декомпозируется** на подшаги 4a Consolidated Analysis → 4b Consensus
     Determination → 4c Draft Document; каждый завершённый подшаг фиксируется
     строкой `--- CONSOLIDATION CHECKPOINT --- <подшаг> — <что зафиксировано>`
     + секцией-резюме `## Consolidation Progress` (строка статуса на подшаг)
     внутри единого consolidation output. Никаких новых файлов (критерий рабочей
     памяти; файловые чекпоинты отклонены 3:1). Timestamp-комментарий в файле
     (`<!-- saved: ... -->`) — по желанию оператора.
   - **L28: «N rows × 6 columns» → «5 columns»** (таблица Step 1 из 5 колонок
     не меняется; альтернативы — 4 колонки (R&S) и 6-я `Source Ref` (Ops) —
     отклонены, см. Conflicts).
   - **Stance-эвристика в Step 1** (fallback, если у обзора нет секции Stance):
     негативный finding severity ≥ high → `oppose`; подтверждающие наблюдения
     без критики → `support`; нейтральные наблюдения → `null`.
   - **Лимит 300 строк** = потолок main body финального Consensus Document;
     appendix вне потолка, ссылка в main body обязательна (`[Full … in Appendix A]`);
     матрица нормализации и рабочие артефакты Steps 1–3 в cap не входят.
     Критерий must-stay/can-move: main body — только решения и actionable
     элементы (Decision, Rationale, Subjects table, Conflicts summary, Action
     Items, Task/Project-Wide Findings, Footer); appendix — сырые данные для
     audit trail (полная матрица, полные конфликтные пары, вербатим-логи).
   - **Противоречие секций устранено**: L146 «remove empty sections entirely»
     приводится к L158 «never skip — write `— None —`» (пустые секции остаются
     видимыми; перегруз снимается appendix-механизмом, а не удалением секций).
2. **`draft/index.md`** — Output Structure (L42–65): добавить обязательную строку
   `## Stance` (`support` / `oppose` / `null`) в структуру обзора роли
   (service-contract УЖЕ требует stance machine-readable — проза догоняет
   контракт, не расширяет его; правка одного draft-файла, v1 не трогается);
   синхронизировать описание Consolidation Prompt (L315–317) с новым дизайном.
3. **`draft/koda-execution-mode.md`** — Phase Mapping L155–156: «Steps 1–3» →
   «Steps 0–3» (упомянуть Inventory и checkpoint-строки; семантика делегирования
   оркестратору не меняется).
4. **v1 (`../council/fallback/`) — НЕ трогать.** `premise-shift: none`
   (прецеденты фиксов #1/#2/#4).
5. **`dogfood-findings-fix-list.md`** L20 → `[x]` с аннотацией; CHANGELOGS.

## Rationale
- Convergent (4/4): монолитный Step 4 — реальный дефект (HCD-critical из run 2,
  не оспорена); crash-resume gap подтверждён (RS/Arch/Ops).
- Convergent (4/4): checkpoint = маркер + progress-секция в ЕДИНОМ файле;
  файловые чекпоинты отклонены (HCD уступил по критерию рабочей памяти,
  «оба формата приемлемы»).
- Convergent (4/4): cap только на main body финального документа + appendix-механизм;
  противоречие L146/L158 устраняется в пользу `— None —`.
- Convergent (4/4): Step 0 Inventory — декомпозиционный pre-flight контроль,
  НЕ territory L21; формулировку «three roles» не трогает.
- Convergent (3/1, HCD автор находки → настаивал; Arch перешёл на компромисс):
  Stance-секция в Output Structure (один draft-файл) + эвристика в Step 1 как
  fallback. Ops принял эвристику, R&S — follow-up.
- Divergence resolved (3:2 → механика): таблица остаётся 5-колоночной, текст L28
  исправляется (наименьшая правка, Maximum simplicity).
- Ops: 300 строк реалистичен (фактический максимум проекта — 189 строк при
  6 ролях; типовая Core-4 сессия ~120–200).
- Convergent (4/4): v1 draft-only, `premise-shift: none`; prose-контракты
  синхронизируются в том же changeset (§1.7 AGENTS.md).

## Subjects with Outcomes
| Subject | Status | Notes |
|---------|--------|-------|
| SUBJ-001 декомпозиция + чекпоинты | Agreed | подшаги 4a/4b/4c, маркер + progress-секция в едином файле; файлы отклонены 3:1 |
| SUBJ-002 лимит 300 строк | Agreed | cap на main body; appendix вне cap со ссылкой; критерий must-stay/can-move; L146→`— None —` |
| SUBJ-003 stance-mapping | Agreed | Stance-секция в Output Structure (draft/index.md, один файл) + эвристика fallback в Step 1 |
| SUBJ-004 5 vs 6 columns + граница L21 | Agreed (диссентии записаны) | 5 колонок, L28 → «5 columns»; Step 0 Inventory включён, L21 не затронут |
| SUBJ-005 v1 + prose-контракты | Agreed | draft-only, `premise-shift: none`; index.md L315–317 + koda L155–156 синхронизированы |

## Conflicts & Disagreements
- **SUBJ-004, columns (мягкий, несущественный):** R&S — 4 колонки (Stance как
  internal attribute); Ops — 6-я `Source Ref`. Оба отклонены: Stance видима
  (роли теперь декларируют её), traceability уже есть через `From Role` + имя
  файла. Механическая правка текста — минимальная. Ни одна роль не считала
  исход критичным.
- **SUBJ-001, файловые чекпоинты:** HCD предпочитал файлы `dedup-result.md` /
  `consensus-status.md`, принял единый файл с маркерами («оба формата
  приемлемы», критерий — рабочая память). Не конфликт статуса.

## Reservations
- **R&S:** canonical stance rubric (вместо loose inference) — BLG-кандидат;
  полная алignment output-структур всех шаблонов со service-contract — follow-up.
- **Architect:** при появлении code-Moderator-адаптера пересмотреть checkpoint-
  маркеры как machine-readable контракт (сейчас — prose-конвенция).
- **Ops:** наблюдаемость прогресса на remote filesystem — закрыта progress-секцией
  в одном файле; при scale >5 ролей вернуться к оценке маркерной схемы.

## Open Questions
— None — (MATERIAL-вопросы ролей закрыты решениями раунда 1: среда оператора —
терминал с редактором, явная индикация возобновления не нужна).

## Material Questions (per role)
— None — (все MATERIAL OQ разрешены в Phase 3).

## Action Items
- [ ] (operator) step-(5) approve changeset → Documentation Worker → один
      атомарный коммит (пункты 1–5 Decision).
- [ ] (BLG candidate) canonical stance rubric + алignment output-структур
      (follow-up R&S, SUBJ-003).
- [ ] (BLG candidate) checkpoint-маркеры как machine-readable контракт для
      code-Moderator (Architect; связка с прецедентом фикс #1 ca-run.jsonl).

## Task Findings
- [critical→fixed] Монолитный Step 4 (5 когнитивных задач в одной ручной
  операции) + crash-resume gap. SUBJ-001.
- [high→fixed] Stance-mapping gap: контракт требует stance, проза не даёт
  источник. SUBJ-003.
- [medium→fixed] Противоречие L146 («remove empty sections») vs L158
  («never skip»): оператор не мог разрешить автономно. SUBJ-002.
- [medium→fixed] Cap 300 не масштабировался (14 секций); решён scope+appendix.
  SUBJ-002.
- [low→fixed] «6 columns» vs фактические 5. SUBJ-004.
- [info] 300 строк реалистичен для Core-4 (факт: 189 строк max при 6 ролях).

## Project-Wide Findings
— None —

## Post-Council Clarifications
— None — (конфликты несущественны, операторских вопросов changeset не требует;
граница L21 зафиксирована решением оператора до сессии).

## Escalation References
— None —

## Downgraded Critical Findings
No moderator-forced downgrades. Arch/Ops critical (crash-resume) подтверждён
всеми; финальная оценка — единый дефект SUBJ-001 (high после принятия fix-дизайна).

## Footer
Backlog (active): BLG-sess-doc-1..8 (см. backlog/project-backlog.md),
BLG-sess-fix-3, BLG-sess-fix-4. Resolved since previous session: none.
Gate log: 0 marks received, 0 retained.

Status: **Resolved** (4/4 agree, 1 раунд; диссентии записаны, статус не затронут).
