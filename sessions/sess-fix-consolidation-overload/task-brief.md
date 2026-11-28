# Session Task Brief — Fix #5: Cognitive Overload of Consolidation Step 4 (HCD-critical, run 2)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (fix-list item, run 2 SUBJ-002/006; not a BLG entry)

## Session Goal
Закрыть находку #5 fix-плана серии догфуд (`dogfood-findings-fix-list.md` L20,
SUBJ-002/006 run 2, HCD critical, другими ролями не оспорена): когнитивная
перегрузка шага 4 консолидации в `draft/session-consolidation-prompt.md` —
нормализация матрицы + дедуп по нескольким критериям + консенсус-паттерны +
черновик всего Consensus Document + лимит 300 строк предписаны как **одна ручная
операция** оператора-модератора. Консилиум утверждает дизайн декомпозиции и
итоговый changeset. Результат — changeset proposal; лендинг через операторское
step-(5) approve и Документатора (§2 write rule AGENTS.md), один атомарный коммит.

## Background (verified at HEAD, 2026-11-28)
- Claim-vs-truth верификация (по BLG-sess-fix-3) подтвердила находку:
  `draft/session-consolidation-prompt.md` Step 1 (матрица) + Step 2 (дедуп:
  identical/conflicting/converging/neutral) + Step 3 (4 консенсус-вопроса) +
  Step 4 (черновик Consensus Document, шаблон ~14 секций, L67–134) + лимит
  300 строк (L11, L146, L157) — единая ручная операция.
- Бонус-дефект (обнаружен при верификации): таблица Step 1 имеет **5 колонок**
  (L19–20: Subject ID | Severity | Stance | Key Finding | From Role), а L28
  утверждает «N rows × 6 columns» — промпт противоречит собственной схеме.
- Первоисточник: `sessions/sess-doc-council-conduct-audit/reviews/review-hcd.md`
  L8 (critical), L35–36 (unchallenged, HCD-exclusive); consensus-doc run 2
  L60–61 (HCD reservation), L109–110 (Task Finding critical).
- HCD-рекомендации (источник, L51–57): (1) чеклист «сколько ролей отправило
  обзоры» перед нормализацией; (3) checkpoint mechanism после Step 3
  (поддержан RS: crash-resume gap — при прерывании после Step 3 результаты
  теряются); (4) Step 0 «Inventory» — перечислить роли до Step 1.
- Смягчение: в Koda-профиле Steps 1–3 выполняет **оркестратор**, а не оператор
  (`draft/koda-execution-mode.md` L155–156 Phase Mapping). В fallback OpenCode
  всё остаётся на операторе. Находка касается именно ручного исполнения.
- Граница (решение оператора 2026-11-28): «Exactly three roles» (L11, SUBJ-006,
  fix-list L21) — **отдельный пункт**, ждёт операторского вердикта DEFECT vs
  ADVISORY. Здесь консилиум фиксирует только границу: какие элементы роличного
  счёта (например, Step 0 Inventory / чеклист числа ролей) забирает эта сессия,
  чтобы не чинить дважды.
- v1 операционный `../council/fallback/session-consolidation-prompt.md` — frozen
  (правки только hotfix-flow §1.8). Прецедент фиксов #1/#2/#4: v1 не трогать,
  `premise-shift: none`. НО: находка касается именно ручного fallback-исполнения,
  канон которого живёт в v1, — ролевой арбитраж нужен (см. SUBJ-005).
- Прецеденты фикс-сессий: `sess-fix-ca3-trace-schema`, `sess-fix-engine-links`,
  `sess-fix-silent-routing`, `sess-fix-brief-provenance` (облегчённый протокол,
  Core-4, changeset proposal → оператор approve → Документатор → один коммит).

## Focus Areas
- [ ] Дизайн декомпозиции шага 4: подшаги с артефактами-чекпоинтами (матрица →
      дедуп-отчёт → консенсус-ответы → черновик) vs пошаговые инструкции без
      промежуточных файлов; что означает «checkpoint» в ручном fallback-режиме
      (файл в session dir? секция?); не раздувает ли декомпозиция общее число
      операций хуже original (критерий HCD — рабочая память, а не число шагов).
- [ ] Судьба лимита 300 строк: глобальный vs per-step vs appendix-механизм
      (L157 уже допускает appendix); согласованность с Step 5 self-check.
- [ ] Stance-mapping gap (MATERIAL OQ HCD, review-hcd L65): Step 1 требует map
      to support/oppose/null, но markdown-обзоры ролей не содержат секции stance;
      engine index.md L110 требует machine-readable поля. Чинить здесь (добавить
      stance в Output Structure) или отложить отдельным пунктом?
- [ ] Внутренние несогласованности промпта: «6 columns» vs 5 фактических (L28);
      границы с L21 (роличный счёт) — зафиксировать, что забирает эта сессия.
- [ ] Forward-port v1 (draft-only vs hotfix, premise-shift) + синхронизация
      prose-контрактов: `draft/index.md` L315–317 (Consolidation Prompt
      description), Phase Mapping `draft/koda-execution-mode.md` L155–156.

## Subject List
- `SUBJ-001`: дизайн декомпозиции консолидации (подшаги/чекпоинты в ручном
  fallback; семантика checkpoint; критерий «не хуже по рабочей памяти»)
- `SUBJ-002`: лимит 300 строк — глобальный / per-step / appendix-механизм
- `SUBJ-003`: stance-mapping gap — чинить в этом changeset или отложить
- `SUBJ-004`: внутренние несогласованности промпта (5 vs 6 columns) и граница
  с L21 (что из роличного счёта забирает эта сессия)
- `SUBJ-005`: forward-port v1 (draft-only vs hotfix, premise-shift) и
  синхронизация prose-контрактов (index.md, koda Phase Mapping)

## Additional Context / Constraints
- Conducted by the v1 engine (dev-engine, Mode A): `draft/` — объект обсуждения,
  не протокол. Engine materialized: `.engine/ab9ae1f` (engine-sync OK, verified
  2026-11-28; engine-links BROKEN 2 — v1-pinned exempt per fix #3, advisory).
- Облегчённый протокол по решению оператора 2026-11-28: без Pre-Phase 0 analyzer
  и без CA-3; ростер = Core-4 (Architect, R&S, HCD, Operations Engineer),
  1 раунд дискуссии.
- Правка — только `draft/` (объект обсуждения; коммитится после операторского
  approve через Документатора); v1 — только hotfix-flow (§1.8).
- Operator directive (run 1, authoritative): оператор-facing блоки — по-русски,
  с сущностью.
- Maximum simplicity (операторский принцип): минимальный changeset; не тащить
  L21, D1–D4 redesign, analyzer_enabled auto — отдельные пункты.
- Never-gating / verify-and-signal (прецедент фикс #2): если предлагается
  механическая проверка — только advisory.
- Subagents launch via `general` agent; `force-subagent-model` plugin pins модель
  (поправка оператора run 2).

## Pre-Phase 0 fields
- **analyzer_enabled:** `false` (облегчённый протокол по решению оператора
  2026-11-28; bounded design fix, Core-4 достаточно, HCD в ростере)
- **enable_clarification_pass:** `false` (облегчённый протокол; спорные места
  вынесены в Focus Areas/Subjects для ролевого арбитража)
