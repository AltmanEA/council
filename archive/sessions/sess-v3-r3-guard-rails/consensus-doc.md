# Consensus Document

## Consolidation Progress
- Step 0 Inventory: ✓ expected 3, received 3 (Architect, RelSec, HCD); Extended roster empty (analyzer advisory, operator accepted)
- Step 1 Normalize: ✓ 19 rows from 3 roles
- Step 2 Dedup: ✓ 13 merged rows, 2 conflicts (guard-status.jsonl keep/reject; Mode B F3 exemption) — оба закрыты в раунде 2
- Step 3 Consensus: ✓ resolved (все agree, финальный раунд; C2 surface + F2-context — в Post-Council Clarifications)
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: ✓ main body < 300

## Session Provenance
- worktree-path: /home/pn/projects/council-dev
- mode: dev-engine
- engine: v2.0.0@0229e50
- arbiter: n/a (не gate-окно)
- session: sess-v3-r3-guard-rails

## Decision
Стартовый guard-ритуал оркестратора принят всеми ролями (3/3 agree): **единый prose-контракт
`Starter Ritual` в `draft/index.md` §Session workspace convention** (единственный владелец
механики; скелеты — ноль изменений, CA-3 Q5=A соблюдён с запасом: 0 из ≤22 строк). Ритуал —
фиксированная последовательность (1) alias-проверка пина, (2) разрешение пина в каталог,
(3) sha-сверка с `.engine/<dir>` (read-only probe, CA-3 Q4=A), (4) purpose-валидация,
(5) proceed к Pre-Phase 0; любой отказ — **uniform stop-and-escalate** (CA-3 Q2=A), guard сам
никогда не пере-материализует движок. Исполнение guard'ов оставляет durable-след — синтетическую
pre/post пару `transition: "starter-ritual"` в существующем `sessions/<id>/wal.jsonl` (без нового
файла); оператору — ровно одна ephemeral chat-строка `PRE-FLIGHT · …` при каждом старте (успех
печатается всегда, прецедент never-silent ca3-skipguard) и одна actionability-строка при отказе.
Итог — проект change-коммита в `draft/` (см. §Change Proposal), не сам коммит.

## Rationale
- Convergent (3/1 rounds): тройной слепой провал (устаревший пин + отсутствующий purpose +
  отсутствующий `.engine/<sha>`, все артефакты записаны под неверным движком) — только единая
  assertion ДО первого durable-артефакта даёт bounded blast radius. Единая формулировка, как
  общая формулировка R2: три guard'а одним текстом контракта, независимые статусы в выводе.
  [SUBJ-001/002/003/004]
- Convergent (3/3, после конфликта C1): guard-след = синтетическая WAL-пара `starter-ritual` в
  существующем `wal.jsonl` — не новый файл (отклонён `guard-status.jsonl`: Inventory-creep,
  guard = precondition, не artifact-transition), но durable-данные для пост-фактума и
  advisory-правила REC-4; fabrication-эквивалентность честно принята (durability ≠ truthfulness,
  LLM-запись остаётся LLM-записью — остаток закрывается advisory-регистрацией, не fake-assurance).
  [SUBJ-004]
- Convergent (3/3): label `PRE-FLIGHT` (Architect уступил `GATE`): коллизия с арбитровой
  терминологией «GATE VERDICT» / gate-окно ≥2 канонами; `PRE-FLIGHT` — процедурный шаг, не вердикт.
  [SUBJ-004]
- Convergent (3/3, после реверса RelSec): Mode B НЕ освобождается от sha-пробы — единая
  формулировка «sha из пина брифа == используемый движок»; освобождение создало бы слепое пятно
  form-gap именно на dogfood-сессиях, призванных guard'ы обкатывать; асимметрия приглашала бы
  будущие Mode X заявлять исключения. [SUBJ-003]
- Convergent (3/3): alias-детект — независимый step 1 ритуала (статический список + принцип
  «no alias accepted»; известные COPY-ME placeholder-значения включаются в список); каскад
  alias→sha-mismatch→purpose-ambiguity иначе скрывает корневую причину. [SUBJ-001]
