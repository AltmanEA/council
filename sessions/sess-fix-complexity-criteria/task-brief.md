# Session Task Brief — Fix-list L32: complexity criteria D1–D4 derived from line count (run 2, Q1 оператора; SUBJ-005)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **pin:** n/a (fix-design council, not a gate window)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L32: критерии сложности D1–D4
выведены из числа строк; оператор потребовал переделать сам критерий целиком
(`session-complexity-threshold.md`, Supplement v3 run 2: «complexity must not
derive from line count»); D2 (набор входных документов) неоднозначен →
ошибочная классификация ломает гейтинг analyzer/CA-3. Консилиум разрешает
неоднозначные вопросы (Ambiguities A–H ниже) и утверждает итоговый changeset
proposal (новый текст критерия + синхронизацию потребителей). Лендинг — через
операторское step-(5) approve, один атомарный коммит (docs-часть — Документатор).

## Background (verified at HEAD 1b5c1ba, 2026-11-29 — claim-vs-truth сверено оркестратором)

**Мандат оператора (authoritative, run 2 Q1 / Supplement v3):** «redesign the
criterion itself, complexity must not derive from line count» — то есть не
подкрутить пороги D2, а переделать критерий. D2 («Total line count of input
documents ≤50 / 51–200 / >200») — корневой дефект; вопрос HCD про набор
входных документов для D2 оператор НЕ ответил под-set'ом — он ответил
«переделай критерий», так что вопрос B ниже остаётся открытым для консилиума.

**Объект:** `draft/session-complexity-threshold.md` (84 стр., 0.7.0-draft,
changelog `fallback-mode`). Текущая модель: 4 размерных измерения
(D1 файлы, D2 строки, D3 директории, D4 роли) × 3 коридора + правило
«all-Simple→Simple; any-Moderate→Moderate; any-Complex ИЛИ 2+Moderate→Complex».

**Эмпирика sess-g-2 (gate-окно G, прогон на 4 реальных сессиях):**
- F1 (Arch, medium): D2 доминирует; раздувание брифа раздувает класс.
- F2 (R&S, high): классификатор манипулируем — fill-up/strip брифа.
- F3 (R&S, medium): meta-task exemption = abuse surface (всё объявить meta).
- F4 (HCD, low): пороги 50/200 без примеров, не сканируется ≤2 мин.
- F5 (Arch, low): правило «2+ Moderate → Complex» дало Complex для реально
  medium-задачи (branch-version-strategy).
Итог сессии: «classifier EXECUTABLE» (гейт выполнен), но D2 over-weights —
remediation отложена в этот fix-plan.

**Дополнительные дефекты, найденные оркестратором при верификации (2026-11-29):**
1. **Ложный prose-контракт инструмента:** §Implementation утверждает, что
   `tools/classify_bump.py` «computes input size metrics (files, lines, dirs)».
   Фактически classify_bump — diff→bump классификатор версии ОДНОГО документа
   (см. docstring и `tools/README.md`); files/lines/dirs не считает нигде.
   Мёртвая ссылка на несуществующую возможность (тот же класс, что
   `analyzer_enabled: auto`).
2. **Двоичный чеклист против три-категории** (SUBJ-005 run 2, medium):
   `## Task Complexity Assessment` в `draft/session-task-brief-template.md`
   L95–98 — четыре галочки YES/NO по Simple-порогам; Moderate/Complex в
   такой форме не выражаются (см. sess-g-2 task-brief: D2 просто оставлен
   `[ ] ... NO` — категория проставляется отдельно «Classification: Moderate»).
3. **Цикличность D4:** «Active role count (from task brief or analyzer
   estimate)» — класс нужен, чтобы решить, запускать ли analyzer, который
   этот count и оценивает.
4. **Термин «all D1–D4 green» замораживает binary-чеклистовую лексику в
   трёх живых документах:** `docs/spec/protocol-core/index.md` L118 и L157
   (Session economy / Pre-Phase 0), `docs/guide/session-scenarios/index.md`
   L82 (там же отдельный дефект: ломаная фраза «Все порог классификации
   D1–D4 зелёные»), `draft/index.md` L133 (Skip guard),
   `draft/session-task-brief-template.md` L74/L78/L88 (`ca3_skip_reason:
   simple = all D1–D4 green`). Любой ре-дизайн критерия обязан либо сохранить
   термин с новым определением, либо синхронно переписать все потребители.

