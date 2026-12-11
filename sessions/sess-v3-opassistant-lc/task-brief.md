# Session Task Brief — sess-v3-opassistant-lc

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-opassistant-lc

### Session Goal

Расширить согласованный в `sess-v3-operator-assistant` (4/4 agree, 2026-12-03)
набор функций Операторского Ассистента: оператор хочет, чтобы Ассистент **вёл
жизненный цикл разработки самого Консилиума** — запускал dogfood-окна, готовил
gate-окна, менял версии, собирал дистрибутив и подобное. Определить: какие из
этих операций Ассистент может исполнять автономно, какие — с операторской точкой
(утверждение до/после), какие — запрещены ему вовсе; как это совместить с
правилами других владельцев (arbiter-gate-rules, rehearsal-plan, AGENTS.md §1.8,
Write Rule) и с negative-contract предыдущего консенсуса («не подменяет
Moderator/CA-2/CA-3»); и является ли такое расширение «подменой code-Moderator»
(risks: light-Moderator, размывание operator-полномочий).

### Предмет обсуждения (формулировка оператора)

> Мне нужно, чтобы он мог следить за жизненным циклом разработки самого
> консилиума — запускать догфуд, гейты, менять версии, создавать дистрибутив
> и подобное. Если есть сложности в добавлении этих навыков — запусти повторный
> консилиум.

### Subjects (канонический список)

- `SUBJ-101` — **Dogfood-окна (Mode B)**: цепочка «materialize `gen_engine.sh
  <draft-pin> --path draft/` → `check_engine_sync.py --ref <pin>` → подготовка
  kickoff'ов 3–5 сессий на едином пине → контроль отсутствия правок `draft/`
  внутри окна (arbiter rules 3/4) → сбор статусов completed/aborted/invalid».
  Что из этого Ассистент делает сам, что — только как кандидат-действия для
  оркестратора/оператора?
- `SUBJ-102` — **Gate-окна и арбитр**: открытие окна (pre-flight ссылок
  `check_gate_preflight.py → OK` — ритуальный мандат правила 8), подготовка
  арбитр-сессии (locked Core, два пина, без Extended), BUT: вердикт
  `GATE VERDICT: PASS|FAIL` — полномочие арбитра-сессии, утверждение —
  оператора. Где граница: Ассистент = подготовка/проверки/счётчики сессий окна,
  НЕ вынесение вердикта и не утверждение?
- `SUBJ-103` — **Freeze-теги и пины**: AGENTS.md §1.8 запрещает «движение
  тегов/пинов» внутри активной сессии; тег `draft-freeze-<N>` ставится между
  окнами. Кто создаёт freeze-тег: Ассистент по операторскому «go» (одноразовая
  команда с подтверждением) или только оператор руками? Прецедент записи:
  `rehearsal-plan.md` П.6 — тег исполнен как пункт чеклиста сессии-агента
  (`git tag -a draft-freeze-1 9662fb7`, «исполнено 2026-11-29»).
- `SUBJ-104` — **Версии документов**: конвейер `classify_bump.py → bump_version.py
  → gen_manifest.py` против Write Rule: все записи в `docs/` и манифест — только
  Documentation Worker после approve. Ассистент может: классифицировать bump
  (read-only замеры), готовить changeset-提案, но писать — через Worker.
  Согласовано ли это с «вести версии»?
- `SUBJ-105` — **Дистрибутив**: `dist/build.sh`, `install.sh`, `update.sh`,
  `test-dry-run.sh` (implementation-артефакты, вне Documenter). Автономная
  сборка `out/` — допустима? Публикация/установка в `../council/` (operational
  workspace) — отдельная категория риска (change operational = только switch-over
  процедура 7 шагов)?
- `SUBJ-106` — **Граница code-Moderator / light-Moderator**: предыдущий
  negative-contract запрещал Ассистенту агрегацию статусов ролей, Phase 4/5,
  EscalationRecord. Жизненный цикл (окна, счётчики completed, freeze, сборки) —
  это оркестрация-обёртка lifecycle ИЛИ уже «Moderator заранее»? Как зафиксировать
  границу, чтобы будущий code-Moderator (D4) наследовал эти функции без переделки?