- Convergent (3/3): F2 default CA-3 Q1=A (absence = ordinary/gate-eligible) плюс аффирмативная
  репетиция: контекст репетиции выводится механически из токена пина `draft-rehearsal-*` внутри
  авторитетного носителя (шапка брифа) — guard не определяет тип окна эвристикой. [SUBJ-002]
- Convergent (3/3): успех печатается всегда (`PRE-FLIGHT · … · proceed`): молчаливый успех
  неотличим от молчаливого пропуска guard'ов (guard-of-the-guard, F4); print-every-session —
  ca3-skipguard precedent. [SUBJ-004]

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (pin carrier) | Agreed | существующие `engine:`/`pin:`/`arbiter:` в Provenance — единственные носители (CA-3 Q3=A), новый carrier не создаётся; alias-детект step 1; форма значения `<semver>@<sha>`/`draft@<sha>`, 7+ hex, алиасы запрещены (rule 2 arbiter, цитатой) |
| SUBJ-002 (purpose guard) | Agreed | Q1=A default; репетиция обязана объявлять себя аффирмативно; репетиционный контекст — из токена пина `draft-rehearsal-*`; gate-окно + наличие `purpose: rehearsal…` → fail; формулировка в prose index.md, `rehearsal-plan.md` — только ссылка |
| SUBJ-003 (pin-vs-brief coherence) | Agreed | step 3: sha пина == каталог/`DIST-SOURCE` `.engine/<dir>`; read-only probe разрешён явно (Q4=A, фраза в index.md); uniform stop (Q2=A); без Mode B exemption; (pre-drift) COPY-ME-пометка сохраняется как documentation-in-place, формализуется guard-шагом со ссылкой |
| SUBJ-004 (wrapper ritual + prose home) | Agreed | единый Starter Ritual subsection в index.md (~14–18 строк); скелеты 0 строк; порядок 1–5 фиксирован; WAL-пара starter-ritual; PRE-FLIGHT chat-line ≤2 строки; advisory REC-4 → отдельный changeset (action item) |

