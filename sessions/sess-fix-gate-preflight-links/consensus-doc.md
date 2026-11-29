# Consensus Document — sess-fix-gate-preflight-links

## Provenance (copied from task brief)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-4
- **pin:** n/a

## Decision
Закрыть BLG-sess-doc-4 (fix-list L29, high): блокирующая pre-flight проверка ссылок
движка перед открытием догфуд-gate-окна — новый standalone-инструмент
`tools/check_gate_preflight.py` (exit 0/1) + мандатное правило в
`arbiter-gate-rules.md` + интеграция в чеклист `rehearsal-plan.md` П.0/П.6.
Аудит (`check_all.py`) остаётся never-gating; `check_engine_sync.py` получает
v1-exempt в advisory link-pass (3:1); скоуп gate — только материализованный
pin-движок. Артефактные проверки брифов (два пина) — остаются BLG-sess-fix-4.

## Rationale
- **Конвергентно (4/4):** дом валидатора — отдельный инструмент. Флаг
  `--strict-links` в `check_engine_sync.py` ломает его опубликованный контракт
  «exit code always 0» (docstring L26–27) и контрактные тесты
  (`TestCheckEngineSyncAlwaysExit0`); high-правило в `check_all.py` прямо
  запрещено `documentation-rules` §7.9 («blocking pre-gate … belongs to the
  gate workflow, not to this audit») и никогда-гейтингу аудита.
- **Скоуп (SUBJ-002, 4/4):** только движок, потребленный арбитром — материал
  из pin-дерева (`--engine-dir`), без `draft/` working copy (шум уже-исправленного
  и pin-drift; R&S S-003). `draft/` ежедневно покрыт advisory `check_all.py`;
  правка draft/ внутри окна = invalid по правилу 4/7 арбитра. Две независимые
  заслона достаточны (R&S R2 подтвердил).
- **Точка обязательности (SUBJ-004, 4/4):** одна rule-строка в
  `arbiter-gate-rules.md` (sole-owner мандата; правка этого файла пин не двигает —
  rule 5 плана) + кросс-ссылка в П.0 (третья smoke-команда после sync-проверки,
  Ops OPS-007) и П.6. §7.9 НЕ меняется (формулировка уже корректна; Ops OPS-009:
  правка спеки потребовала бы Документатора без необходимости).
- **E (4/4):** сознательное дублирование regex (§7.9 = sole-owner паттерна,
  якорь в docstring каждого инструмента), НЕ общий модуль `engine_links.py`:
  Architect уступил (import из check_all = связность audit→gate), Ops (рефактор
  трогает 2 зелёных набора, 39 тестов), HCD A (прозрачность per-consumer;
  тесты — canary расхождения), R&S склонялся к B и уступил при 3:1.
- **Инвариант SKIPPED (SUBJ-002/003, 4/4):** отсутствующий движок = FAIL
  (SKIPPED-as-clean = обход: забытый gen_engine.sh даёт «зелёный» пропуск);
  v1-pinned движок = exempt, exit 0 (документированная политика §1.5/Q3,
  не операционная ошибка). Таблица исходов — в SUBJ-002 ниже.
- **premise-shift: none** (Ops проверил: gate-инструмента в v1 нет; изменения
  аддитивны; `v1-latest` тега в этом worktree нет — проверка по файловой структуре).

## Verdict table (contract нового инструмента)
| Выход | Условие | Exit |
|---|---|---|
| `preflight-links: OK` | pin-движок, все §7.9-формы резолвятся | 0 |
| `preflight-links: BROKEN <n> \| <file: token…> → fix: …` | найдены forbidden forms | 1 |
| `preflight-links: SKIPPED \| v1 exempt` | DIST-SOURCE tag ∈ `origin/*`, `v1-latest`, `v1-stable`, `v2-pre-dev` | 0 |
| `preflight-links: MISSING \| no engine dir — run gen_engine.sh first` | `--engine-dir` отсутствует/не каталог | 1 |

Вывод — однострочный human-verdict (стиль существующих инструментов), без JSON и
--verbose (4/4; `--json` — неполоманный follow-up для кода-Модератора). При BROKEN —
одна hint-строка ответа: починить в `draft/` → `gen_engine.sh` → перезапуск до OK
(HCD REC-3, ритуал против rubber-stamp).

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (дом валидатора, инвариант) | Agreed | standalone `check_gate_preflight.py`, exit 0/1; check_all/check_engine_sync контракты не тронуты |
| SUBJ-002 (скоуп + семантика провала) | Agreed | engine-only; verdict table; SKIPPED-v1=0, MISSING=1; brief-pins → BLG-sess-fix-4 (прецедент L28 C) |
| SUBJ-003 (DRY regex) | Agreed 3:1 | сознательное дублирование; §7.9 sole-owner паттерна; Architect→A, HCD→A, Ops→A, R&S→B (уступил) |
| SUBJ-004 (точка обязательности) | Agreed | одно правило в arbiter-gate-rules.md (текст HCD) + кросс-refs П.0/П.6; не gen_engine.sh (сборка ≠ gate) |
| SUBJ-005 (классификация/commit) | Agreed | mechanical+проза impl-файлов; docs/ манифест CHANGELOGS не тронуты; newly-red=0; premise-shift none |