- `SUBJ-107` — **Операторские точки в lifecycle**: минимальный набор мест, где
  оператор обязан сказать «да» (открытие окна? freeze-тег? вердикт? switch-over?
  публикация dist?), и форма этих точек (approve-грамматика AGENTS.md §2,
  Instant operator approval). Риск: либо операторский bottleneck на каждом шаге,
  либо автономия, размывающая operator-полномочия.

### Verified Facts (фактчекинг оркестратора, 2026-12-03)

1. **Consensus-база.** `sess-v3-operator-assistant` (2026-12-03, 4/4 agree,
   commit 9962238): Ассистент = связка skill+subagent, preparer-не-writer;
   v1 = pre-flight guard-chain + brief-prep + §6.1-инъекция + preparer учёта +
   anti-injection + negative-contract (no role-status aggregation, no Phase 4/5
   Extension, no EscalationRecord, no CA-2/CA-3 substitution). В WIP зарегистрирована
   задача «Operator Assistant v1 implementation» (depends-on: none).
2. **Gate-правила.** `arbiter-gate-rules.md` (owner: оператор): арбитр имеет
   «полномочия — только вердикт, не правки»; правило 3 — единый пин окна, смена
   sha ⇒ FAIL+перезапуск; правило 5 — ≥3 completed; правило 8 — pre-flight ссылок
   ритуальный, кодового принуждения нет. Вердикт утверждает оператор.
3. **Freeze-теги.** §1.8: запрет движения тегов/пинов ВНУТРИ активной сессии;
   freeze-тег ставится МЕЖДУ окнами (draft lifecycle). Практика: `rehearsal-plan.md`
   П.6 — `git tag -a draft-freeze-1 ...` исполнен как пункт чеклиста, помечен
   выполненным. Текущие теги: `draft-freeze-1`, `draft-rehearsal-1/2`, 8 engine-шинов,
   `v2-latest`, `v2-stable`, `v3-pre-dev`.
4. **Версии.** `docs/` + манифест — sole-writer Documentation Worker (§2 Write
   Rule, approve step-5 обязательен). Инструменты: `classify_bump.py` (spec
   classification; guides → skipped-guide), `bump_version.py`, `gen_manifest.py`
   (sole manifest writer). Все три — инструменты Worker-контракта, не независимые
   писатели.
5. **Dist.** `dist/` = implementation-артефакты: `build.sh`, `install.sh`,
   `update.sh`, `test-dry-run.sh`, `remap_host_paths.py`, `stubs/`, `out/`,
   README/RUNBOOK. Сборка в `out/` — локальная операция. Установка в
   operational workspace `../council/` — вне текущих прав dev-workspace;
   switch-over — только 7-шаговая процедура (`switch-over-procedure.md`).
6. **Moderator.** code-Moderator не построен (AGENTS.md §1.5, frozen fallback);
   D4 — consumer-gated DEFER с трипвайром (≤2 council-цикла от
   sess-v3-opening-consilium; цикл sess-v3-debt-* → эта сессия — соображать
   трипвайр оператору). Запрет: не воссоздавать `documenter_service/`,
   Maximum simplicity.
7. **Ритуалы.** Стартовый ритуал (движок v3-draft) — контракт оркестратора:
   alias-проверка → резолв пина → sha-сверка → purpose → proceed; отказ =
   stop-and-escalate. Dogfood-сессии: правка `draft/` от Фазы 1 до consensus-doc ⇒
   `invalid` (arbiter rule 4); gate-окна при этом FAIL и перезапуск (rule 3).

### Focus Areas

- Трёхуровневая матрица автономности по каждому SUBJ-101…107: `автономно` /
  `по операторскому «go» (одноразовое подтверждение)` / `запрещено (только
  оператор/Worker/арбитр)` — с обоснованием уровня.
- Совместимость с negative-contract: не превращается ли «lifecycle-ассистент»
  в light-Moderator; что записать в контракт, чтобы D4 унаследовал функции чисто.
