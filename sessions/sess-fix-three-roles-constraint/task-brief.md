# Session Task Brief — Fix #6: «Exactly three roles» vs Core+Extended roster (SUBJ-006, run 2)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (fix-list item, run 2 SUBJ-006; not a BLG entry)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L21 (SUBJ-006, run 2 CONFLICT →
вердикт в fix-плане): промпт консолидации `draft/session-consolidation-prompt.md`
L11 жёстко кодирует «You are reading output from **exactly three roles**
(Architect, R&S Specialist, Human-Centric Designer)», что противоречит модели
Core+Extended (`docs/spec/protocol-core/index.md` §Role Activation Tiers:
Extended = Core + доп. роли; реальная серия Run 1–3 использовала 6 ролей).
В fallback-режиме проза и есть реализация: оператор-модератор получает
инструкцию «ровно три роли» при 4–6 активированных ролях в брифе.
Консилиум разрешает спор DEFECT vs ADVISORY и утверждает итоговый changeset.
Результат — changeset proposal; лендинг через операторское step-(5) approve и
Документатора (§2 write rule AGENTS.md), один атомарный коммит.

## Background (verified at HEAD, 2026-11-28)
- **Ядро дефекта:** `draft/session-consolidation-prompt.md` L11 — единственное
  место в движке, где «three roles» дано как императивное ожидание оператора
  (подтверждено grep: живые вхождения только здесь, в koda-файле как reading
  instruction, и в index.md/шаблоне — про Core/Extended, не про счёт).
- **Внутреннее противоречие движка (усиливает DEFECT):** Step 0 Inventory
  (добавлен консенсусом `sess-fix-consolidation-overload`, фикс #5) уже
  оперирует «activated-role list from the task brief» и «the roster may be
  parameterized (extended roles activated per session); extended roster is
  permitted by protocol» (L25–28). То есть L11 («exactly three») прямо
  противоречит собственному Step 0 того же файла.
- **Koda-митигация (аргумент ADVISORY-стороны):** `draft/koda-execution-mode.md`
  L158–163 («Role-count parameterization») предписывает читать «three roles» как
  «the activated roles». Но это reading instruction **только для Koda-профиля**;
  в fallback OpenCode оператор читает consolidation prompt буквально.
- **Позиции run 2 (SUBJ-006 CONFLICT):**
  - Architect — DEFECT high: standalone-документ, читаемый оператором напрямую;
    «breaking expectation ≠ breaking parsing, но в fallback expectation IS the
    contract»; рекомендация #2 (review-architect L30): параметризовать на
    «activated roles», зеркально koda L160–165.
  - HCD — DEFECT critical: операторская точка отказа / decision paralysis; при
    5 ролях оператор не знает — ждать третью, игнорировать лишние или считать
    ошибкой; риск неполного consensus-doc → invalid раунд.
  - TA — DEFECT (canonical enforcement).
  - CCA — ADVISORY: koda reading instruction разрешает буквальный текст.
  - DocGov — ADVISORY.
- **Смягчение области:** правка — только `draft/` (объект обсуждения). v1
  операционный `../council/fallback/` frozen (§1.8), прецеденты фиксов #1/#2/#4/#5:
  v1 не трогать, `premise-shift: none`.
- **Прецеденты:** `sess-fix-ca3-trace-schema`, `sess-fix-silent-routing`,
  `sess-fix-engine-links`, `sess-fix-brief-provenance`,
  `sess-fix-consolidation-overload` (облегчённый протокол, Core-4, changeset
  proposal → оператор approve → Документатор → один коммит).

## Focus Areas
- [ ] Вердикт DEFECT vs ADVISORY: если DEFECT — объём правки; если ADVISORY —
      достаточно ли оставить koda reading instruction (но тогда остаётся прямое
      противоречие L11 ↔ Step 0 Inventory того же файла).
- [ ] Точная формулировка замены: «exactly three roles (…)» → «the activated
      roles listed in the task brief (Core three + any Extended roles)».
      Упоминать ли Core-тройку явно? Нужен ли pointer на task-brief как sole
      source ролящего списка (sole-owner, без дублирования — прецедент SUBJ-003
      фикс #4)?
- [ ] Синхронизация koda-профиля: после параметризации L11 абзац
      `koda-execution-mode.md` L158–163 («read "three roles" as "the activated
      roles"») становится мёртвым/избыточным → удалить, перефразировать или
      оставить как belt-and-suspenders? (prose-контракт §1.7 AGENTS.md)
- [ ] Согласованность со Step 0 Inventory: устраняет ли правка L11 всю
      двусмысленность ролящего счёта, или остались ещё места?
- [ ] Forward-port v1 (draft-only vs hotfix, premise-shift) + сверка
      `draft/index.md` §Phase 4 / Consolidation Prompt description на упоминание
      «three».

## Subject List
- `SUBJ-001`: вердикт DEFECT vs ADVISORY и, следом, факт/объём правки L11
- `SUBJ-002`: точная формулировка параметризации + pointer на task-brief как
  sole source (sole-owner, без дублирования)
- `SUBJ-003`: судьба абзаца Role-count parameterization в koda-execution-mode.md
  после параметризации L11 (delete / rephrase / keep)
- `SUBJ-004`: полнота — согласованность L11 со Step 0 Inventory и отсутствие
  других мест ролящего счёта в движке
- `SUBJ-005`: forward-port v1 (draft-only vs hotfix, premise-shift) + синхронизация
  prose-контрактов (index.md Consolidation Prompt description)

## Additional Context / Constraints
- Conducted by the v1 engine (dev-engine, Mode A): `draft/` — объект обсуждения,
  не протокол. Engine materialized: `.engine/ab9ae1f` (engine-sync OK, verified
  2026-11-28; engine-links OK).
- Облегчённый протокол по решению оператора (прецедент фиксов #4/#5): без
  Pre-Phase 0 analyzer и без CA-3; ростер = Core-4 (Architect, R&S, HCD,
  Operations Engineer), 1 раунд дискуссии.
- Правка — только `draft/` (объект обсуждения; коммитится после операторского
  approve через Документатора); v1 — только hotfix-flow (§1.8).
- Operator directive (run 1, authoritative): оператор-facing блоки — по-русски,
  с сущностью.
- Maximum simplicity (операторский принцип): минимальный changeset; не тащить
  соседние пункты (D1–D4 redesign, analyzer_enabled auto, version claims).
- Never-gating / verify-and-signal (прецедент фикс #2): механические проверки —
  только advisory; здесь правка чисто прозаическая, без новых гейтов.
- Subagents launch via `general` agent; `force-subagent-model` plugin pins модель
  (поправка оператора run 2).

## Pre-Phase 0 fields
- **analyzer_enabled:** `false` (облегчённый протокол по прецеденту фиксов #4/#5;
  bounded design fix, Core-4 достаточно)
- **enable_clarification_pass:** `false` (облегчённый протокол; спорные места
  вынесены в Focus Areas/Subjects для ролевого арбитража — DEFECT/ADVISORY
  разрешается голосованием ролей в Phase 3)
