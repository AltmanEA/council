# Consensus Document — sess-v3-seldoc-plan-check

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-seldoc-plan-check · brief v2 (CA-3 merged) · discussion rounds: 1
- **roster:** Core-only — Architect · Reliability & Security Specialist · Human-Centric Designer (analyzer: extended_roles [])

## Decision

План разработки задачи «Selector & Documenter code implementation» **принят с
обязательными изменениями** (условно, status: conditional — 3 reservations,
blocks нет). До открытия первого implementation-цикла план в `WIP.md`
перестраивается согласно консенсусу ниже.

### Изменённый план (результат консенсуса)

1. **Contract inventory — РАЗДЕЛИТЬ (оператор Q4, консенсус 3/3):**
   - [ ] 1a. Selector contract inventory — guarantees matrix
     `docs/spec/selector/index.md` + правила 8–9 `.opencode/agents/selector.md`
     + wrapper-контракт `.agents/skills/selector/` → implementation backlog;
     раздельная приёмка оператором.
   - [ ] 1b. Documenter audit inventory — audit contract
     `docs/spec/documenter-service/index.md` + `impl-guide.md` → implementation
     backlog; раздельная приёмка.
2. **[ ] Selector code** — Layer 2 default / Layer 1 opt-out, telemetry counters;
   в acceptance criteria: observable-output проверка гарантий; классы
   enforceability (`[MACHINE ENFORCED]` / `[PROSE POLICY]` /
   `[LLM SELF-MONITORED]`) фиксируются явно; prose-контракт
   `tools/README.md` синхронизируется в том же коммите (AGENTS.md §1.7).
3. **[ ] Selector verification tooling** (`tools/`): специфицировать содержание
   (оператор Q2 — отдельный verifier-этап НУЖЕН):
   - hash replay — sha256 пересчитывается повторным чтением файла и сверяется
     с audit-записью;
   - citation drill — открыть путь:строку из вывода Selector, подтвердить
     совпадение фрагмента;
   - counter assertion — счётчики сверяются с фактическими операциями запуска;
   - ОБА гарантийных пути: adapter (`[ME]`) и fallback (`[PP]`/`[LS]`) —
     отдельные тест-сценарии;
   - тест fail-closed: manifest повреждён/отсутствует → `gap_type:
     manifest_missing`, не partial results;
   - приёмка: конкретные числа (assertions passed, классы гарантий), не
     «код работает».
   Verifier gate — обязательный шаг BEFORE интеграции (консенсус 3/3,
   неявный паттерн всех ролей).
4. **[ ] Documenter code** — audit engine по контракту; расширение
   `tools/check_all.py` ограничить НОВЫМИ проверками (существующая battery
   аудитов не переопределяется, ложные findings при первой сборке — дефект).
5. **[ ] Shared format library** — без изменений: consumer-gated, НЕ сейчас
   (consensus sess-selector-documenter-implementation-strategy). Architect:
   при старте п.2 не закладывать неявных зависимостей от primitives библиотеки.
6. **[ ] Integration** — переключение ССЫЛОК обёрток в `.agents/skills/` и
   `.opencode/agents/` на код-реализацию (оператор Q3); `fallback/` не
   модифицируется (§1.5, frozen); префиксный чеклист: все ссылки переключены
   атомарно, `fallback/` untouched; пост-переключения — dogfood test-run как
   контрольная точка до закрытия пункта (HCD).

**Сквозной элемент (оператор Q5, консенсус 3/3):** после КАЖДОГО
implementation-цикла — **краткий отчёт приёмки** (4–6 строк): что изменено ·
гарантии по классам ME/PP/LS · статус тестов · вердикт принят/отклонён.
Оператор решает без чтения кода.

## Subjects with outcomes

| Субъект | Исход |
|---|---|
| SUBJ-1 (план WIP) | условно согласован — с изменениями 1a/1b, verifier gate, отчёт приёмки, контрольная точка п.6 |
| SUBJ-2 (спеки-источники) | согласован — coverage инвентаря полон при разделении; fail-closed кейс добавлен |
| SUBJ-3 (wrapper-контракты) | условно согласован — prose↔код синхронизация и bridge-верификация вынесены в критерии приёмки |

## Task Findings

- [critical→high] Нет bridge-верификации «код ↔ prose контракт» для гарантий в
  fallback-контексте (RSS; обоснование: fabricated `manifest_sha256` без
  детерминированной контрольной точки; скорректировано раундом 1 до
  observable-output verification) · SUBJ-3
- [high] Verifier-этап без критериев «повторное чтение → сверка фрагмента»
  (RSS, согласовано с Q2 оператора) · SUBJ-2
- [high] Единый Contract inventory против операторского Q4 (все 3 роли) · SUBJ-1
- [high] Нет артефакта приёмки цикла против операторского Q5 (все 3 роли) · SUBJ-1
- [high] Верификация не разделяет гарантийные пути adapter `[ME]` / fallback
  `[PP]`/`[LS]` — ложное чувство безопасности при одном пути (Architect + RSS
  convergence) · SUBJ-3
- [high] Пропуск fail-closed теста manifest_missing; риск «ошибка восприятия
  полноты» оператором (RSS + HCD) · SUBJ-2
- [medium] П.4 check_all.py без ограничения масштаба — риск ложных findings
  (Architect, HCD) · SUBJ-2
- [medium] Неявные зависимости п.2 от primitives format library при
  consumer-gated п.5 (Architect) · SUBJ-2
- [medium] Phantom compliance counters — advisory observation (Q1 оператора
  DISMISS: не блокер, не обязанность плана) · SUBJ-3

## Project-Wide Findings

— нет отметок ролей (каптур без отметок `Project-Wide:`)

## Reservations (recorded, non-blocking)

- RSS: phantom-compliance риск счётчиков сохраняется как наблюдение
  (снят оператором из обязательных предметов, Q1 DISMISS).
- Architect: формат отчёта приёмки не канонизирован — детализируется при
  первом цикле.
- HCD: порядок приёмки 1a/1b (последовательно vs независимо) — выбор
  оператора при старте.

## Open Questions (non-material)

- Verifier общий для Selector и Documenter или раздельные? (Architect)
- Выборка citation drill при большом выводе (500 facts) — весь или
  репрезентативный; поведение при расхождении? (RSS)
- Verifier вне council-сессий (non-session invocation) — в скоупе? (RSS)

## Action Items

- scope: task — Переписать план задачи в `WIP.md` по «Изменённому плану» выше
  (оркестратор, implementation file вне Documenter).
- scope: task — Пункты 1a/1b, 2, 3, 4, 6 запускаются отдельными циклами через
  `skill("implementation")`; перед каждым — приёмка краткого отчёта
  предыдущего.
- scope: task — Формат краткого отчёта приёмки зафиксировать при первом
  implementation-цикле (консенсусный шаблон 4–6 строк).

## Critical findings downgraded (transparency)

- Ни одна critical-находка не понижена за отсутствие обоснования; одна
  (bridge-верификация, RSS) скорректирована по существу в раунде 1
  (формулировка «детерминированная» → «observable-output»).
- Architect r2 [low] «wrapper-файлы не обнаружены» — снята фактчеком
  оркестратора (файлы существуют).

---
Backlog: active BLG-sess-sel-2, BLG-sess-sel-3, BLG-sess-swi-3, BLG-sess-fix-1/2/5/6/7, BLG-sess-v3--2/3/4 (tracked D1/D4/D5) · resolved since previous session: — none.
