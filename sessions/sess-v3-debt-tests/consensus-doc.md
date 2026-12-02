# Consensus Document

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-tests
- **brief_version:** 1

## Decision

Консенсус по трём развилкам ремонта тестового набора (`WIP.md` → Debt cleanup task #1).
Фиксты — implementation files (`tests/`, `dist/`; AGENTS.md §1.6), исполняются напрямую
после operator approve, не через Documentation Worker.

**D-A — production-дефект, чинить `dist/install.sh`.** Удалить `.council/fallback/index.md`
из verify-required списка AC-5 (line ~554) и убрать/актуализировать post-install строку
(line ~588), ссылающуюся на retired `.council/fallback/index.md`. Итоговый required-list:
`.council/tools/check_all.py`, `.council/update.sh`, `AGENTS.md`,
`.council/docs/spec/documentation-rules/index.md`. Фикстуру `_make_minimal_dist()`
синхронизировать с фактическим dist-составом (создавать файлы под оставшиеся 4 требования).
`dist/build.sh` НЕ трогать (`copy_core "fallback"` корректно пропускает отсутствующий
каталог через `if [[ -e ]]`). Вариант «заменить на draft/index.md» отклонён: `draft/` —
dev-workspace концепция (§1.8), отсутствует у операционных хостов. Derive-from-core-manifest
отклонён для этого цикла (Maximum simplicity; circular self-validation surface), — кандидат
будущего улучшения.

**D-B — split-assertion + rule-scope, независимость от debt task #4.**
`test_full_scan_baseline_unchanged` разделяется на два честных стража:
(i) остаётся глобальный baseline `high == []` (awareness-уровень, без vacuous-риска —
high-класс по-прежнему блокирует), и (ii) новый scoped-страж `--rule link-integrity` с
`blocking == []` (реальный страж link-integrity; подтверждено: scoped-прогон живого corpus
= 0 находок, rc 0). Паттерн консистентен с остальными тестами файла (все уже передают
`--rule link-integrity`; line 173 была единственным исключением). Отклонены: bare
`high==[]` на full-scan (BLG-sess-sel-1 vacuous-guard), negative-filter по имени правила
(maintainability hazard), а также зависимость acceptance task #1 от операторского решения
task #4. Task #4 (wal-vs-guard exemption) — параллельная noise-редукция full-audit, не
гейтит task #1.

**D-C — инфраструктурный фикс + архивные check_drift-тесты выводятся из исполнения.**
Общее: исправить infra-пути (`WORKTREE` → dirname×3, `TOOLS_DIR`/модуль →
`tools/archive/` + sys.path, `FIXTURES_DIR`) до чистой коллекции без rc=2. Далее
операторский выбор носителя сигнала ретайрмента (см. Open Questions Q1):
**вариант S (skip, 3/4 ролей)** — `@unittest.skip("retired: check_drift.py → tools/archive/
(ADR-014, Spec+Guide migration 2026-11-27); phase4 fixtures lost")` на behavioral-assertions
+ module-level RETIREMENT NOTE; **вариант X (delete, Ops)** — удалить
`tests/archive/test_check_drift*.py` (fixtures не существует ни в одном пути, consumer
нулевой post-ADR-014; обратимо revert'ом). Оба удовлетворяют acceptance критерию WIP.
Реконструкция fixtures из git-истории единогласно отклонена (Maximum simplicity).

**SUBJ-001 (без развилки, механика):** `tearDown` → `shutil.rmtree(self.tmp[0], ...)` в
обоих классах-фикстурах (`test_install_hooks.py` lines ~114/166, ~118/171) — устраняет
17 однотипных TypeError-крашей.

## Rationale
- **D-A:** носитель истины dist-контракта — собранный артефакт (`dist/out/*/core-manifest.txt`,
  `build.sh`), а не проза README/RUNBOOK (её текст отстал от Spec+Guide-миграции 2026-11-27):
  fallback-пути в манифесте отсутствуют → запись в install.sh никогда не была выполнима из
  собранного dist этого workspace = phantom requirement / false gate. Фикстура вторична:
  она обязана эмулировать реальный состав (Architect, Ops — эмпирически через build-выход;
  HCD скорректировала позицию после core-manifest-доказательств).
- **D-B:** страж, привязанный к молчанию чужих правил, — кросс-правило coupling (Architect);
  ослабление без скоупа = registered-not-enforced (R&S, прецедент BLG-sess-sel-1);
  честный скоуп + совпадающий assert = честный сигнал (HCD финальная). Эмпирика:
  `check_all.py --rule link-integrity` → rc 0 / 0 находок; group mapping
  `{"link-integrity": {"docs-manifest-link","code-docs-links"}}` исключает wal-vs-guard by design.
- **D-C:** rc=2 маскировал весь сигнал; после infra-фикса behavioral-фейлы retired-логики
  визуализировались бы как регрессии (35 красных строк — тревога solo-operator, BLG-sess-v3--1);
  skip с причиной = «intentional, вот почему» (HCD/R&S/Architect); delete — простейший
  эквивалент при нулевом consumer (Ops, ADR-014).

## Subjects with outcomes
- SUBJ-001 (test_install_hooks tearDown) — agreed: механический фикс `self.tmp[0]`.
- SUBJ-002 (install.sh AC-5 phantom requirement + фикстура) — agreed: D-A production-fix.
- SUBJ-003 (link-integrity full-scan) — agreed: D-B split-assertion + rule-scope.
- SUBJ-004 (archive check_drift 35 фейлов) — conditionally agreed: infra-фикс общ,
  носитель ретайрмент-сигнала — операторский выбор Q1.

## Role reservations
- R&S (SUBJ-003): acceptance task #1 не должна регрессировать глобальный high-страж при
  введении scoped-стража; negative-filter допустим только как emergency triage.
- Architect (SUBJ-003): exclusion-фильтр, если появится, — только time-boxed с комментарием
  и ссылкой на WIP task #4.
- Ops (SUBJ-004): фиксирует альтернативу delete как реверсивную; при выборе S — согласен с
  skip-аннотациями.
- HCD (SUBJ-004): любой выбранный носитель обязан нести человекочитаемую причину ретайрмента
  (RETIREMENT NOTE / skip-reason).

## Open Questions
- **Q1 (операторский выбор, D-C):** носитель ретайрмента архивных check_drift-тестов —
  **S** `@unittest.skip` + RETIREMENT NOTE (3/4 ролей) или **X** удаление файлов (Ops)?
- Q2 (низкий приоритет, не блокер): синхронизировать ли прозу `dist/README.md` /
  `RUNBOOK.md` (внешне ссылаются на устанавливаемый `.council/fallback/`) с фактическим
  dist-составом — в том жеChangeset или отдельной правкой?
- Q3 (будущее, записано как кандидат): конвенция `--rule`-скоупа на тест-класс +
  возможный derive required-list из core-manifest — вне объёма task #1.

## Action items
1. [scope: task] Механика: `self.tmp[0]` в tearDown обоих классов `tests/test_install_hooks.py`.
2. [scope: task] `dist/install.sh`: удалить `.council/fallback/index.md` из AC-5 required +
   актуализировать line ~588; `tests/test_collect_telemetry.py::_make_minimal_dist()` —
   эмулировать фактический состав dist под оставшиеся требования.
3. [scope: task] `tests/test_link_integrity.py`: split-assertion (глобальный `high==[]`
   awareness + scoped `--rule link-integrity` blocking==[] страж) в
   `test_full_scan_baseline_unchanged` (+ новый тест).
4. [scope: task] `tests/archive/test_check_drift*.py`: infra-пути (WORKTREE×3,
   tools/archive sys.path, FIXTURES_DIR) + носитель по операторскому Q1 (S|X).
5. [scope: task] Прогнать acceptance: `pytest tests/ --ignore=tests/archive` → 0 failed;
   `pytest tests/archive/` → чистая коллекция, без rc=2/импорт-крашей; обновить WIP task #1.
6. ~~[scope: project] Конвенция «тест-класс объявляет audit-скоуп через `--rule`»~~ —
   DISMISSED оператором (`DISMISS: 6`, 2026-12-02); не переносится в backlog, остаётся
   informational-записью Open Questions Q3.
7. [scope: task] По Q2 — синхронизация dist-прозы (README/RUNBOOK), если оператор выберет
   исполнение в этом changeset.

## Backlog footer
Активные BLG, упомянутые в сессии: BLG-sess-v3--5 (open), BLG-sess-v3--6 (open, closure
convention), BLG-sess-sel-2/sel-3/swi-3 (open, links discharged). Resolved с прошлой
сессии: —. Кросс-сессийных находок из этой сессии: 1 mark received, 0 retained —
вердикт оператора `DISMISS: 6` (2026-12-02): AI-6 (конвенция `--rule`-скоупа тест-класса)
не переносится в backlog, остаётся только записью Open Questions Q3 этой сессии
(informational).

## Critical findings downgraded
(нет — все critical-находки имели валидные обоснования: SUBJ-002 phantom gate у Architect
и R&S подтверждён core-manifest/build.sh evidence)
