# Session Task Brief — sess-v3-d4-lock-contract

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-d4-lock-contract
brief_version: 3 (Clarification Round 1 merged 2026-12-04; answer Q1=A-wide — authoritative operator amendment)

### Session Goal

Определить контракт залипшего замка (`stale .lock`) для persistence-слоя кода-модератора: механизм детекции мёртвого владельца (process ID — идентификатор процесса), правило безопасного освобождения и момент его применения, — как запись в `docs/spec/execution-runtime/index.md` §Persistence Mechanics + согласованную строку в fallback-ритуале. Это AI-1 consensus `sess-v3-d4-mvp-scope` (reservation Architect + Reliability & Security, SUBJ-202); блокирует старт цикла ② (persistence F2).

### Focus Areas
- Модель блокировки: текущая запись — advisory `flock` (операционная система снимает его автоматически при гибели владеющего процесса). Возникает ли вообще «залипший замок» при истинном `flock`, или риск реальны только для модели PID-файла (файл с записанным PID, который никто не снимает)? Что контракт должен предписать.
- Детекция мёртвого владельца: по PID (проверить жив ли процесс с этим PID), по probe-запуску `flock` (попробовать взять неблокирующе), или по таймстампу. Что есть «залипший».
- Безопасное освобождение: кто владелец cleanup (модератор при старте, отдельная recovery-утилита, или оператор вручную), и в какой момент освобождение безопасно (не рассинхронизировать с живой сессией-владельцем; time-of-check/time-of-use гонка — TOCTOU: между проверкой и снятием замок мог перейти к другому).
- Согласованность с fallback-ритуалом: в fallback-режиме `.lock` не заводится (сессии ведёт оркестратор вручную); нужен ли там сторож и какой.
- Взаимодействие с crash-resume (цикл ②/③) и WAL pre/post-парами: контракт не должен конфликтовать с phase-checkpoint до extract/evaluate.

### Questionnaire per Role

**Architect:**
- Q1: Где проходит граница между «автономное снятие залипшего замка модератором» и «эскалация к оператору»?
- Q2: Не создаёт ли PID-детекция новой гонки (TOCTOU) или ложного снятия живого замка?

**Reliability & Security Specialist:**
- Q1: Каков отказоустойчивый путь, если PID переиспользован другим процессом (detected «живой» — но это чужой процесс)?
- Q2: Что происходит при недоступности/повреждении `.lock` — блокируем или продолжаем read-only?

**Human-Centric Designer:**
- Q1: Поймёт ли оператор, почему модератор отказывается стартовать («сессия заблокирована замком»), и что от него требуется?
- Q2: Сколько лишних шагов добавляет ручной путь освобождения в редком случае залипания?

### Output Limits
- Maximum findings per role: **5**
- Maximum recommendations per role: **3**
- Maximum open questions per role: **2**
- Total output: **~120 lines** — brevity encouraged.

### Expected Discussion Rounds
- **1 round** (Moderate) + targeted resolution if a `blocked-in-scope` appears.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `true` (Moderate per §Default Decision Rule)
- **enable_clarification_pass:** `true` (CA-3 grill: две операторские развилки — модель замка и автономность освобождения)
- **ca3_skipped:** `false`

### Task Complexity Assessment

**Classification:** Moderate — per `session-complexity-threshold.md` (C1–C3)

Rationale: кросс-артефактный контракт (execution-runtime spec + fallback-ритуал), 1–2 расходящихся перспективы (модель flock vs PID-файл; владение cleanup); обратимо (текст контракта).

### Extended Role List

- Core-only (Architect, Reliability & Security, Human-Centric Designer, + Operations Engineer как в precedents D4-scope). Analyzer подтвердит/расширит.

---

### Subject List
- `SUBJ-301`: модель блокировки — истинный `flock` vs PID-файл; определение «залипшего замка».
- `SUBJ-302`: механизм детекции мёртвого владельца (PID-liveness probe / flock probe / timestamp) и обработка переиспользованного PID.
- `SUBJ-303`: правило безопасного освобождения — владелец cleanup, момент, TOCTOU-защита, автономность vs эскалация.
- `SUBJ-304`: согласованность с fallback-ритуалом и crash-resume (WAL/phase-checkpoint).

### Additional Context / Constraints
- AI-1 из consensus `sess-v3-d4-mvp-scope` §Reservations/§Open Questions №1; subjects SUBJ-202.
- Текущая запись (`docs/spec/execution-runtime/index.md` §Persistence Mechanics): «A single-writer advisory lock (`flock` exclusive) on `.lock` covers the whole session; acquisition timeout is 30 seconds.» — контракт залипания отсутствует.
- Фолбэк-режим заморожен (AGENTS.md §1.5): изменения в `fallback/` — только по явному операторскому запросу и подтверждённому критическому дефекту; здесь достаточно согласованной строки в спецификации, `fallback/` не правим.
- Guarantee class: contract is `(PP)` procedural prose (check_all advisory, never gating, OP-3).
- Ролям: применять `docs/spec/documentation-rules/index.md` §6.1 для операторского вывода (русский, plain language, варианты с плюсами/минусами).

## Clarification Round 1 (answers, authoritative)

- Q1: расширить закрытый перечень escalation_reason новым значением ШИРОКОГО класса (не только спор замка: зависания, перегрузки, сбои ФС). Кандидатное имя `infrastructure-fault`, окончательное — подтверждение ролей + оператор.