**Живые потребители критерия (синхронизационная поверхность):**
- `draft/session-complexity-threshold.md` — сам критерий (rewrite).
- `draft/session-task-brief-template.md` — чеклист + Analyzer Settings +
  ca3_skip_reason semantics.
- `draft/index.md` — §Analyzer (L126 «see §Complexity Threshold»), §Clarification
  Pass Skip guard L133 («all D1–D4 green»).
- `docs/spec/protocol-core/index.md` — CA-2 row L111 («thresholds D1–D4 from
  session-complexity-threshold.md»), L118/L157 («all D1–D4 green»). SPEC →
  через Документатора, bump по classify_bump.
- `docs/guide/session-scenarios/index.md` — L82 (переписать + ре-пин spec_refs).
- `tools/check_all.py` ca3-skipguard — сознательно ОТВЯЗАН от D1–D4
  (presence-only, consensus L28 sess-fix-ca3-skipguard 4/4); проверка: не
 вносит ли пересчёт. Ожидается — не затронут (верифицировать).
- Архив (`docs/archive/ru-legacy/`) и `sessions/*` — history, не правится.

**Пересечения:** L33 (`analyzer_enabled: auto` — мёртвое значение) — соседний
пункт, НЕ сливать (прецедент L28-C: не сливаться с отдельными открытыми
пунктами); допустимо в proposal отметить связность. §Calibration threshold.md
(20–30 сессий) — судьба при ре-дизайне. `ca3_skip_reason: simple` enum —
wire-enum зафиксирован L28; переименование значения = premise-shift для
только что приземлённого ca3-skipguard → ожидается «значение остаётся,
определение уточняется».

**Прецеденты серии (обязаны соблюдаться):**
- never-gating; verify-and-signal; Maximum simplicity; sole-owner текста
  (threshold.md — единственный дом критерия; потребители — указатели/термины);
- dual-anchor не «голая ссылка» там, где текст работает (L27);
- advisory-инструменты не гейтят; операторский override всегда выше (OP-1);
- v1/master frozen (`premise-shift` — проверить; протокол-спека правится
  аддитивно, как в L16 protocol-core 0.13.0);
- claim-vs-truth перед консилиумом (BLG-sess-fix-3) —Background выше.

## Ambiguities (консилиум обязан разрешить)
- **A. Природа нового критерия.** (i) качественная rubric из нетрёхивных
  вопросов (оператор/анализатор отвечает текстово, без подсчёта строк);
  (ii) замена D1/D2/D3 на существенные измерения (например: характер
  изменений — prose/tools/specs; обратимость; число решений-развилок;
  число SUBJ-предметов — F1 sess-g-2 предлагал D5); (iii) гибрид: одна
  rubric-шкала с явными признаками. Мандат запрещает line count — что
  конкретно приходит на смену, и что остаётся от D1/D3 (file/dir-счёт —
  это тоже «size», не «line count»; формально не запрещён — решение).
- **B. Набор входных документов** для любого оставшегося размерного
  измерения: только бриф / движок+цели / фиксированный каталог (варианты
  Q1 run 2). Альтернатива: убрать размерные измерения целиком — тогда B
  отпадает.
- **C. Формулировка в брифе:** как чеклист выражает три категории (варианты:
  три состояния на измерение; одна строка «Classification: <класс> +
  short rationale»; keep binary как Simple-gate + поле класса). Синхронно:
  термин «all D1–D4 green» в 4 живых местах — что становится определением
  Simple (для session economy и ca3_skip_reason: simple).
- **D. Цикличность D4:** оставить count (источник = только бриф, не
  analyzer) / убрать как dimension (роли — вывод классификации, не вход) /
  иной разворот.
- **E. Правило решения:** что заменяет «2+ Moderate → Complex» (F5);
  веса/потолок/эскалация; как правило не воспроизводит доминирование
  одного измерения (F1).
- **F. Манипулируемость и abuse (F2/F3 sess-g-2):** что делается СЕЙЧАС
  (analyzer advisory + OP-1 override — достаточно?), что остаётся в
  Calibration/backlog. Never-gating ограничивает machine-guard варианты.
- **G. Скоуп синхронизации и bump:** точный список файлов; bump protocol-core
  (patch/minor — правка terminology + CA-2 row); ре-пин гайда; prose-контракт
  §Implementation (ложный classify_bump → удалить строку/инструмент?) и
  tools/README (не затронут ли?); premise-shift (v1: операционный
  protocol-core содержит «all D1–D4 green»? проверить; если да — v1 НЕ
  трогается, но зафиксировать).
