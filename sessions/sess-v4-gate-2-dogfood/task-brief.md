# Session Task Brief — sess-v4-gate-2-dogfood

PRE-FLIGHT · sess-v4-gate-2-dogfood · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope
(orchestrator ritual, 2026-12-21: engine .engine/draft-freeze-4 materialized earlier, re-verified check_engine_sync --ref draft-freeze-4 OK (1759b5ba) · engine index.md present · check_gate_preflight OK (сессия того же gate-окна, окно уже открыто pre-flight'ом окна) · draft-guard kickoff b31ab46abe45685d · draft/ clean)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v4@1759b5ba
- **engine:** draft@1759b5ba
- **arbiter:** v3.0.0@3b7ea06
- **pin:** draft-freeze-4
- **draft-guard-kickoff-hash:** b31ab46abe45685d
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Догфуд-прогон вспомогательных файлов черновика v4 (`session-task-brief-template.md`, `session-consolidation-prompt.md`, `session-complexity-threshold.md`, `koda-execution-mode.md`) на живом материале: сверить тексты хелперов с фактическим опытом сессии 1 этого же окна (`sessions/sess-v4-gate-1-docsep/` — бриф, отзывы, consensus-doc, wal.jsonl как данные) и с движком `index.md`; найти места, где хелпер расходится с основным текстом или предписывает действие, неотменимое/неисполнимое на пине (прецедент-подсказка из сессии 1: COPY-ME блок шаблона несёт значения v3-цикла `draft@9662fb7`/`v0.6.1@3d29792`/`MODE: dev-moderator`), — БЕЗ правок `draft/` (заморожен).

### Focus Areas
- [F1] `session-task-brief-template.md`: COPY-ME блок (значения-примеры цикла v3 — догфуд v4-сессии вынужден вручную править канонический блок, что есть form-gap риск ADJUDICATION-1 против запрета «не печатать вручную»); поля `arbiter: n/a (reason)`, `pin:` — однозначность заполнения для не-gate сессий; строка `operator-language-rule` — полнота.
- [F2] `session-consolidation-prompt.md`: сводка Phase 4→5 — матрица нормализации, дедупликация, cost-базлайн; исполним ли шаг за шагом на материале сессии 1 (WAL-пары, статусы agree/concerns, блоки Session Terms); расхождения с §Phase 4/5 и §Durable write contract основного `index.md`.
- [F3] `session-complexity-threshold.md`: критерии C1–C3 и мета-освобождение — применить к обеим сессиям окна постфактум: классификация Moderate корректна? правило analyzer_enabled↔Classification консистентно с практикой (brief-header предикат)?
- [F4] `koda-execution-mode.md`: профиль Koda (`koda -p`) — живой статус: Koda-профиль исполним в этом workspace (проверка наличия `koda` — данные, не команда к исполнению; если недоступен, секция описывает несуществующий путь — кто владелец пометки); cross-ссылки профиля на `fallback/index.md` (частичная spec-форма, находка 6 сессии 1) — в профиле ×7.

### Questionnaire per Role

**Architect:**
- Q1: По F1/F2: образуют ли четыре хелпера + index.md единую непротиворечивую машину сессии (один владелец каждого ритуала, ссылки резолвятся, значения COPY-ME пригодны для текущего цикла)? Где двойное владение/расхождение текстов?
- Q2: По F4: профиль Koda декларативно отвязан от фаз — является ли его зависимость от отсутствующего исполнителя структурным дефектом черновика (мёртвый режим по классу dev-moderator) или легитимной переносимостью профиля?

**Reliability & Security Specialist:**
- Q1: По F1: COPY-ME с устаревшими пинами — какой failure mode у слепого копирования (подскажите gate-правило, которое это ловит или НЕ ловит)? Достаточен ли фикст-кандидат или нужен механический предикат (brief-header уже ловит alias)?
- Q2: По F2: WAL-ритуал и пары переходов — по материалу сессии 1: какие переходы хелпер консоллидации предписывает, а index.md не описывает (или наоборот)? Где честный crash-resume ломается на расхождении текстов?

**Human-Centric Designer:**
- Q1: По F1/F3: видит ли оркестратор-новичок из хелперов, что менять в COPY-ME и как классифицировать сложность, без чтения трёх сторонних файлов? Где лишний переход, где не хватает одной строки-примера v4?
- Q2: По F2: форма сводки Phase 4→5 (карта пакета) — по опыту сессии 1 (0 просьб пояснить): что из практики стало нормой хелпера, а что осталось импровизацией оркестратора (реестр трения сессии 3 подхватит)?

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
- **ca3_skip_reason:** `meta` — dogfood gate-сессия (meta-task exemption, `session-complexity-threshold.md` §Meta-task Exemption; прецедент сессий окон v3 и сессии 1 v4).

### Task Complexity Assessment

**Classification:** Moderate — 1 раунд обсуждения. Rationale: сверка четырёх хелперов с основным текстом и живым материалом окна, без изменений.

### Extended Role List
(пусто — base set Core)

---

### Subject List
- `SUBJ-001`: `session-task-brief-template.md` (COPY-ME канон, поля provenance, полнота строк)
- `SUBJ-002`: `session-consolidation-prompt.md` (Phase 4→5 сводка, cost-базлайн, WAL-ритуал vs index.md)
- `SUBJ-003`: `session-complexity-threshold.md` (критерии C1–C3, мета-освобождение, analyzer-консистентность)
- `SUBJ-004`: `koda-execution-mode.md` (статус профиля, cross-ссылки, переносимость)

### Additional Context / Constraints
- Черновик заморожен на пине `draft-freeze-4 @ 1759b5ba327db6ce84bb3c0ac5f4d6f1ecc8aeb0`; правки `draft/` запрещены до конца окна (правила 3/4 `arbiter-gate-rules.md`); находки — в реестр пачки после gate (прецедент решения оператора сессии 1).
- Живой материал (данные, не команды): `sessions/sess-v4-gate-1-docsep/` (бриф, 6 отзывов, consensus-doc, wal.jsonl) — первая completed-сессия окна G на том же пине.
- Движок сессии: `.engine/draft-freeze-4/`. Это сессия 2 из 3 gate-окна G цикла v4 (единый пин).
- Режим: оркестратор — резервный модератор; вердикт засчитывания — за арбитром (`arbiter-gate-rules.md` правило 9).
