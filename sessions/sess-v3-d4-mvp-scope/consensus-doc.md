# Consensus Document — sess-v3-d4-mvp-scope

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@f057986
- **engine:** draft@f057986
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-d4-mvp-scope

## Decision

MVP code-Moderator = связка **Layer 0 + persistence F2 + Layer 1 core + B1-каркас**, закрывающая **Phase 4 (Consensus Check) целиком** в четырёх implementation-циклах (L0+property-tests → persistence F2 → L1 → L2 adapter B1) при cap **4 цикла / ≤12 сессий суммарно** (превышение → повторное freeze/proceed); defense-in-depth линия crash-resume (pre-checkpoint + WAL pre/post + manifest hash-chain + events-after-manifest); stagnation-трипвайр на duration фазы с inject-failure drill как proof-сценарием; Phase 5+ явно вне зоны модерации MVP.

## Rationale

- **Конвергенция sequencing (все 4 роли, Round 1):** L0-first: property-тесты чистых функций пишутся до кода (TDD), изолированный L0 без executor R4-эффекта не даёт, но даёт корректную основу; persistence F2 вторым — первый proof-point (crash-resume измерим drills); L1 третьим закрывает фазу; L2 четвёртым — условный (если proof после цикла ③ не достигнут, L2 deferred, MVP объявляется достаточным).
- **Фаза-целиком = Phase 4 (конвергенция Architect↔HCD):** единственная фаза, где код заменяет операторское *суждение* (evaluate_consensus), а не рутину; Phase 0 — лишь автоматизация обхода ролей (побочный touchpoints-выигрыш, не proof goal); Phase 5 — критическое операторское решение, явно исключено.
- **Convergent finding (Architect + R&S, critical→merged):** F2 сам по себе не закрывает SUBJ-002 полностью — два разных окна (pre-WAL переход внутри фазы; post-rename/pre-manifest double-execute). Единое решение: transitional `phase-checkpoint.json` (transition label + wal_sequence_id) до любого extract/evaluate; resume — семантический skip, не double-execute; events эмитируются строго после manifest write.
- **Convergent finding (HCD + Ops):** baseline replays=0 делает «−5% replays» невыполнимым; честный proof — контролируемый inject-failure (≥3 краша на разных стадиях фазы), метрика-триггер — duration фазы ≤90% baseline, replays заморожен no-regression, touchpoints floor=2 вне tripping-условия.
- **Ops:** Step 6 (namespace migration) deferred без двойных путей чтения; legacy-сессии — отдельный execution mode до single-pass ETL после dogfood-proof.

## Subjects with Outcomes

| Subject | Status | Notes |
|---|---|---|
| SUBJ-201 граница MVP | agreed | L0+persist F2+L1+B1-каркас; Step 6 deferred (reopen: «второй источник вывода»); L2-цикл условный |
| SUBJ-202 persistence floor | conditionally agreed | F2 + pre-checkpoint + events-after-manifest; reservations: stale `.lock`, WAL-absent = manual-only |
| SUBJ-203 Layer 2 adapter (B1) | agreed | B1 зафиксирован; приёмный гейт + publish() как утилита persistence (без дедублирования в L2); BLG-sess-sel-3 precondition; MCP deferred (reopen: второй не-subprocess потребитель) |
| SUBJ-204 migration | agreed | Step 6 deferred явным reopen-критерием; fallback остаётся operational |
| SUBJ-205 sequencing + трипвайры | agreed | 4 цикла L0-first; proof-points после ② и ③; cap 4/≤12 (оператор B2); превышение → freeze/proceed |
| SUBJ-206 фаза-целиком | agreed | Phase 4 Consensus Check; «MVP не модерирует Phase 5+» — явная boundary |

## Conflicts & Disagreements

Resolved внутри Round 1 (структурный детект финального раунда: oppose-пар нет):
- Sequencing: Ops F2-first vs Architect L0-first → конвергенция на 4-цикловом L0-first (Ops сам вернулся к L0-first в Round 1, R&S поддержал).
- Фаза: HCD Phase 0 vs Architect Phase 4 → взаимные уступки, финал Phase 4 (HCD arg: proof ценности модератора = замена суждения).
- Crash-mitigation: R&S критиковал достаточность F2; Architect's pre-checkpoint принят R&S как дополнение (defense-in-depth), не замена.

