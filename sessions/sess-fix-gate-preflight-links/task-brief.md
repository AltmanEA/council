# Session Task Brief — Fix-list L29: no automated pre-flight link validation for dogfood gate (BLG-sess-doc-4, high)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-4
- **pin:** n/a (fix-design council, not a gate window)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L29 (BLG-sess-doc-4, high, F1 run 2,
APPROVE оператора): нет автоматической pre-flight проверки ссылок для догфуд-gate —
класс битых ссылок срабатывал трижды, чинился вручную grep'ом. Консилиум разрешает
неоднозначные вопросы (Ambiguities A–E ниже) и утверждает итоговый changeset
proposal. Лендинг — через операторское step-(5) approve, один атомарный коммит.

## Background (verified at HEAD 5a39498, 2026-11-29 — claim-vs-truth сверено оркестратором)

Advisory-слой уже доставлен фиксом #3 (`sess-fix-engine-links`, 4/4 agree, CA-3 5/5):
1. **`tools/check_all.py`** — группа `engine-links` (`check_engine_links` L1724 +
   `_engine_link_source_spaces` L1674): forbidden-form regex
   `` `(?:\.\./docs/|draft/)…\.md` `` (documentation-rules §7.9) по `draft/` +
   draft-pinned `.engine/<dir>/`; frozen v1 (tag=origin/…, v1-latest/v1-stable/
   v2-pre-dev) exempt. Warning severity (block-хук грепает severity=high → high
   загейтил бы — никогда high в advisory).
2. **`tools/check_engine_sync.py`** — второй проход `check_engine_links` (L236,
   regex-копия `_ENGINE_LINK_RE` L198 — **уже дублирование с check_all**) +
   `_SPEC_REF_RE` (resolvability `docs/spec/…` от корня) + `_BARE_LINK_RE`
   (engine-сиблинг). Вывод строкой `engine-links: OK|BROKEN n|…|SKIPPED …`;
   **exit code всегда 0** (never-gating).
3. Граница зафиксирована дважды: `documentation-rules` §7.9 — «blocking pre-gate
   validation, if ever built, **belongs to the gate workflow, not to this audit**»;
   `tools/README.md` — «The blocking pre-Phase-1 pre-flight remains a separate
   concern (BLG-sess-doc-4)».
4. **Решение оператора run 2 Q2=A** (авторитетно): «rewrite + base-URI + **pre-flight**»
   — направление задано; конкретика — предмет этого консилиума.

Дефект сейчас: перед gate-окном (репетиционным R или настоящим G, `rehearsal-plan.md`
П.0/П.6) нет **обязательной** машинной проверки ссылок движка; оператор/агент
полагается на advisory-строку, которую можно проигнорировать, и на ручной grep.
Арбитра (код) нет (§1.5), все окна — fallback-ритуал, где «обязательность» = запись
в чеклисте/правиле + инструмент, дающий вердикт.

Актуальный сигнал: `check_engine_sync.py --engine-dir .engine/ab9ae1f` → BROKEN 2
(обе — `../docs/…` в **frozen v1**-движке; check_all exempt, но строгий pre-gate
должен явно определить, трогает ли он v1-pinned дерево — оно не редактируемо).

**Пересечения:** `arbiter-gate-rules.md` L10–12 (вход gate-окна: два пина; статусы;
правка этого файла находками R допускается до freeze G и **не** двигает пин);
`rehearsal-plan.md` П.0 (smoke start-чеклист уже вызывает check_engine_sync);
BLG-sess-fix-4 (`brief-header-sanity`, открыт/нереализован) — потенциальный сосед
по «проверке брифа», прецедент L28 C: не сливаться с нереализованным.

**Прецеденты серии (обязаны соблюдаться):**
- never-gating **аудита**: `check_all.py` остаётся advisory (потолок medium/warning);
  блокировка — только вне аудита, в gate-workflow (это и есть Q2-A решение).
- verify-and-signal; Maximum simplicity; sole-owner текста (не дублировать
  detection-логику в третий раз без нужды); v1/master frozen
  (`premise-shift: none` ожидается — gate-инструмент в v1 отсутствует).
- Облегчённый протокол (4 Core роли, 1 раунд, без analyzer/CA-3) — прецедент #4–#6.

## Ambiguities (консилиум обязан разрешить)
- **A. Дом валидатора.** (i) новый инструмент `tools/check_gate_preflight.py`;
  (ii) флаг `--strict-links` в `check_engine_sync.py` (exit 1 при BROKEN — ломает ли
  «exit всегда 0» контракт инструмента?); (iii) high-severity правило в `check_all.py`
  (конфликт с never-gating аудита и §7.9 — почему нет); (iv) иная компоновка.
- **B. Что проверяется на gate.** Только ссылки движка §7.9 (draft-pinned движок +
  `draft/`), или также артефакты окна (два пина в шапках брифов — сейчас это
  правило арбитра 2, словесное)? Граница с BLG-sess-fix-4 (бриф-хедер) — прецедент
  L28 C: не сливаться.
