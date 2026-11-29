# Consensus Document — sess-fix-doctrine-duplication

## Provenance (copied from task brief)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-7
- **pin:** n/a

## Decision
Закрыть BLG-sess-doc-7 (fix-list L30): доктрина Документатора канонизируется в
существующих границах спецификаций — единый дом принципов + operating loop =
`documenter-service/index.md`; единственный канон для каждого элемента, остальные
файлы несут binding-краткость + pointer'ы (без цитирования тела — drift-free) и
dual-anchor в SKILL.md по прецеденту L27. Механический anti-drift детект НЕ
строится — регистрация BLG-кандидата.

## Rationale
- **SUBJ-001 (severity) — medium (4/4,Arch/Ops приняли):** «~1200 дословных копий»
  ложноположительно (literal-пересечение 0–1 строка); реальны ~104 парафразных
  вхождения одного ядра. Active conflict отсутствует; impact при эксплуатации —
  «confusing-but-not-dangerous» (R&S). Latent-стоимость per-edit реальна (Arch/Ops),
  но ярлык medium её не отменяет; спор свёлся к срочности, не существу.
- **SUBJ-002 (канон-дома) — 4/4 после отказа Architect'а от слойного сплита:**
  единый дом принципов + operating loop + approve-грамматики + single-commit +
  never-gating = `documenter-service` (§Principles + §Operating model — текст уже
  там; миграция в rules §5 нарушила бы §2.7 tier-4 и создала новый divergence
  surface). Sole-writer = binding declaration в AGENTS.md §2 (router-level by
  design, видимо всем агентам) + pointer. Archive-discipline канон =
  `documentation-rules` §2.6. Approve-grammar operational detail = dual-anchor
  SKILL.md (L27, non-negotiable). documentation-rules §5.1–§5.2 сохраняют
  процедурные нормы workflow (это правила, не пересказ доктрины).
- **SUBJ-003 (SKILL) — 4/4 с раунда 1:** dual-anchor сохраняется; якоря
  `tests/test_card_contract.py::TestAnchorStep5Approve` (18 проверок, 70 green) не
  нарушаются; сокращается только лонг-форма цикла/введений принципов.
- **SUBJ-006 (anti-drift) — 4/4 против детекта в этой сессии** (Arch/HCD сняли
  proposal после раунда 2): literal ≥40ch детект не видит парафразы (= дефект и
  есть); semantic-cluster = AI judgment под видом детерминизма (нарушение контракта
  check_all.py, прецедент честности tools-inventory = deterministic signal).
  Действующие гарантии: §7.7 name-citation + prose-sync norm (§1.7) + commit-audit
  revert + консилиумный review. Формулировка будущего proxy (bold-name цитата +
  >N≥20 строк не-цитатной прозы в ≥2 non-canon файлах) — только BLG-регистрация.
- **SUBJ-007 — 4/4:** semantic changeset, один атомарный коммит, два write-контура
  (Фаза A Documenter → Фаза B прямые implementation-правки; abort обеих при провале).

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 severity | Agreed | medium (уточнённая находка: парафразы, не копии) |
| SUBJ-002 канон-дома | Agreed | doc-service = дом принципов+цикла; AGENTS §2 = sole-writer binding; rules §2.6 = archive; SKILL = dual-anchor approve-ops |
| SUBJ-003 SKILL предел | Agreed | dual-anchor L27; якорные тесты зелёные; лонг-форма → pointer |
| SUBJ-004 AGENTS §2 | Agreed | recall+pointer (прецедент §1.7/L26) + binding sentence + WIP-exemption |
| SUBJ-005 rules слой | Agreed | §5 процедурные нормы остаются; доктринальные тела → name-citation+pointer |
| SUBJ-006 anti-drift | Agreed | детект НЕ строится; BLG-кандидат с письменным proxy-спеком |
| SUBJ-007 техники | Agreed | bumps: doc-service minor 2.1.0→2.2.0; rules minor 0.11.0→0.12.0; SKILL 3.0.1→3.0.2; AGENTS 3.4.2→3.4.3; re-pin 2 гайдов; newly-red=0; premise-shift: none |