## Reservations

- **Architect (SUBJ-202):** stale `.lock` при crash до EscalationRecord — контракта нет ни в Session Directory Contract, ни в fallback-ритуале; deadlock на restart. Требует решения до цикла ②.
- **Reliability & Security (SUBJ-202):** stale-lock detection + release по нетипичному PID; SUBJ-202.0 остаётся как отдельное post-atomic-write окно (покрыто events-after-manifest + checkpoint); WAL-absent ветка = принятый `(PP)` риск без ME-верификатора.
- **Operations Engineer (SUBJ-205):** риск перераздувания L1-цикла (>3 сессии) — гарантий укладывания нет; решается на планировании цикла ③; в рамках cap B2.

## Open Questions

1. Контракт stale-`.lock`: кто владеет cleanup, детекция мёртвого владельца (PID), момент безопасного освобождения (Architect, R&S).
2. Определение «первого credential-bearing вызова» — триггер C2 (R&S).
3. Формат dogfood-доказательства «достаточности»: числовое сравнение R4 vs qualitative acceptance (Ops).

## Material Questions (per role)

- Reliability & Security: idx 1 (определение credential-триггера C2).
- Operations Engineer: idx 1 (формат proof-доказательства).
- Architect: idx 0 (укладывается ли L1 в ≤3 сессии — снимается частично cap B2, остаётся критерий сплита).

## Action Items

- [ ] AI-1 Определить контракт stale `.lock` (detection по PID + safe release) до старта цикла ② — владелец: спецификация execution-runtime + fallback-ритуал. `scope: task · subjects: SUBJ-202 · origin: sess-v3-d4-mvp-scope/reliability-security`
- [ ] AI-2 Внести в WIP cap B2: 4 цикла / ≤12 сессий суммарно, 5-й цикл или 13-я сессия = эскалация freeze/proceed (прецедент исходного D4 tripwire). `scope: task · subjects: SUBJ-205`
- [ ] AI-3 План цикла ① (L0 core + property tests, TDD до кода) — планирование отдельной сессией через skill("implementation"); свойство «разбивка считается одним логическим циклом» — из Round 1 Architect. `scope: task · subjects: SUBJ-205`
- [ ] AI-4 Специфицировать inject-failure drill протокол (≥3 контролируемых краша на стадиях фазы; fallback replay vs MVP resume) как proof-gate после цикла ②. `scope: task · subjects: SUBJ-205, SUBJ-206`
- [ ] AI-5 В формулировку скоупа MVP включить явные исключения: «MVP не модерирует Phase 5+»; «WAL absent → operator-manual-recovery-only, no programmatic repair»; «единый контекстный статус-экран (recovery status / B1 heartbeat)». `scope: task · subjects: SUBJ-202, SUBJ-206`
- [ ] AI-6 C2 reopen-критерий эксплицитным: «первый credential-bearing вызов → отдельная задача credential-enforcement» (класс BLG-sess-sel-3). `scope: task · subjects: SUBJ-203`
- [ ] AI-7 Минимальный guard цикла ④: конструирование subprocess-prompt не включает поля, способные содержать секреты (defensive, не enforcement — R&S Rec 2). `scope: task · subjects: SUBJ-203`
- [ ] AI-8 (Clarification Round) Задокументировать отложенный credential-guard (C2, ручное обнаружение по Q1=B) как known limitation MVP Phase 4 в скоуп-формулировке цикла ④. `scope: task · subjects: SUBJ-203`
- [ ] AI-9 (Clarification Round) Для гибридной приёмки (Q2=C) обосновать числовой порог (≤90%) отдельно для каждой используемой R4-метрики, не one-size-fits-all — при планировании proof-gate цикла ③. `scope: task · subjects: SUBJ-205`

## Task Findings

