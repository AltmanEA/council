# Consensus Document — sess-fix-complexity-criteria

> Fix-list L32: критерии сложности D1–D4 выведены из числа строк → ре-дизайн
> критерия целиком (мандат оператора, run 2 Q1 Supplement v3).

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (прямая находка fix-list L32, run 2 SUBJ-005)
- **pin:** n/a
- **ca3_skipped:** true · **ca3_skip_reason:** operator (облегчённый протокол, прецедент #4–#6)
- **status:** Resolved (4/4 agree, раунд 2 targeted)

## Decision

**D-A (SUBJ-001/003). Новый критерия — качественная рубрика C1–C3** вместо
D1–D4; все size-счётчики (строки/файлы/директории) удалены; цикличность D4
устранена (role count — вывод, не вход; остаётся в §Calibration корелатом).
Новая sole-owner секция `draft/session-complexity-threshold.md`:

```markdown
## Complexity Dimensions

A task's complexity is assessed across three independent dimensions.
Evaluate each by the **presence of qualitative indicators**, not counting.

| # | Dimension | Simple | Moderate | Complex |
|---|-----------|--------|----------|---------|
| C1 | Scope Type — nature of artifacts changed | Prose or fix within one document / module | Crosses boundaries: spec ↔ tooling ↔ docs; cross-worktree forward-port | Alters protocol semantics, role definitions, or canonical rules |
| C2 | Decision Irreversibility — can the outcome be undone? | Fully reversible (add-only, rename, reword; revert of a forward-port) | Partially irreversible (delete/move of content with cross-references) | Irreversible (remove roles, alter consensus rules, modify canonical artifacts) |
| C3 | Branching Complexity — divergent perspectives to reconcile | Single decision path; no SUBJ-items needed | 1–2 divergent perspectives requiring reconciliation | 3+ divergent perspectives, or unresolved conflicts between perspectives |

**Classification rule:**
- All three Simple → class **Simple**. No analyzer needed. Skip to Phase 1.
- Any Complex → class **Complex**. Mandatory analyzer with Extended roles.
- Otherwise (any Moderate, none Complex) → class **Moderate**.
  Auto-launch advisory analyzer; operator may disable via flag.

**No aggregation overrides:** a single Moderate stays Moderate — complexity
means *depth*, not *breadth* (empirical resolution of sess-g-2 F5: the former
«2+ Moderate → Complex» produced false Complex for a medium task).
Escalation beyond the rule is the operator's call (OP-1), not a formula.

### Worked Examples (from real sessions)

- **Simple** — `sess-rehearsal-2`: one procedural question, same pin, Core-only.
- **Moderate** — `sess-g-2`: validating a criterion against historical sessions,
  cross-references between draft and session artifacts.
- **Complex** — `sess-doc-council-conduct-audit`: audit of 5+ spec documents,
  6 roles, protocol-conformance questions.
- **Complex** — `sess-branch-version-strategy`: two version branches,
  switch-over semantics, multi-worktree strategy rules.
```

Секции §Fallback Mode / §Default Decision Rule / §Calibration сохраняются
(checklist-шаблон внутри §Fallback — переписать на C1–C3 + Classification
одной строкой); §Meta-task Exemption остаётся, R&S REC-3 уточняется списком
признаков (dogfood gate / procedural review / documentation-only) как
примером, не закрытым перечнем. §Implementation Tool Support — ложная строка
`classify_bump.py — computes input size metrics` УДАЛЯЕТСЯ (проза-контракт
§1.7: README уже корректен, правки не требует); `check_forward_port.py`
(косвенный индикатор) остаётся. Версия threshold.md 0.7.0-draft → 0.8.0-draft
(minor — замена нормативного критерия; changelog `fallback-mode`).

**D-B (SUBJ-002). Термин Simple-гейта.** Во всех живых потребителях «all
D1–D4 green» → **«Simple (per §Task Complexity Threshold)»** — делегирующий
указатель без ID измерений (sole-owner: только threshold.md определяет
predicate). Единый коммит, без переходного периода. Точки:
- `docs/spec/protocol-core/index.md` L118, L157; CA-2 row L111: «thresholds
  D1–D4 from `session-complexity-threshold.md`» → «complexity classification
  per `session-complexity-threshold.md`». Bump **0.13.0 → 0.13.1** (patch,
  терминологическая правка без структурных изменений).
- `docs/spec/project-reference/index.md` L32: «(complexity all-green)» →
  «(classified Simple per `protocol-core` §Service Agents)». Bump
  **0.5.1 → 0.5.2** (patch).
- `docs/guide/session-scenarios/index.md` L82: переписать фразу (заодно
  устраняется ломаный «Все порог классификации D1–D4 зелёные»), ре-пин
  spec_refs на protocol-core 0.13.1; версия вручную 0.1.0 → 0.1.1 (§7.8,
  revision-level правка). Регенерация манифеста.
- `draft/index.md` L133 Skip guard — тот же термин.
- `draft/session-task-brief-template.md` L74/L78/L88: economy skip и
  `ca3_skip_reason: simple` («simple = classified Simple per
  `session-complexity-threshold.md`»); wire-enum `simple` НЕ переименовывается
  (зафиксирован consensus L28/sess-fix-ca3-skipguard).
- `sessions/*`, `docs/archive/ru-legacy/` — history, не правятся.

**D-C (SUBJ-002/C). Формат в брифе.** Бинарный чеклист `[ ] D1…YES/NO`
удаляется (декоративен — 6+ реальных брифов проставляют класс в обход
чеклиста, HCD). Замена в `draft/session-task-brief-template.md`
§Task Complexity Assessment:

```markdown
### Task Complexity Assessment

**Classification:** [Simple | Moderate | Complex] — per `session-complexity-threshold.md` (C1–C3)

Rationale: [one phrase, e.g. "single-file prose fix" / "cross-spec audit" / "meta-procedure"]
```

**D-D (SUBJ-004). Остаточные риски приняты:** субъективность C1/C3 —
контроль OP-1 + §Calibration; новых machine-guard'ов нет (never-gating;
4/4). Мета-exemption abuse — признаковый список в §Meta-task Exemption;
машинная проверка — не строится (отклонено 4/4). Эмпирика sess-g-2
встроена как worked examples (не в BLG).

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 архитектура критерия | Agreed | C1–C3 rubric, 4/4 (HCD приняла при условиях worked examples + однострочный бриф) |
| SUBJ-002 термин + формат брифа | Agreed | «Simple (per §Task Complexity Threshold)»; Ops reservation: ID-free термин в спеке теряет быстрый парсинг для будущего code-Moderator — зафиксирована, BLG-кандидат к Moderator-сессии |
| SUBJ-003 цикличность D4 | Agreed | D4 удалена из измерений; C3 закрывает потребность; Calibration-корелат |
| SUBJ-004 манипулируемость | Agreed (accepted risk) | OP-1 + Calibration; meta-признаки списком; machine-guard отклонён 4/4 (never-gating) |
| SUBJ-005 скоуп/bump/premise-shift | Agreed | 7 путей, см. Changeset; newly-red=0; premise-shift none |