- **H. §Calibration:** остаётся/перерабатывается; empirical-данные sess-g-2
  — встроить как обоснование новых признаков?

## Focus Areas
- Новый критерий: минимальный, нечисловой по строкам, разрешающий B–E, с
  черновым текстом в proposal (консилиум производит конкретную формулировку,
  не направление).
- Единообразие термина Simple-гейта («all D1–D4 green» → новое sole-owner
  определение) во всех 4 живых местах.
- newly-red=0; bump-уровни; состав атомарного коммита (phase A Документатор /
  phase B implementation); premise-shift.

## Questionnaire per Role

**Architect:**
- Q1: A/B/D/E — какая архитектура критерия замещает D1–D4 без циклов и без
  доминирования одного измерения?
- Q2: sole-owner границы — что знают потребители (спека/гайд/шаблон) о новом
  критерии, а что остаётся в threshold.md?

**Reliability & Security Specialist:**
- Q1: F2/F3 манипулируемость — остаточный риск после ре-дизайна; что
  достаточно записать, что отправить в Calibration/BLG (never-gating).
- Q2: D4 цикличность и ca3_skip_reason enum — где могут сломаться потребители
  (ca3-skipguard, шаблоны брифов) при смене формулировок?

**Human-Centric Designer:**
- Q1: C — форма чеклиста в брифе (≤2 мин вручную, F4); как оператор за 30
  секунд определяет класс без подсчётов?
- Q2: рубрика — достаточно ли примеров-эталонов (worked examples из реальных
  сессий)?

**Operations Engineer:**
- Q1: G — полный список файлов синхронизации, bump-уровни, состав коммита,
  newly-red baseline; ложный prose-контракт classify_bump — адрес.
- Q2: premise-shift — протокол v1/master; трогается ли ca3-skipguard
  (`tools/check_all.py`) и должно ли трогаться.

## Subject List
- `SUBJ-001`: Новая архитектура критерия сложности (A, B, E).
- `SUBJ-002`: Формулировка Simple-гейта и три-категорийный чеклист брифа; термин «all D1–D4 green» (C).
- `SUBJ-003`: Цикличность D4 и роль анализатора (D).
- `SUBJ-004`: Манипулируемость / meta-abuse / Calibration (F, H).
- `SUBJ-005`: Скоуп синхронизации, bump, prose-контракты (ложный classify_bump), premise-shift, состав коммита (G).

## Output Limits
- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role — shorter is acceptable; brevity encouraged.

## Expected Discussion Rounds
- 1 round (ожидаемо; при конфликте равных — targeted resolution).

## Additional Context / Constraints
- Движок: `.engine/ab9ae1f/index.md` (v0.6.1, fallback, оператор как Moderator).
  Режим lightweight: без analyzer/CA-3 (прецедент серии #4–#6; `ca3_skip_reason:
  operator`).
- Ожидаемый артефакт консилиума: КОНКРЕТНЫЙ текст нового §критерия
  (замена таблицы D1–D4 и/или rubric) + строки правок потребителей — в
  consensus-doc; лендинг только после операторского approve.
- `docs/**`, манифест, `CHANGELOGS/` — правит только Документатор после
  approve; `draft/`, шаблоны — implementation-объект обсуждения (Mode A:
  draft — объект, не регламент; редактится вне активной сессии).
- Не сливать с L33 (`analyzer_enabled: auto`) и BLG-sess-fix-4.
- v1/master не трогать; верифицировать наличие/отсутствие термина в v1.
- Файлы для чтения: `dogfood-findings-fix-list.md` (L32, соседи L31/L33),
  `draft/session-complexity-threshold.md` (весь),
  `draft/session-task-brief-template.md` (L60–113), `draft/index.md`
  (L100–145), `docs/spec/protocol-core/index.md` (L105–120, L150–160),
  `docs/guide/session-scenarios/index.md` (L70–95),
  `sessions/sess-g-2/consensus-doc.md` (эмпирика),
  `sessions/sess-doc-council-conduct-audit/consensus-doc.md` (Q1 Supplement),
  `tools/README.md` (строки classify_bump/ca3-skipguard),
  `backlog/project-backlog.md` (BLG-sess-doc-2, BLG-sess-fix-4, BLG-sess-fix-5).
