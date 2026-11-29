# Consensus Document — sess-fix-version-claims

## Provenance (copied from task brief)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** — None —
- **pin:** n/a

## Decision
Закрыть fix-list L34 (stale «Aligned with v0.4.0/v0.3.1» + «fallback 0.3.0»,
run 2 high, SUBJ-008): **УДАЛИТЬ** все три устаревших alignment-футера —
`draft/index.md` L359, `draft/session-consolidation-prompt.md` L240,
`docs/spec/glossary/index.md` L254 (+ висячий разделитель L252). Без
version-free замены, без автоподдержки, без anti-drift детекта. v1 frozen
не тронут. Один атомарный коммит: фаза A (Документатор, глоссарий) + фаза B
(draft×2).

## Rationale (claim-vs-truth)
- **Находка верна в ядре** (в отличие от L32/L33): `draft/index.md` L359
  «v0.4.0 / 0.3.1» при фактических 0.6.1/0.5.2 (манифест);
  `draft/session-consolidation-prompt.md` L240 «fallback/index.md 0.3.0» при
  фактическом v1 0.6.1. Уточнение: проект-reference к моменту рассмотрения —
  0.5.2 (бамп L32), а не 0.5.1 из формулировки находки.
- **SUBJ-001 (4/4):** автоподдержка = второй источник истины (sole-owner —
  frontmatter + манифест, §2.2) либо вечный детект («кто детектит детект?»);
  version-free (ii) оставляет residue-неоднозначность цели и не даёт
  machine-потребителю ничего (grep tests/tools = 0, Ops verified). Удаление —
  единственный вариант без side-effect цепи (stale signal хуже отсутствия,
  HCD; REC-1).
- **SUBJ-002 (4/4 после таргетного раунда):** футер глоссария L254 —
  «as of 2026-11-25 — Glossary v0.25.0» при frontmatter 0.28.0: дрейф три
  минора, строка стоит инлайн как present-tense утверждение, исторический
  datum уже зарегистрирован в `CHANGELOGS/glossary.changes.md` (запись
  v0.25.0, проверено). Критерий раунда: датированный alignment-футер
  допустим, пока версия документа равна или в пределах одного минора от
  заявленной; далее — stale claim. v1-футеры (`../council/fallback/` L178/
  L127) — frozen, вне скоупа.
- **SUBJ-003 (4/4):** двусмысленность цели «fallback/index.md» (v1 0.6.1 vs
  draft 0.7.0-draft) снимается удалением; при любом сохранении потребовала бы
  отдельного разрешения — лишний coupling.
- **SUBJ-004 (4/4):** детект не вводится (prose-only, 0 consumers; прецедент
  L33 — механический детект prose-контрактов не changeset). При повторном
  появлении класса с machine-потребителем — новый BLG-кандидат.
- **SUBJ-005 (4/4):** newly-red = 0 (Ops baseline 33F/903P, все pre-existing
  `test_install_hooks.py`); `.engine/` — генерируемый, ручные правки запрещены
  (перегенерация после лендинга); чужие незакоммиченные `.opencode/`-правки в
  коммит не входят; `premise-shift: none` (v1 содержит те же футеры, но frozen
  — hotfix-flow §1.8 при явном запросе оператора).

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (способ устранения) | Agreed | удалить; без замены и автоподдержки |
| SUBJ-002 (скоуп: глоссарий/v1) | Agreed | глоссарий — удалить (таргетный раунд A); v1 — нет |
| SUBJ-003 (цель «fallback/index.md») | Agreed | снимается удалением |
| SUBJ-004 (anti-drift) | Agreed | без детекта; BLG при рекуррентности |
| SUBJ-005 (коммит/bumps/newly-red/premise-shift) | Agreed | A+B один коммит; patch-бамп глоссария; newly-red 0 |

