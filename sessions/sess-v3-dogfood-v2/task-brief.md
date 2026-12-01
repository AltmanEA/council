# Session Task Brief — sess-v3-dogfood-v2

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@3f1fa67
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-dogfood-v2
- **backlog_id:** BLG-sess-v3--4

### Session Goal

Провести реальную dogfood-сессию консилиума на движке v3-draft (Mode B) с
валидацией Selector (слот V2 evidence-лидера BLG-sess-v3--4): normal load,
≥2 вызова Selector Layer 2 с честной телеметрией; плюс первый боёвой прогон
Starter Ritual (R3) и wal-vs-guard (REC-4). Тема обсуждения: **R4 — фиксация
fallback cost baseline при закрытии сессии** (duration, touchpoints, replays;
non-gating observability, AI-8 консенсуса `sess-v3-opening-consilium`).
Итог — consensus-doc + evidence-запись после сессии; правки `draft/` — только
отдельным утверждённым коммитом.

### Focus Areas
- Что именно фиксируется при закрытии сессии: duration, operator touchpoints, replay events — определения полей, источник each value (наблюдаемое vs вычисляемое vs честный N/A)
- Где живёт контракт: `draft/index.md` (§Session workspace convention / §Phase 5) vs `session-consolidation-prompt.md` (скелет закрытия) — single-owner правило, синхронная правка
- Формат записи: где лежит baseline (footer consensus-doc? отдельный файл? wal.jsonl?), формат строк, минимальная механика
- Границы: non-gating observability (никогда не блокирует), Maximum simplicity, не плодит BLG, не создаёт новых ролей/сервисов

### Questionnaire per Role

**Architect:**
- Q1: Какой carrier — единственный владелец текста контракта R4 (index.md vs consolidation-скелет), и как избежать расщепления формулировок между ними (прецедент: Durable write contract правится одним коммитом с индексом)?
- Q2: Где должна жить сама запись baseline (footer consensus-doc / отдельный артефакт / wal.jsonl) так, чтобы формат оставался plain-text без schema creep?

**Reliability & Security Specialist:**
- Q1: Какие failure modes у cost baseline (тихий дрейф к гейтингу, gaming метрик,fabricated цифры)? Как контракт должен их предотвращать формулировками (non-gating оговорка, honesty framing)?
- Q2: Как обеспечить, чтобы каждое число записи было наблюдаемым либо честным N/A (прецедент hash-fabrication guard, SEL-V1 инцидент)?

**Human-Centric Designer:**
- Q1: Прочитает ли оператор baseline за один проход при закрытии? Какова минимальная операторская стоимость (touchpoints) генерации записи?
- Q2: Какой формат (одна строка, таблица, footer) остаётся полезным через месяцы, когда baseline пойдёт в gate-решения?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Medium/meta task: **1 round** (до 2 при необходимости, оператор закрывает при конвергенции)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** false
  - Причина: meta-задача (улучшение протокола: контракт фиксации стоимости
    сессии) → Meta-task Exemption (`session-complexity-threshold.md`).
- **enable_clarification_pass:** false
- **ca3_skipped:** true
- **ca3_skip_reason:** meta (economy skip — meta-task exemption)

### Task Complexity Assessment

**Classification:** Moderate — Rationale: meta-procedure, single contract,
но выбор carrier/format трогает два файла движка и conventions закрытия сессии.

### Extended Role List

— None — (Core-only roster: meta-task exemption, analyzer off)

---

### Subject List
- `SUBJ-001`: Поля baseline — состав (duration, touchpoints, replays), определения, источник каждого значения (наблюдаемое/вычисляемое/честный N/A)
- `SUBJ-002`: Размещение контракта — единственный владелец текста (draft/index.md vs session-consolidation-prompt.md), синхронизационное правило
- `SUBJ-003`: Носитель и формат записи — где живёт baseline, формат строк, plain-text без schema creep
- `SUBJ-004`: Границы — non-gating оговорка, Maximum simplicity, BLG-экономия, наследование AI-8 (consensus sess-v3-opening-consilium)

### Additional Context / Constraints
- Регламент сессии — `.engine/3f1fa67/index.md` (Mode B dogfood); `draft/` — объект обсуждения, не регламент; правки `draft/` запрещены до конца сессии (arbiter rule 4 → invalid).
- AI-8 (consensus `sess-v3-opening-consilium`): «Record per-session fallback cost baseline at close (duration, touchpoints, replays), non-gating», scope: task, subjects SUBJ-001.
- Прецеденты честности: hash-fabrication guard (инцидент SEL-V1-001, BLG-sess-v3--4); `ok` = «no anomaly detected», не «verified» (Starter Ritual honesty framing).
- Прецедент синхронности формулировок: §Durable write contract + §Starter Ritual — единственный текст механики, правка одним коммитом (индекс ↔ скелет).
- Selector: ≥2 вызова Layer 2 (SEL-V2-001 до Phase 1, SEL-V2-002 до Phase 5), только оркестратор; бюджеты ≤8K токенов/≤40 файлов; телеметрия честная.
- Роль Operations Engineer НЕ активируется (analyzer off; meta-task).