## Conflicts & Disagreements
- К1 (форма): HCD-дескрипторы D1/D3 отклонены (size proxy под новым именем,
  3:1); C1–C3 приняты 4/4 при условиях HCD.
- К2 (термин): Ops предлагал «All C1–C3 Simple» в спеке — ОТКЛОНЕНО 3:1 в
  пользу делегирующего указателя (sole-owner + устойчивость к ре-дизайнам);
  reservation Ops в таблице SUBJ-002.
- К3 (агрегация): «≥2 non-Simple → Complex» (HCD r1) отклонено 4/2-раунда —
  воспроизводит F5; no aggregation overrides 4/4.

## Reservations
- **Ops:** в спеке нет явных ID измерений — будущему code-Moderator
  (BLG-sess-fix-5 класс) потребуется читать threshold.md; приемлется,
  кандидат BLG при promotion verb-блоке.
- **R&S:** C2 должна держать forward-port в Moderate (обратим revert'ом) —
  учтено в финальной таблице.

## Material Questions (answered within rounds)
- C2 mixed add/delete edge — rationale-поле + OP-1 (HCD concern закрыт).
- Миграция старых `ca3_skip_reason: simple` — не нужна (skip уже совершён,
  trace существует; переопределение prospective).

## Changeset (после операторского approve, ОДИН атомарный коммит)

**Phase A — Документатор (docs/, манифест, CHANGELOGS):**
1. `docs/spec/protocol-core/index.md` — L111/L118/L157 (D-B), 0.13.0→0.13.1.
2. `docs/spec/project-reference/index.md` — L32 (D-B), 0.5.1→0.5.2.
3. `docs/guide/session-scenarios/index.md` — L82 rewrite + ре-пин spec_refs
   (protocol-core 0.13.1), 0.1.0→0.1.1.
4. CHANGELOGS (protocol-core, project-reference, session-scenarios,
   fallback-mode) + `docs-manifest.yaml` (gen_manifest).

**Phase B — implementation (вне Documenter):**
5. `draft/session-complexity-threshold.md` — rewrite §Dimensions (D-A текст),
   worked examples, §Fallback checklist, §Meta-task признаки, удалить ложную
   classify_bump-строку; 0.7.0-draft→0.8.0-draft.
6. `draft/session-task-brief-template.md` — L74/L78/L88 (D-B), чеклист →
   D-C формат.
7. `draft/index.md` — L133 (D-B); L126 кросс-ссылка верифицирована (остаётся).

**Верификация лендинга:** `tools/check_all.py` (advisory, silent-when-clean),
`gen_manifest.py` паритет, core-тесты (baseline: tests/archive/* + stale
test_collect_telemetry — red; newly-red=0), guide-stale=0.

## Action Items
- `scope: task` — исполнить Changeset после approve (оркестратор + Документатор).
- [ ] `scope: project · origin: sess-fix-complexity-criteria/operations-engineer · review: review-operations · subjects: SUBJ-002 · severity: low · summary: ID-free Simple predicate in spec costs fast parsing for the future code-Moderator (BLG-sess-fix-5 class) · impact: Moderator adapter must read threshold.md to resolve the predicate · hash: n/a`

## Downgraded Critical Findings
— None — (Arch r1 critical SUBJ-001 — дефект подтверждён, критичность не
оспаривалась; severity находки L32 остаётся high как в fix-list).

## Escalation References
— None —

## Footer
Backlog (active): BLG-sess-doc-2, BLG-sess-fix-4, BLG-sess-fix-5,
BLG-sess-fix-6, BLG-sess-fix-7 (без изменений; BLG-sess-doc-2 enforcement —
отдельный пункт). New candidates: ID-free predicate ↔ Moderator parsing
(reservation Ops). Gate log: не gate-сессия.