## Conflicts & Disagreements
- C1 (раунд 1→2): Architect REJECT `guard-status.jsonl` (Inventory-creep) vs HCD keep (resume/idempotency) vs RelSec keep (аудитору нужны данные). Разрешено таргетным раундом: синтетическая WAL-пара `starter-ritual` — третья форма, удовлетворяющая всех (нет нового файла; durable; unknown-label parser-skip безопасен). Фабрикация принята как fallback-ограничение (BLG-sess-v3--4 прецедент), остаток — advisory REC-4.
- C4 (раунд 1→2): RelSec Mode B exemption vs Architect единая формулировка. Разрешено реверсом RelSec: KEEP probe для обоих режимов (дешёвая сверка; dogfood без guard'ов бессмысленен).
- C2 (остаток): grammar одной строки — три варианта (inline-классификация / prose-only / horizontal fields). Presentation-layer под binding Q2=A → Post-Council Clarifications Q1.

## Reservations
- **HCD:** char-бюджет one-liner верифицирован на 7-hex sha (76–90 символов); при удлинении sha-формата — ре-оценка arrow-нотации `mismatch(abc→def@gen)`. Первым при перерасходе сокращать success-строку (переход на горизонтальный минимум), не failure-строку.
- **RelSec:** acceptance REC-4 условна: advisory-правило wal-vs-guard должно быть зарегистрировано (action item) не позднее чем до dogfood-V2 — иначе guard-of-the-guard остаётся entirely unaudited; fabrication-эквивалентность WAL vs JSONL осознанно принята.
- **Architect:** COPY-ME (pre-drift)-пометки сохраняются как documentation-in-place; формальный guard-шаг ссылается на них, не дублирует; retirement-условие — будущий changeset с explicit citation footer, не этот.

## Open Questions
— None — (все сняты в раунде 2 или вынесены в Post-Council Clarifications)

## Material Questions (per role)
- Architect: [0] (определение «пин guard'а»: engine:/pin: — см. PQ-3)
- RelSec: [0] (срок advisory REC-4 относительно dogfood-V2)
- Human-Centric Designer: [1] (классификация inline vs prose в failure-строке — PQ-1)

## Change Proposal (diff-уровень; результат сессии, исполняется отдельным утверждённым коммитом)

### D1. `draft/index.md` — новая подсекция «Starter Ritual (session-entry guard rails)» в §Session workspace convention (~14–18 строк, единственный владелец механики)
1. **Объем guard'ов (единая формулировка):** ritual — precondition первого durable-артефакта,
   выполняется оркестратором до Pre-Phase 0 analyzer-записей и до любого WAL-перехода артефактов:
   (1) alias-проверка пина; (2) разрешение пина → имя каталога; (3) sha-сверка с `.engine/<dir>`
   (имя каталога + `DIST-SOURCE`); (4) purpose-валидация; (5) proceed. Отказ любого шага —
   uniform stop-and-escalate: guard не пере-материализует движок, артефакты не пишутся.
2. **Носители:** guard читает заполненную шапку Provenance `task-brief.md` (CA-3 Q3=A —
   авторитетный носитель); **«пин guard'а» = любое sha-bearing поле шапки** (`engine:`,
   `arbiter:` всегда; `pin:` при наличии — PQ3=A), форма `<semver>@<sha>` / `draft@<sha>`,
   7+ hex (`git rev-parse --short`); алиасы запрещены (цитата rule 2 `arbiter-gate-rules.md`,
   не пересказ); статический alias-список: `v2-latest`, `v1-latest`,
   `master`, `draft-freeze-*`/`draft-rehearsal-*` без sha-суффикса, COPY-ME placeholder-значения
   (`draft@9662fb7`, `draft-freeze-1`); плюс принцип «no alias accepted» для неизвестных.
   Alias-проверка и sha-сверка применяются к каждому sha-bearing полю.
3. **Probe-разрешение (Q4=A):** верификационное чтение `.engine/<sha>` (каталог + `DIST-SOURCE`)
   — разрешённый read-only probe; «не трогать` = не править». Единая формулировка для
   dev-engine и dev-dogfood (Mode B), без освобождений.
4. **Purpose-контракт (Q1=A):** отсутствие `purpose:` = ordinary/gate-eligible (ok); аффирмативная
   строка `purpose: rehearsal — not a switch-over gate` — единственный способ объявить репетицию;
   **репетиционный контекст выводится исключительно из токена пина `draft-rehearsal-*` в шапке
   брифа (PQ2=A); guard не читает `rehearsal-plan.md` и не определяет окно эвристикой**;
   репетиционное окно без маркера → fail; gate-контекст с маркером → fail. Текст
   `rehearsal-plan.md` — ссылка, не правка.
5. **Guard-след:** ровно одна синтетическая pre/post пара `{"transition":"starter-ritual"}` в
   существующем `sessions/<id>/wal.jsonl` (механика — §Durable write contract; pair не является
   artifact-transition; resume: pre без post → повторный idempotent-прогон guard'ов; отсутствие
   пары в существующем WAL — advisory-флаг пост-фактум).
6. **Операторский вывод:** при каждом старте — одна ephemeral chat-строка успеха
   `PRE-FLIGHT · <session-id> · pin:ok · purpose:ok · coherence:ok · proceed`; при отказе —
   **каноническая (PQ1=A) горизонтальная строка с inline-классификацией**:
   `PRE-FLIGHT · <session-id> · <guard>:ok|fail:<cause>(<details>) · [...] · <fix-command> · halt`
   (непровалившиеся guard'ы показываются `ok`; пример:
   `PRE-FLIGHT · sess-x · pin:ok · purpose:ok · coherence:fail:pin-mismatch(resolvable,.engine/<alt>.found) · run gen_engine.sh <pin> · halt`).
   Классификация resolvable/unresolvable pin-mismatch — в скобках details:
   `(resolvable,.engine/<alt>.found)` vs `(unresolvable,.engine/<pin>.absent)`.
7. **Honesty framing:** ok = «no anomaly detected by <guard>», не «verified»; кодового принуждения
   нет (fallback §1.5 AGENTS.md).

### D2. `draft/session-consolidation-prompt.md` и `draft/session-task-brief-template.md` — НОЛЬ строк
Скелеты не изменяются (CA-3 Q5=A; бюджет 0 из ≤22). COPY-ME-блоки, (pre-drift)-пометки и
правило синхронности остаются как есть; guard ссылается на них из index.md.

### D3. Правило синхронности (prose)
Starter Ritual (D1) + §Durable write contract (ранее R2) — правки index.md; если D1 ссылается на
дurable-механику, оба текста — один коммит (действующее R2-правило). Новый канон-файл не создаётся.

### D4. commit-message note
«Starter Ritual guard rails (R#1 F1–F3): unified pre-first-artifact assertion in index.md;
zero skeleton changes; synthetic starter-ritual WAL pair; PRE-FLIGHT operator line; alias +
purpose + coherence guards; no code enforcement (BLG registered as advisory debt, separate
changeset).»

### Не входит
`tools/` (advisory wal-vs-guard правило REC-4 — отдельный changeset, action item),
`.engine/`, `../council/fallback/`, пины/теги, `rehearsal-plan.md`/`arbiter-gate-rules.md`
(только ссылки; REC-5 arbiter-side политика — deferred action item), V2 dogfood (Mode B) —
отдельная сессия. Приёмка коммита: `gen_engine.sh` + `check_engine_sync.py` + engine-links
чисты; `check_gate_preflight.py` OK; smoke-проверка чтением (без кода): (a) алиасный пин
`v2-latest@abc1234` → guard step 1 даёт `pin:fail:alias-detected`; (b) репетиционное окно
(пин `draft-rehearsal-*`) без `purpose:` → `purpose:fail:rehearsal-without-marker`; (c) пин
с sha, не совпадающим с `.engine/<dir>`, при наличии другого каталога →
`coherence:fail:pin-mismatch(resolvable…)`; все три — halt, ни один durable-артефакт не записан;
BLG-записей не создаётся (AI-3 трекинг через WIP).

## Action Items
- [ ] Исполнить change-коммит `draft/` по D1–D4 после operator approve (orchestrator; high — precondition dogfood-V2)
- [ ] Smoke-ритуал приёмки (a/b/c выше, проверяется чтением формулировок) (ops)
- [ ] Отдельный changeset: advisory `check_all.py` wal-vs-guard (predicate REC-4: wal.jsonl без
      pre/post пары `starter-ritual` при наличии Provenance в брифе → project-wide advisory;
      never-gating, precedent ca3-skipguard) — зарегистрировать до dogfood-V2 (project-adjacent;
      RelSec reservation)
- [ ] Deferred: arbiter-side rehearsal-count safety net (REC-5: сессии репетиционного окна без
      purpose-маркера не входят в счётчик completed, если арбитр не верифицировал пин
      `draft-rehearsal-*`) — кандидат в `arbiter-gate-rules.md`, вне скоупа draft/ (orchestrator,
      при следующем freeze-цикле)

## Task Findings
- [CRITICAL] SUBJ-001/002/003/004 (Arch): triple-blind провал (stale pin + no purpose + missing .engine dir) пишет все артефакты под неверным движком — единая pre-write assertion единственный defense с bounded blast radius.
- [HIGH] SUBJ-003 (RelSec, Arch): DIST-SOURCE ambiguity — сливание resolvable/unresolvable mismatch в одну эскалацию перекладывает диагностику на оператора; решено classification-полями (placement PQ-1) + fix verbs.
- [HIGH] SUBJ-003 (RelSec): guard-of-the-guard — LLM-исполнитель guard'ов unverifiable in real time; честная частичная митигация (WAL-пара + print-every-session) + advisory REC-4 для остатка; fake-assurance отклонена явно (BLG-sess-v3--4 прецедент фабрикации).
- [HIGH] SUBJ-004 (HCD): trust calibration — ok должен читаться «no anomaly detected», не «verified»; молчаливый успех запрещён (never-silent precedent).
- [HIGH→MEDIUM, downgraded HCD self] SUBJ-004 (HCD): budget fragmentation — снято zero-skeleton-подходом (0 строк скелета).
- [MEDIUM] SUBJ-001 (RelSec×2, Arch adopt): alias-pin каскад + form-gap placeholder (`draft@9662fb7` из COPY-ME) — step 1 alias-детект, статический список + COPY-ME placeholder-значения + принцип.
- [MEDIUM] SUBJ-002 (RelSec): asymmetric default — репетиция без маркера становилась бы gate-eligible (нарушение rehearsal-plan rule 6); решено механическим контекстом из токена пина; gate+маркер → fail (reverse-substitution закрыт).
- [MEDIUM] SUBJ-004 (RelSec, Arch): отсутствие фиксированного порядка guard-шагов → misleading state при self-heal-попытках; решено invariant 1–5 в единственном prose-доме.
- [MEDIUM] SUBJ-004 (HCD): persistence trade-off — решено WAL-парой вместо нового файла (конфликт C1).
- [LOW] SUBJ-003 (HCD): coherence-проверка agent-internal; оператор видит только агрегированный статус в горизонтальной строке.
- [LOW] SUBJ-001 (Arch): (pre-drift) пометки сохраняются, формализация ссылкой.

## Project-Wide Findings
— None — (0 marks received, 0 retained)

## Post-Council Clarifications
- [x] PQ1 (Human-Centric Designer; Architect; Reliability & Security Specialist): **RESOLVED — A**: horizontal + inline-классификация — канон failure-строки: `PRE-FLIGHT · <session-id> · <guard>:ok|fail:<cause>(<details>) [...] · <fix-command> · halt` (непровалившиеся guard'ы показываются `ok`; классификация resolvable/unresolvable в скобках).
- [x] PQ2 (Reliability & Security Specialist; Human-Centric Designer): **RESOLVED — A**: репетиционный контекст выводится исключительно из токена пина `draft-rehearsal-*` в авторитетной шапке брифа; guard не читает `rehearsal-plan.md` и не эвристирует окно; репетиционный пин без `purpose:` → halt. Формулировка D1.4 закреплена.
- [x] PQ3 (Architect): **RESOLVED — A**: сводное определение — «пин guard'а» = любое sha-bearing поле авторитетной шапки (`engine:`, `arbiter:` всегда; `pin:` при наличии); alias-проверка и sha-сверка применяются к каждому; D1.2/D1.3 дополнены (см. Supplement Log).

## Escalation References
— None —

## Footer
Active BLG: BLG-sess-swi-3 (open, D1 deferred); BLG-sess-v3--4 (open, selector evidence ledger). Resolved since previous session: BLG-sess-swi-1 (R2 change-commit approved).

## Downgraded Critical Findings
- HCD «budget fragmentation» — HIGH→MEDIUM self-downgrade в раунде 1: failure mode (переполнение working-memory) стал недостижим при zero-skeleton-подходе; зафиксировано прозрачности ради.

## Clarification Supplement Log
Answered: PQ1=A (horizontal + inline classification — канон failure-строки; amendment внесён в D1.6), PQ2=A (rehearsal-контекст механически из токена пина `draft-rehearsal-*`; amendment в D1.4), PQ3=A (сводное определение пина guard'а = любое sha-bearing поле шапки; amendment в D1.2). Dismissed: —. Unresolved-archived: —.
Consensus Document effective version: v2. Delta: роли позиций не меняли (ответы = подтверждение/закрепление drafted diff; PQ1–PQ3 выбирали presentation-и-механику варианты без нового requirement'а).

## Status
Resolved (consensus: 3/3 agree; clarifications closed 3/3, brief_version 2 unchanged).