## Conflicts & Disagreements
- **E/DRY (R&S-B vs 3-A):** Architect первоначально B, уступил A в раунде 2
  (audit→gate coupling); финал 3:1 A, R&S принял.
- **REC-1 v1-exempt в check_engine_sync.py (Architect-defer vs R&S/HCD/Ops-include):**
  1:3 — включено в changeset: Ops верифицировал newly-red=0 (ни один из 27 тестов
  не ассертит BROKEN на origin-pinned движке), HCD-005 — активная ложная
  сигнализация (BROKEN 2 на ab9ae1f) устраняется за ~8 строк; аргумент
  «ложный BROKEN подрывает доверие к ритуалу gate» перевесил атомарность.
- **JSON-вывод (Ops OQ1 vs HCD/Ops-финал):** отклонён до появления
  кода-Модератора (§1.5 fallback-only).

## Reservations
- **HCD:** `--json` — неполоманный follow-up при появлении кода-Модератора;
  зафиксировано как BLG-кандидат рядом с enforcement BLG.
- **Ops:** dist `build.sh` копирует `tools/` целиком — новый файл попадёт в
  core-копии; тесты dist не ассертят списки инструментов, remap generic-правилом
  перепишет пути; отдельных COMMAND_REWRITES не требуется.

## Accepted risks
- **Ритуальная обязательность:** в fallback нет механического принуждения
  запустить pre-flight (нет кода-Модератора, §1.5). Мандат = правило + чеклист.
  Зарегистрировать BLG: «механическое принуждение pre-flight перед gate-сессией»
  (scope: код-Модератор).

## Action Items
1. `tools/check_gate_preflight.py` (new, ~60 LOC): verdict table выше; regex-копия
   §7.9 с якорем в docstring; DIST-SOURCE tag-парсинг (тот же exempt-набор, что
   `check_all.py` L1716–1719); читает, никогда не пишет; never raises.
2. `tools/check_engine_sync.py`: v1-exempt в link-pass (DIST-SOURCE tag → print
   `engine-links: SKIPPED | v1 exempt`), exit-контракт (всегда 0) не тронут.
3. `arbiter-gate-rules.md`: новое правило (после текущих нумерованных): мандат
   pre-flight, команда, BROKEN → fix→re-gen→re-run до OK до открытия окна.
4. `rehearsal-plan.md`: П.0 — третья smoke-команда после sync-проверки (Ops
   OPS-007); П.6 — pre-flight перед открытием окна G; кросс-ссылка на правило
   арбитра (без дублирования текста).
5. `tools/README.md` — строка таблицы инструмента + правка двух абзацев
   («blocking pre-flight remains a separate concern (BLG-sess-doc-4)» → realized;
   ca3-skipguard/engine-links) — prose-sync §1.7.
6. `tests/test_gate_preflight.py` — матрица Ops (8 кейсов: clean/broked
   ../docs//draft//v1-exempt/draft-pinned-broken/missing/multi-count/clean-mixed),
   subprocess-стиль `test_check_engine_sync.py`; `tests/test_check_engine_sync.py`
   +1 кейс (origin-pinned → SKIPPED | v1 exempt, exit 0). newly-red=0 (baseline
   31F/892P @5a39498).
7. `backlog/project-backlog.md` — BLG-sess-doc-4 → resolved; BLG-кандидат
   (enforcement pre-flight кодом-Модератором + `--json` flag).
8. `dogfood-findings-fix-list.md` L29 — аннотация ИСПРАВЛЕНО; `WIP.md` — отметка.

## Escalation References
— None —

## Downgraded Critical Findings
— None —

## Trace
Phase 2: 4 Core-роли (independent reviews, `reviews/`) → Round 2 таргетное
разрешение (DRY / SKIPPED / scan-space / REC-1) → финальные голосования
(REC-1 1:3 include; DRY 3:1 duplicate) → консенсус 4/4 (HCD/R&S concerns →
resolved; Architect/Ops agree с reservations).
Baseline: pytest 31F/892P @5a39498; engine-sync BROKEN 2 (frozen v1) —
верифицировано Ops и R&S независимо.