- **C. Точка исполнения/обязательности.** Где живёт «обязательность»: чеклист
  `rehearsal-plan.md` (П.0/П.6), правило в `arbiter-gate-rules.md` (например:
  BROKEN pre-flight ⇒ окно не открывается / gate FAIL), `gen_engine.sh` (сборка
  падает при битых ссылках draft-движка?), или только инструмент + устная практика?
  (Ограничение: правки `arbiter-gate-rules.md`/`rehearsal-plan.md` — до freeze G,
  пин не двигают, rule 5 плана.)
- **D. Семантика провала.** Exit-коды и вывод; объём скоупа (v1-pinned деревья —
  exempt, как в check_all? draft-pinned materialized + working copy?); поведение при
  отсутствующем движке (SKIPPED vs FAIL); что делает оператор при BROKEN на gate.
- **E. DRY detection-логики.** Regex уже продублирован в двух файлах; третий
  потребитель. Общий модуль/хелпер vs осознанное дублирование (sole-owner vs
  связность инструментов; кто владеет тестами).

## Focus Areas
- Точная формулировка инварианта pre-flight: «gate-окно не открывается, пока строгая
  проверка ссылок pin-движка не OK» — где она sole-owner.
- Разрешение A–E с явным голосованием по каждой.
- newly-red=0 (baseline: известные красные dist/install-hooks — сверить с
  фактическим прогоном оркестратора), bump-уровни (docs/ не трогаем, если §7.9
  формулировка уже покрывает), prose-контракты (`tools/README.md` §1.7).
- premise-shift: v1 не трогать, верифицировать отсутствие gate-инструмента в v1.

## Questionnaire per Role

**Architect:**
- Q1: Дом валидатора (A) и границы ответственности инструментов (pre-flight vs
  audit vs sync-check); где sole-owner инварианта gate-обязательности (C)?
- Q2: DRY (E) — общий хелпер vs дубль; как не создать четвёртого владельца
  detection-логики?

**Reliability & Security Specialist:**
- Q1: Какие обходы остаются (пропуск запуска pre-flight; BROKEN-игнор; stale
  materialized движок vs working copy)? Достаточен ли ритуал с вердиктом-строкой?
- Q2: Скоуп (B/D): v1-exempt корректен? Что если пин-движок не материализован?

**Human-Centric Designer:**
- Q1: Минимальная когнитивная стоимость pre-flight для оператора gate-окна
  (одна команда/строка вердикта vs чек-лист)? Где читать «что делать при BROKEN»?
- Q2: Формулировки в `rehearsal-plan.md`/`arbiter-gate-rules.md` — понятны ли без
  чтения кода?

**Operations Engineer:**
- Q1: Точный список файлов changeset; exit-коды; интеграция в smoke-чеклист П.0;
  newly-red baseline; bump-уровни; prose-контракт `tools/README.md`.
- Q2: dist/hook-затронутость; premise-shift: v1 frozen подтверждён?

## Subject List
- `SUBJ-001`: Дом валидатора и инвариант gate-pre-flight (A, C).
- `SUBJ-002`: Скоуп проверок на gate + семантика провала/exit (B, D).
- `SUBJ-003`: DRY detection-логики / владение regex и тестами (E).
- `SUBJ-004`: Точка обязательности (rehearsal-plan / arbiter-gate-rules / gen_engine.sh).
- `SUBJ-005`: Классификация mechanical/semantic, состав атомарного коммита, prose-sync §1.7, newly-red=0, premise-shift.

## Output Limits
- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role — shorter is acceptable; brevity encouraged.

## Expected Discussion Rounds
- 1 round (ожидаемо; при конфликте равных — targeted resolution).

## Additional Context / Constraints
- Движок: `.engine/ab9ae1f/index.md` (v0.6.1, fallback, оператор как Moderator).
  Режим lightweight: без analyzer/CA-3 (прецедент серии #4–#6).
- v1/master не трогать; `premise-shift: none` ожидается (gate-инструмента в v1 нет),
  роль обязана верифицировать.
- Never-gating **аудита** неизменен: `check_all.py` не получает high/blocking-правил;
  блокировка допускается только как gate-workflow-инструмент вне аудита
  (documentation-rules §7.9).
- Maximum simplicity; sole-owner; не сливать с нереализованным BLG-sess-fix-4.
- Правки `docs/**`, манифеста, `CHANGELOGS/` — только через Документатора после
  операторского approve; сессия производит только proposal. Правки
  `arbiter-gate-rules.md`/`rehearsal-plan.md` — implementation files, вне draft/
  (пин не двигают).
- Файлы для чтения: `dogfood-findings-fix-list.md` (L29, L18, L28),
  `backlog/project-backlog.md` (BLG-sess-doc-4, BLG-sess-fix-4),
  `tools/check_engine_sync.py` (весь), `tools/check_all.py` (L1660–1751,
  `_finding`/rule-group каркас, диспатч ~L1965–2020), `tools/README.md`
  (строки engine-links/ca3-skipguard), `rehearsal-plan.md` (П.0, П.6, правила 5–7),
  `arbiter-gate-rules.md` (весь), `docs/spec/documentation-rules/index.md` §7.9
  (L175–185), `tools/gen_engine.sh` (как материализуется движок, DIST-SOURCE).
