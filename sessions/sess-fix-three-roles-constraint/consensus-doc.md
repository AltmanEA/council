# Consensus Document — Fix #6: «Exactly three roles» vs Core+Extended roster

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **session_id:** sess-fix-three-roles-constraint
- **protocol:** облегчённый (решение оператора, прецедент фиксов #4/#5): Core-4,
  без Pre-Phase 0 analyzer, без CA-3, 1 целевой раунд дискуссии

## Decision
Находка `dogfood-findings-fix-list.md` L21 (SUBJ-006, run 2 CONFLICT) закрывается
как **DEFECT** (вердикт оператора из run 2 подтверждён 4/4 ролей). Промпт
консолидации и шаблон брифа жёстко кодируют «ровно три роли», что противоречит
модели Core+Extended и собственному Step 0 Inventory; в fallback-режиме проза =
реализация, а реальные сессии серии (Run 1–3) использовали 6 ролей. Changeset
(draft-only, v1 frozen):

1. **`draft/session-consolidation-prompt.md` L11** — параметризовать:
   > «You are reading output from the activated roles listed in the task brief
   > (Core roles plus any Extended roles activated for this session). Each output
   > is a markdown document following the standard Role Review structure. Produce
   > a single Consensus Document whose **main body is under 300 lines total**
   > (appendices are outside the cap; see Step 4).»
2. **`draft/session-task-brief-template.md` L11** — тот же корень-дефект
   (подтверждён при верификации MATERIAL-вопроса): «Pass the completed file as
   context to all **three subagents** in Phase 2» → «…all **activated subagents**
   in Phase 2» (или «all roles activated in Phase 2»).
3. **`draft/koda-execution-mode.md` L158–163** — удалить абзац
   **Role-count parameterization** целиком: после параметризации L11 он мёртвый
   reading-instruction shim; его удаление закрывает prose-contract расхождение
   (§1.7 AGENTS.md) и убирает второй источник правды о числе ролей.
4. **v1 (`../council/fallback/`) — НЕ трогать.** `premise-shift: none`
   (прецеденты фиксов #1–#5; §1.8 — v1 frozen).
5. **`dogfood-findings-fix-list.md`** L21 → `[x]` с аннотацией; CHANGELOGS.

## Rationale
- Convergent (4/4): DEFECT, не ADVISORY. Контраргумент run-2 (CCA/DocGov: «koda
  shim митигирует») опровергнут — shim в `koda-execution-mode.md` действует
  только в Koda-профиле; дефолтный OpenCode fallback не имеет translation layer,
  а именно там оператор читает L11 буквально.
- Convergent (4/4): внутреннее противоречие L11 («exactly three») ↔ Step 0
  Inventory L25–28 («roster may be parameterized / extended roster is permitted»)
  того же файла делает L11 невалидным независимо от внешних митигаций.
- Convergent (4/4): реальные Council-сессии серии = **6 ролей** → риск-поверхность
  реализована, не теоретична (закрывает MATERIAL[1] R&S).
- Convergent (4/4): template L11 «three subagents» — второй экземпляр того же
  корня (бриф — upstream-источник, «отравляет» ожидания ролей до Phase 2);
  чинится в том же changeset (Maximum simplicity — один класс правки).
- Convergent (4/4): koda-абзац удалить (dead after fix; sole-source-of-truth).
- Convergent (4/4): Step 0 sentinel НЕ добавляем — Step 0 уже пишет awareness-line
  «proceeding with all <M> delivered roles»; WARNING-префикс превращает норму
  (параметризованный ростер) в ложную тревогу; never-gating.
- Divergence resolved (2:2 → generic): формулировка L11 без имён Core-троицы.
  Обоснование: имена ролей уже живут в `draft/index.md §Base Roles` и
  `protocol-core §Role Activation Tiers` — их повтор в промпте = третий источник
  истины + хрупкость при изменении Core (sole-owner, прецедент SUBJ-003 фикс #4);
  generic-формулировка mirrors протокольную терминологию. (Arch/Ops предпочитали
  имена ради читабельности; аргумент sole-source признан сильнее.)

## Subjects with Outcomes
| Subject | Status | Notes |
|---------|--------|-------|
| SUBJ-001 DEFECT vs ADVISORY + объём | Agreed | DEFECT (4/4); правка L11 + template L11 |
| SUBJ-002 формулировка L11 + sole source | Agreed (диссентия записана) | generic «Core roles plus any Extended roles», pointer на task-brief как sole source |
| SUBJ-003 судьба koda-абзаца | Agreed | удалить L158–163 целиком |
| SUBJ-004 полнота / Step 0 | Agreed | Step 0 согласован; template L11 = 2-й экземпляр, включён; sentinel отклонён 4/4 |
| SUBJ-005 forward-port + prose-контракты | Agreed | draft-only, `premise-shift: none`; index.md description чист (не трогается) |

## Conflicts & Disagreements
- **SUBJ-002, имена Core в L11 (мягкий):** Architect + Ops — перечислить
  (Architect, R&S, HCD) для читабельности; HCD + R&S — generic. Разрешено в пользу
  generic (sole-source + не-хрупкость). Ни одна роль не считала исход блокером;
  Architect перешёл agree после фактов.

## Reservations
- **Architect:** при scale/изменении Core-ростера пересмотреть, не нужна ли
  явнаяперечисляемая ссылка; готовности подготовить v1-backport патч (пока
  `backport-deferred`, v1 frozen).
- **R&S:** canonical рольный словарь — единственный источник (`index.md
  §Base Roles`); следить, чтобы параметризованные прозы не заводили новых
  перечней имён.

## Open Questions
— None — (MATERIAL-вопросы ролей закрыты фактами оркестратора в Phase 3:
template L11 содержит «three subagents»; реальные сессии = 6 ролей).

## Material Questions (per role)
— None — (все MATERIAL OQ разрешены фактами Phase 3: FACT A template L11,
FACT B 6 ролей).

## Action Items
- [ ] (operator) step-(5) approve changeset → Documentation Worker → один
      атомарный коммит (пункты 1–5 Decision).
- [ ] (deferred) v1 backport consolidation-prompt wording — только по явному
      запросу оператора через hotfix-flow (§1.8), `backport-deferred` сейчас.

## Task Findings
- [critical→fixed] L11 «exactly three roles» vs Core+Extended + противоречие
  Step 0 Inventory того же файла; операторский decision paralysis при 4–6 ролях;
  риск silent omission Extended-выходов и непросрабатывания locked-core
  эскалации. SUBJ-001.
- [high→fixed] template L11 «all three subagents» — второй экземпляр того же
  корня (upstream-источник ожиданий ролей). SUBJ-004.
- [medium→fixed] koda Role-count parameterization shim — мёртвый после фикса,
  второй источник правды о числе ролей. SUBJ-003.
- [rejected] Step 0 WARNING-sentinel — redundant + против never-gating. SUBJ-004.

## Project-Wide Findings
— None —

## Post-Council Clarifications
— None — (конфликт SUBJ-002 разрешён роликой-арбитражем +sole-source критерием;
вердикт DEFECT — 4/4, операторского вопроса changeset не требует).

## Escalation References
— None —

## Downgraded Critical Findings
No moderator-forced downgrades. Critical (HCD/Arch/Ops/R&S) подтверждён всеми и
сохранён как DEFECT critical.

## Footer
Backlog (active): BLG-sess-doc-1..8, BLG-sess-fix-3, BLG-sess-fix-4.
Resolved since previous session: none.
Gate log: 0 marks received, 0 retained.

Status: **Resolved** (4/4 agree, 1 целевой раунд; диссентия по SUBJ-002 записана,
статус не затронут).