## Conflicts & Disagreements
- **SUBJ-001 (Arch/Ops high vs HCD/R&S medium):** разрешён раундом 2 — Arch и Ops
  приняли medium (аргумент: severity = impact при эксплуатации; silent-routing был
  critical из-за catastrophic impact, здесь — неопасный дрейф формулировок).
- **SUBJ-002 (Arch слойный сплит vs единый doc-service):** Architect снял сплит —
  R&S: миграция работающего канона создала бы новый divergence surface; §2.7 tier-4.
- **SUBJ-006 (Arch/HCD advisory vs R&S/Ops нет):** Arch/HCD сняли — Ops:
  детерминистская реализация нечестна (FP-фактори), компромисс только BLG.
- **SUBJ-007 rules patch-vs-minor:** R&S согласил minor при фактическом удалении
  операционного текста >10 строк (§2.2/§5.1/§5.2 пересказ-тело сокращается) —
  принято minor.

## Reservations
- **R&S:** medium-ярлык фиксирует латентность; при первом проявленном дрейфе —
  апгрейд через advisory-канал без пересмотра решения.
- **HCD:** BLG-кандидат anti-drift оценить после строительства code-Модератора
  (там появляется реальный потребитель механического сигнала).
- **Arch:** pointer-деградация обязана быть без цитирования тела (иначе дрейф
  вернётся через цитаты).

## Open Questions
— None —

## Action Items (утверждённый changeset proposal — на step-(5) approve)
1. `docs/spec/documenter-service/index.md` 2.1.0→2.2.0: явная sole-owner-декларация
   §Principles/§Operating model как единственного дома принципов, цикла,
   approve-грамматики, single-commit, never-gating (без переносов текста — он там
   уже каноничен).
2. `docs/spec/documentation-rules/index.md` 0.11.0→0.12.0: §2.2/§2.6/§5.1/§5.2 —
   доктринальные пересказы → canonical-name цитаты (§7.7) + pointer на дома;
   процедурные нормы workflow сохраняются; archive-discipline остаётся здесь.
3. `.agents/skills/documentation/SKILL.md` 3.0.1→3.0.2: dual-anchor сохранён
   (step-(5) секция, 8-лейбловый skeleton, approve-grammatика, silent-when-clean,
   archive-awareness, single-commit — все test-якоря); лонг-форма цикла/введений
   принципов → guard-preface + pointer.
4. `AGENTS.md` 3.4.2→3.4.3: §2 = binding sentence (sole-writer + step-(5) обязателен,
   WIP-exemption) + recall-строка имён принципов (§7.7-форма) + pointer'ы; удалить
   пересказанные тела цикла/принципов.
5. Гайды (Фаза A, тот же changeset): re-pin `operator-workflow` (docsvc@2.2.0,
   rules@0.12.0), `troubleshooting` (rules@0.12.0); changelog'и; регенерация манифеста.
6. BLG-регистрация `BLG-sess-fix-7`: doctrine anti-drift proxy (спецификация в
   reservation Arch + формулировка Ops N≥20), оценка после code-Модератора.
7. Верификация: `tests/test_card_contract.py` 70 green; newly-red=0 (baseline
   сверить stash-проверкой); `check_all.py` high=0; premise-shift: none (v1 frozen).
8. Лендинг: один атомарный коммит `[fix-list L30]`; Фаза A (Documenter: спеки/гайды/
   changelog/манифест) → Фаза B (AGENTS.md, SKILL.md); провал любой — abort всех.

## References
- task-brief + 4 round-1 reviews + 4 round-2 reviews в `sessions/sess-fix-doctrine-duplication/`
- прецеденты: L27 approval-card canon (dual-anchor), L26 recall+pointer, §2.7 tier-4, §7.5, §7.7
- `dogfood-findings-fix-list.md` L30 (BLG-sess-doc-7)

## Action Items
- [ ] `scope: project · origin: sess-fix-doctrine-duplication/operations-engineer · review: review-ops · subjects: SUBJ-006 · severity: low · summary: No mechanical doctrine anti-drift proxy; pointers can re-grow duplicate bodies · impact: pointer-деградация может обрасти пересказами · hash: sha256:6ded458522327134e7873495123caf3d8d328d8bb2b37424f50cc73d8ad84734`