## Conflicts & Disagreements
- **SUBJ-002 (Arch/R&S delete vs HCD/Ops exclude):** таргетный раунд → A
  (delete). Критерий допустимости датированного alignment-футера зафиксирован
  в Rationale. HCD отозвал concerns-позицию после вердикта (recommendation 1
  его ревью = REMOVE и есть выбранный вариант).

## Reservations
- **Ops:** версия v1-frozen остаётся с теми же футерами — осознанный accepted
  risk frozen-модели; при явном операторском запросе — hotfix-flow (tag
  v1.0.x, paired commit, `premise-shift: none`).
- **HCD:** потеря визуального маркера «сверено» принята сознательно; при
  будущем спросе на сигнал — structured frontmatter-метадата
  (`last_verified`), не prose-футер.

## Open Questions
— None — (OQ ролей закрыты: ghost-ссылки fallback = L41; discouraged-pattern
ноrmа в documentation-rules = надмерная проза при удалённом классе; датированные
акты — changelog-механизм.)

## Approved changeset (proposal — конкретный текст)

### 1. `draft/index.md` L359 (после §Compliance Notes) — было:
```
*Aligned with planned architecture v0.4.0 and project reference 0.3.1.*
```
стало: *(строка удаляется целиком)*

### 2. `draft/session-consolidation-prompt.md` L240 — было:
```
*Aligned with fallback/index.md 0.3.0 — session consolidation prompt.*
```
стало: *(строка удаляется целиком)*

### 3. `docs/spec/glossary/index.md` L252–254 (фаза A, Документатор) — было:
```
---

*Aligned with project documents as of 2026-11-25 — Glossary v0.25.0: Framework
Principles subsection added (…); RU mirror synchronized.*
```
стало: *(разделитель и футер удаляются; исторический datum сохранён в
`CHANGELOGS/glossary.changes.md` v0.25.0)*. Frontmatter `Version: 0.28.0` →
`0.28.1` (patch — удаление stale-футера без изменения определений) + запись
changelog; манифест перегенерировать `gen_manifest.py`; re-pin гайдов не
требуется (guide-stale по version — advisory, patch-бамп глоссария триггером
не является; верифицировать при лендинге).

## Action Items
1. Фаза A (Документатор, после approve): `docs/spec/glossary/index.md` —
   правка 3 + patch bump 0.28.1 + changelog `glossary.changes.md` +
   `gen_manifest.py`.
2. Фаза B (implementation, оркестратор): правки 1–2 в `draft/`.
3. `dogfood-findings-fix-list.md` L34 → `[x]` с аннотацией (заявка верна в
   ядре; уточнение 0.5.1→0.5.2; найденный при сверке экземпляр глоссария
   закрыт по критерию таргетного раунда).
4. `WIP.md` — отметить фикс L34 (тот же атомарный коммит).
5. Коммит — один атомарный (A+B), трейлер `premise-shift: none`; файлы
   `.opencode/` (чужие правки) в коммит не включать.
6. После лендинга: `bash tools/gen_engine.sh v1-latest` не требуется (движок
   v1 не менялся); при правках draft следующий dogfood-пин сам подтянет
   очищенные футеры.
7. newly-red=0 верификация: pytest tests/ (baseline 33F/903P pre-existing
   `test_install_hooks.py` @472ddd7).

## Downgraded Critical Findings
- Arch SUBJ-001 critical→consensus medium: bounded (prose-only, 0 machine
  consumers), reversible (revert), OP-1 supreme.

## Trace
Phase 2: 4 Core-роли (облегчённый протокол, прецедент #4–#6; ca3: pass not
intended) → Консолидация (consolidation-round1.md) → таргетный раунд SUBJ-002
(вердикт A) → 4/4 agree.
Artifacts: `sessions/sess-fix-version-claims/{task-brief.md,consolidation-round1.md,review-architect.md,review-reliability-security.md,review-human-centric-designer.md,review-operations-engineer.md}`.