- Операторские точки: минимизировать число «да» без размывания полномочий
  (вердикт арбитра, утверждение freeze, switch-over, публикация dist).
- Стоимость/риск: что ломается при ошибке Ассистента (сгоревшее gate-окно =
  3–5 потерянных сессий; неверный freeze-тег = обесцененный пин) — нужен ли
  dry-run/двухшаговый протокол для необратимых операций (git tag, dist out).
- Судьба WIP-задачи v1: расширение объёма v1 или отдельная v2-фаза элемента.

### Questionnaire per Role

**Architect:**
- Q1: SUBJ-101/102/106 — как разместить lifecycle-функции в связке skill+subagent
  (контракт оркестратора в SKILL.md vs subagent-логика) и не создать второй центр
  управления наряду с оркестратором сессий?
- Q2: SUBJ-106/107 — где провести конституционную границу «lifecycle-ассистент ↔
  code-Moderator», чтобы D4 не потребовал переделки контракта?
- Q3: SUBJ-103 — freeze-теги: какой уровень матрицы и какая форма подтверждения?

**Reliability & Security Specialist:**
- Q1: SUBJ-102/103 — необратимые/дорогие операции (тег, открытие окна, FAIL
  перезапуск): двухшаговый протокол (propose → оператор → execute) vs dry-run;
  что обязательно должно проходить через операторскую точку?
- Q2: SUBJ-103/105 — риск компрометации: неверный freeze-пін (обесценивает окно),
  установка dist в `../council/` (operational) из dev-workspace. Какие операции
  запретить абсолютным правилом контракта?
- Q3: SUBJ-101 — контроль «draft не правился» как guard: кто его держит, как
  обнаруживается ложный «ок» (сгоревшее окно vs ложный FAIL)?

**Human-Centric Designer:**
- Q1: SUBJ-107 — сколько операторских «да» в типичном dogfood-окне после
  расширения? Нарисуйте поток: что Ассистент приносит готовым, что оператор
  решает, что вообще не видит.
- Q2: SUBJ-102 — восприятие вердиктов: если Ассистент готовит таблицу статусов
  окна для арбитра, не подменяет ли он арбитр-сессию в глазах оператора
  (доверие к «сводке от Ассистента»)?
- Q3: SUBJ-104/105 — формы операторских точек: одна сводная строка-чеклист на
  окно (как pre-flight) vs отдельные approve на каждый шаг.

**Operations Engineer:**
- Q1: SUBJ-101/105 — рентабельность: сколько ручных шагов цикла (окно, freeze,
  dist-сборка) экономит Ассистент сегодня; что из «и подобного» (periodic
  `check_forward_port.py` аудит? генерация отчётов окна?) стоит включить, а что
  over-engineering.
- Q2: SUBJ-103/106 — трипвайр D4 (code-Moderator): если Ассистент возьмёт
  lifecycle, не закроет ли это consumer-gated DEFER «заодно»? Как зафиксировать
  разделение: lifecycle-обёртка сейчас ≠ Moderator-ядро?
- Q3: SUBJ-104 — версии: пакетный режим (Ассистент собирает changeset-пакет для
  Worker-сессии раз в окно) vs ad-hoc — что надёжнее для single-commit invariant?

### Output Limits
- Maximum findings per role: **[5–7]**
- Maximum recommendations per role: **[3–5]**
- Maximum open questions per role: **[2–3]**
- Total output: **[~150 lines]**

### Expected Discussion Rounds
- Moderate → **1 round** (до 2 по решению оператора).

### Analyzer Settings

- **analyzer_enabled:** true
- **enable_clarification_pass:** false

### Task Complexity Assessment

**Classification:** Moderate

Rationale: расширение согласованного консенсуса, затрагивающее 4 носителя-владельца
(arbiter-gate-rules, rehearsal-plan/§1.8, Write Rule, dist/), без правки frozen
`fallback/` и без кода; решения — матрица автономности + граница Moderator.

### Extended Role List (from analyzer or manual)

- **Operations Engineer** — экономическая сторона lifecycle-автоматизации,
  трипвайр D4, пакетные режимы версий (см. review-analyzer.md).
