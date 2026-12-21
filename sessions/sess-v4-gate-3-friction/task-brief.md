# Session Task Brief — sess-v4-gate-3-friction

PRE-FLIGHT · sess-v4-gate-3-friction · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope
(orchestrator ritual, 2026-12-21: engine .engine/draft-freeze-4 re-materialized from pin, check_engine_sync --ref draft-freeze-4 OK (1759b5ba) · engine index.md present · check_gate_preflight --engine-dir .engine/draft-freeze-4 OK · draft-guard kickoff b31ab46abe45685d · draft/ clean)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v4@1759b5ba
- **engine:** draft@1759b5ba
- **arbiter:** v3.0.0@3b7ea06
- **pin:** draft-freeze-4
- **draft-guard-kickoff-hash:** b31ab46abe45685d
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Составить **реестр трения окна G** (цикл v4, пин `draft-freeze-4`) — систематический перечень мест, где регламент и хелперы заставили оркестратора импровизировать, вручную повторять действие или рискули ошибкой в двух проведённых сессиях окна (`sessions/sess-v4-gate-1-docsep/`, `sessions/sess-v4-gate-2-dogfood/` — артефакты как данные: брифы, consensus-doc'ы, wal.jsonl). Цель — передать арбитру и пачке правок `draft/` после gate completeness-проверку: реестры находок 1–15 исчерпывают трение или есть потери? Отдельно верифицировать процедуры самого окна (`arbiter-gate-rules.md`, `rehearsal-plan.md` — implementation-файлы, данные для сверки) на предмет мест, где текст правила разошёлся с фактической практикой двух сессий. БЕЗ правок `draft/` (заморожен) и без правок implementation-файлов (находки — в реестр).

### Focus Areas
- [F1] **Импровизации оркестратора по живому следу WAL/артефактов**: имена переходов WAL (`phase2-dispatch` и т.п. — ни в одном тексте регламента), форма cost-baseline footer (`phase2_wall=…` против контрактной `duration=…`), ручная подстановка значений COPY-ME в оба брифа. Какие из них уже нашли место в реестрах 1–15, какие остались только в практике (невнесённое трение = главная цель сессии)?
- [F2] **Ручные повторения и error-prone шаги**: пересчёт guard-хэша отдельной python-строкой с импортом `tools/check_all.py` (делался 4 раза, владелец команды — только устная практика окна); запуск `check_gate_preflight.py` без `--engine-dir` дал `MISSING` на старте этой сессии (интерфейс не описан в checklist `rehearsal-plan.md` П.0 — кто владелец точной строки команды?); запись WAL-пар через printf. Что должно стать именуемой командой/хелпером, чтобы novice не наступил?
- [F3] **Сверка правил окна с практикой**: `arbiter-gate-rules.md` (правила 2/3/5/7/9) и `rehearsal-plan.md` — по двум завершённым сессиям: где текст предписывает одно, практика окна сделала другое (пример-кандидат: состав квоты ≥3 Mode B после коррекции оркестратора; PURPOSE-строка репетиционного окна не нужна в G; D5-замер как горизонталь D5 регламента)? Расхождения — в реестр.
- [F4] **Completeness против дублирования**: реестры 1–9 (сессия 1) и 10–15 (сессия 2) — нет ли потери: трение, пережитое в сессиях, но не ставшее находкой? И наоборот — находки, не подтверждённые практикой (не стоит ли их понизить)? Итог: финальная сводка трения для арбитра одним списком.

### Questionnaire per Role

**Architect:**
- Q1: По F1/F4: достаточно ли структуры «реестры в consensus-doc'ах + досье арбитру» как носителя трения, или класс «устная практика окна» (команды, формы) требует именованного артефакта-носителя в регламенте (и кто владелец)?
- Q2: По F3: правила окна (`arbiter-gate-rules.md`, `rehearsal-plan.md` — implementation-слой) vs практика двух сессий: где нормативные тексты рассинхронизированы с тем, что окно реально делало? Какие расхождения обязан увидеть арбитр при вердикте?

**Reliability & Security Specialist:**
- Q1: По F2: ручные error-prone шаги (guard-хэш, preflight-интерфейс, printf-WAL) — failure mode novice-оркестратора: какая ошибка пройдёт незамеченной сквозь существующие предикаты (check_engine_sync, brief-header, wal-vs-guard)? Какие нужны механические ловушки (tools-контур)?
- Q2: По F3/F4: spoofability и полнота: D5-замер и «0 просьб» — самоотчёт без внешнего свидетеля; guard-хэш на finish пересчитывается тем же оркестратором, что и на kickoff — остаточный риск доверия к отчёту окна. Что честно закрыть предикатом, что оставить честной оговоркой арбитру?

**Human-Centric Designer:**
- Q1: По F1/F2: где novice-оркестратор, идущий только по хелперам и checklist, гарантированно споткнётся (порядок действий, точные строки команд, смысл полей)? Одна строка-пример где закрывает падение?
- Q2: По F4: что из трения двух сессий осталось НЕзадокументированным, потому что «как-то получилось» (импровизация, ставшая невидимой)? Восстановите по артефактам не менее 3 таких мест или обоснуйте, что реестры 1–15 полны.

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Medium task: **1 round**

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false` (meta-task exemption — dogfood gate-сессия по регламенту, `session-complexity-threshold.md` §Meta-task Exemption; ролей не меняем)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — dogfood gate-сессия (meta-task exemption, `session-complexity-threshold.md` §Meta-task Exemption; прецедент сессий окон v3 и сессий 1–2 v4).

### Task Complexity Assessment

**Classification:** Moderate — 1 раунд обсуждения. Rationale: систематизация живого опыта двух сессий окна против текстов регламента, без изменений.

### Extended Role List
(пусто — base set Core)

---

### Subject List
- `SUBJ-001`: практики импровизации окна (WAL-имена, cost-baseline, COPY-ME подстановки) против реестров 1–15
- `SUBJ-002`: ручные error-prone шаги окна (guard-хэш, preflight-интерфейс, WAL-запись) — кандидат в именуемые команды
- `SUBJ-003`: `arbiter-gate-rules.md` / `rehearsal-plan.md` (implementation-слой, данные) против практики двух сессий
- `SUBJ-004`: completeness-сводка трения для арбитра (реестры 1–15 + внесённое/потерянное)

### Additional Context / Constraints
- Черновик заморожен на пине `draft-freeze-4 @ 1759b5ba327db6ce84bb3c0ac5f4d6f1ecc8aeb0`; правки `draft/` запрещены до конца окна (правила 3/4 `arbiter-gate-rules.md`); находки — в реестр пачки после gate (прецедент решения оператора сессий 1–2).
- implementation-файлы (`arbiter-gate-rules.md`, `rehearsal-plan.md`) — только данные для сверки; их правки — вне рамок сессии, находки в реестр.
- Живой материал (данные): `sessions/sess-v4-gate-1-docsep/` и `sessions/sess-v4-gate-2-dogfood/` (брифы, consensus-doc'ы с реестрами 1–9 и 10–15, wal.jsonl).
- Движок сессии: `.engine/draft-freeze-4/`. Это сессия 3 из 3 gate-окна G цикла v4 (единый пин; квота ≥3 закрывается этой сессией).
- Режим: оркестратор — резервный модератор; вердикт засчитывания — за арбитром (`arbiter-gate-rules.md` правило 9).
