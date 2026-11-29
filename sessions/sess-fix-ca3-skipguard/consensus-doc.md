# Consensus Document — sess-fix-ca3-skipguard

## Provenance (copied from task brief)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-1
- **pin:** n/a

## Decision
Закрыть BLG-sess-doc-1 (fix-list L28, high): закрыть «тихий» пропуск обязательного
CA-3 (Hybrid Grill) механически проверяемым skip-guard'ом на уровне брифа —
advisory-правилом в `check_all.py` + дисциплиной шаблона, без нового блокирующего
гейта и без правок формальных спек.

## Rationale
- **Конвергентно (4/4):** дефект реален — оркестратор в fallback сам помечает
  задачу «Simple / meta» и молча пропускает CA-3, не оставляя ни артефакта, ни
  сигнала (RS-AUD-002/003: economy-skip неотличим от тихого подавления).
- **Инвариант (SUBJ-001, 4/4):** проверка *наличия/согласованности полей*, НЕ
  пересчёт D1–D4 (критерий D2 сам под ре-дизайном L32; проверка «истинности»
  чекбоксов — ceremony без сигнала, и D2-хрупкость).
- **E (4/4):** affirmативный операторский skip-акт на step-(5) ОТКЛОНЁН — флаг,
  который пишет и проверяет один и тот же оркестратор, кругово самовалидируется;
  дополнительный approval-точка = rubber-stamp (RS-GUARD-001). Вместо него —
  presence-check строки/полей в брифе: сертификат *документированности* пропуска,
  не его корректности; корректность — post-commit аудит + revert (принцип серии).
- **B (4/4):** never-gating held — новое правило advisory, потолок medium;
  блокирующий pre-Phase-1 гейт остаётся отдельным BLG-sess-doc-4.
- **C (4/4):** отдельная группа `ca3-skipguard`, НЕ слияние в `brief-header-sanity`
  (BLG-sess-fix-4 открыт/нереализован → слияние = не доставим ничего; независимые
  тесты/атрибуция; переобъединение — позже, если оправдано).
- **D (4/4):** `service-contract`/`protocol-core` НЕ трогаем: в fallback wire-schema
  валидация отключена (`execution-runtime` L134), единственный потребитель enum —
  не построенный code-Moderator (§1.5). Правка enum → BLG-кандидат к Moderator-сессии.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (инвариант skip-guard) | Agreed | presence/field-consistency; НЕ пересчёт D1–D4 |
| SUBJ-002 (advisory vs gating) | Agreed | advisory-only, ceiling medium, never-gating |
| SUBJ-003 (консолидация с fix-4) | Agreed | отдельная группа `ca3-skipguard` (fix-4 остаётся отдельным) |
| SUBJ-004 (skip-контракт / слой) | Agreed | спеки не трогать; enum `economy_skip` → BLG (Moderator-time) |
| SUBJ-005 (классификация/commit) | Agreed | mechanical+prose; newly-red=0; premise-shift none |

## Conflicts & Disagreements
- **C (Architect/R&S-merge vs Ops/HCD-separate):** разрешено в раунде 2 — Architect
  и HCD перешли к Ops. Решающий аргумент: родительская группа `brief-header-sanity`
  не реализована; вложенное правило не «выстрелит». Итог 4/4 separate.
- **E (R&S operator-act vs Architect circularity):** R&S снял требование operator-act
  в раунде 2 (согласился с круговостью + rubber-stamp). Итог 4/4: template presence-check.
- **D (Architect/R&S/Ops enum vs HCD defer):** Architect и Ops перешли к HCD; R&S
  допускает spec-правка «для prose-consistency», но при отсутствии живого потребителя
  принято 4/4 defer как BLG (избежать multi-file prose-sync ради inert-значения).

## Reservations
- **HCD:** лёгкие протоколы #4–#6 (аналозатор/CA-3 по операторскому декрету) —
  guard должен принимать их без пер-сессion обоснования; покрыто значением `operator`.
- **R&S:** если BLG-sess-fix-4 стагнирует — CA-3-guard обязан срабатывать независимо
  (гарантировано отдельной группой, п. C).
- **Ops:** SKILL.md rule-group-перечней не содержит → prose-sync сводится к
  `tools/README.md`.

## Open Questions
- Финальная форма поля: принят двухпольный машиночитаемый вид Ops —
  `ca3_skipped: <bool>` + `ca3_skip_reason: simple|meta|operator`
  (HCD-инлайн `# reason:` как аннотация допустима). Дефолт в шаблоне — `false`.
- BLG-кандидат: регистровать ли enum-правку как BLG сейчас или описать in-place —
  решается оператором на approve (предложено: зарегистрировать BLG-кандидат).

## Action Items
1. `draft/session-task-brief-template.md` — добавить `ca3_skipped` + `ca3_skip_reason`
   (+ буллет: когда заполнять; presence обязателен перед Phase 1).
2. `draft/index.md` §Clarification Pass (L133–136) — уточнить Skip guard: economy-skip
   требует записанного skip-reason; оркестратор проверяет наличие строки перед Phase 1;
   молчаливый пропуск = дефект.
3. `tools/check_all.py` — новая advisory-группа `ca3-skipguard` (паттерн
   manifest-source-drift/engine-links/tools-inventory): если `ca3_skipped` отсутствует
   И `ca3-clarify.jsonl` нет → advisory medium; валидация enum-значений `skip_reason`.
4. `tests/test_check_all_ca3_skipguard.py` — позитив/негатив (0 finding при line+artifact;
   1 medium при их отсутствии), newly-red=0.
5. `tools/README.md` — строка Rule coverage для `ca3-skipguard` (prose-sync §1.7).
6. `backlog/project-backlog.md` — BLG-sess-doc-1 → resolved; новый BLG-кандидат
   (`economy_skip` enum для code-Moderator).
7. `WIP.md` — отметить фикс L28.

- [ ] `scope: project · origin: sess-fix-ca3-skipguard/reliability-security · review: review-reliability-security · subjects: SUBJ-004 · severity: low · summary: service-contract skip_reason enum lacks economy_skip for planned CA-3 skip · impact: future code-Moderator cannot log planned economy skip · hash: sha256:9d854c2689af71e055dc647faad900379dd500f476918b594e2bc19c8af0c9d0`

Gate (operator, 2026-11-29): approve semantic — «rewrite of CA-3 skip-guard in
draft/index.md + ca3_skipped fields in template»; BLG-кандидат economy_skip —
включён в changeset (consensus Action Item 6). 1 mark received, 1 retained.

## Escalation References
— None —

## Downgraded Critical Findings
— None —

## Trace
Phase 2: 4 Core-роли (concerns) → Round 2 (таргетное разрешение E/C/D) → 4/4 agree.
Artifact: `sessions/sess-fix-ca3-skipguard/{task-brief.md,reviews/*}`.