- [critical→downgraded high] SUBJ-202 — crash-окна F2 (pre-WAL внутрифазовый переход; post-rename/pre-manifest double-execute) — обоснования с failure mode приведены обеими ролями, но merged-merger по правилу дедупликации: severity high (Architect critical обоснован конкретным окном; см. Downgraded-лог — понижение не потребовалось, сохранено как high после merge) (Architect, R&S)
- [high] SUBJ-202 — unmatched-artifact эскалация без ожидаемого хеша = риск operator over-trust при реконструкции; mitigation: хеш/transition label из WAL в actionability line (R&S, принята HCD как passive trust signal, unmatched-only)
- [high] SUBJ-205 — исходный ординал L0→persist неоптимален; 4-цикловый L0-first с proof-points после ②/③ (Ops, Round 1)
- [high] SUBJ-206 — без фиксации конкретной фазы порог >10% необосновуем; фаза = Phase 4 (HCD, Architect)
- [medium] SUBJ-202 — stale `.lock`: deadlock до crash-resume (Architect, R&S — reservation AI-1)
- [medium] SUBJ-203 — B1 credential vector: allowlist разрешает read FS; prompt-запрет = `(PP)`; C2 deferred приемлем с trigger (R&S)
- [medium] SUBJ-205 — baseline-репрезентативность (dogfood-v3 touchpoints=2) требует валидации перед proof (Ops)
- [medium] SUBJ-203 — Layer 2 heartbeat: слепое ожидание inflate perceived duration (HCD)
- [low] SUBJ-202 — torn JSONL WAL строка переживает partial write; fsync-after-append обязателен, residual OS-buffering приемлем для dev-сценария (R&S)

## Project-Wide Findings

— None — (роли не аннотировали находки маркером `Project-Wide:`; gate-пакет пуст)

## Post-Council Clarifications

Resolved: Consensus Document effective version: v2 (Clarification Round 1 complete; 0 unresolved; status Resolved (clarifications answered)).

- [x] Q1 (Reliability & Security): Что считать «первым credential-bearing вызовом» — триггером C2? · **ответ оператора: B** (любое попадание секрета к агенту: env/файл/stdin; обнаружение ручное до появления кода-верификатора)
- [x] Q2 (Operations Engineer): Формат dogfood-доказательства достаточности D4? · **ответ оператора: C** (гибрид: drill + числа — обязательный фильтр; финальное принятие — операторский sign-off)
- [x] Q3 (Architect): Критерий сплита цикла ③ при перераздувании? · **ответ оператора: B** (сплит только с операторским pre-approve; approved-сплит идёт в cap 4)

## Clarification Supplement Log

Answers: Q1=B, Q2=C, Q3=B (`answers.md`, questionnaire_version 1, supplement_rounds_used 1/2; brief v3 hash sha256:370a…c440 pre-amendment). Dismissed: — . Unresolved-archived: — .

| Role | Subject | Pre | Post | Delta |
|---|---|---|---|---|
| Architect | SUBJ-205 | сплит-по-усмотрению исполнителя | сплит только с pre-approve, идёт в cap | согласен; edge-case overflow оговорка сохранена |
| Reliability & Security | SUBJ-203 | C2 триггер неопределён | B: любой канал попадания секрета, ручное обнаружение | согласен; known limitation MVP — задокументировать (AI-8) |
| Operations Engineer | SUBJ-205 | proof-формат open | гибрид: числа gate + sign-off | согласен; порог 90% обосновать per-metric (AI-9) |
| Human-Centric Designer | — | — | — | не пересматривался (материальных вопросов нет) |

Контрактные последствия ответов: AI-6 уточняется (триггер = любой канал попадания секрета); приёмка gate цикла ③ = гибрид (числа → sign-off); сплит цикла ③ — two-step pre-approve, approved-сплит считается отдельным логическим циклом внутри cap.

## Escalation References

— None —

## Footer

Активные BLG: BLG-sess-sel-3 (open, precondition цикла ④), BLG-sess-sel-2 (open), BLG-sess-swi-3 (open, D1), BLG-sess-fix-1/2/5/6/7 (open, D1); разрешено с прошлой сессии: нет. Gate ledger: 0 marks received, 0 retained.
— Cost baseline: duration=168min · touchpoints=5 · replays=0 [no anomaly detected by operator during observation; provenance: wal.jsonl phase timestamps + operator replies observed]

## Downgraded Critical Findings

— None — (critical-обоснования Architect SUBJ-202 и R&S SUBJ-202.0 содержали конкретные failure modes; после merge по правилу наивысшей severity — одна строка high в Task Findings, формальное понижение не применялось)
