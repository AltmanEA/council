# Consensus Document

## Consolidation Progress
- Step 0 Inventory: ✓ expected 3, received 3 (Architect, RelSec, HCD); Extended roster empty (analyzer advisory, operator accepted)
- Step 1 Normalize: ✓ 18 rows from 3 roles
- Step 2 Dedup: ✓ 12 merged rows, 2 conflicts (commit-point однозаписная vs двухзаписная; авторитет checkpoint vs WAL) — оба закрыты в раунде 2
- Step 3 Consensus: ✓ resolved (все agree, финальный раунд)
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: ✓ main body < 300

## Session Provenance
- worktree-path: /home/pn/projects/council-dev
- mode: dev-engine
- engine: v2.0.0@0229e50
- arbiter: n/a (не gate-окно)
- session: sess-v3-r2-crash-resume

## Decision
Durable-контракт записи фазовых артефактов fallback-сессий принят всеми ролями:
**двухзаписная модель WAL** (`pre-transition` до записи артефакта, `post-transition` после
atomic rename) в едином `sessions/<id>/wal.jsonl` (JSONL, monotonic `sequence_id`),
atomic-rename ритуал `tmp → fsync → rename → fsync(dir)`, WAL-only crash-resume с
детерминистическим деревом решений и operator-authorized исключением для утраченного WAL;
популяризация всех ATOMICITY-SLOT одной общей формулировкой в `## Phase Artifact Inventory`
со ссылкой на новый механический контракт в `index.md` §Session workspace convention.
Итог — проект change-коммита в `draft/` (см. §Change Proposal), не сам коммит.

## Rationale
- Convergent (3/3): двухзаписная pre/post модель устраняет ложные эскалации обрыва между
  rename и WAL-append (артефакт уже атомарно закоммичен → дописать только post-entry),
  сохраняя honest-failure для «артефакт без pre-entry». [SUBJ-002]
- Convergent (3/3): single session-WAL authoritative для machine-resume (операторский Q1);
  checkpoint-строки — операторский нарратив; при расхождении WAL побеждает + однострочное
  примечание в рабочем выводе (layered authority). [SUBJ-001/004]
- Convergent (3/3): одна общая формулировка контракта в существующей секции Phase Artifact
  Inventory, слоты — только ссылка; шестая bespoke-проза = ritual drift и слом R1-бюджета ≤22.
  [SUBJ-003]
- Convergent (2/1, HCD+RelSec против Architect OQ2): hash-in-WAL отклонён — двухзаписная
  модель + torn-line discard закрывают trust-проблему; Maximum simplicity; hash — будущий
  advisory `check_all.py` отдельным changeset. [SUBJ-001/004]
- Convergent (3/3): fsync/rename-механика binding в `index.md` §Session workspace convention,
  скелет несёт только ритуальную строку — непрозрачность ОС скрыта от оператора. [SUBJ-004]

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 | Agreed | `sessions/<id>/wal.jsonl`; JSONL `{sequence_id, transition, status∈{pre,post}, ts}`; monotonic gate; torn-line discard с репортом; WAL-absent → operator-authorized reconstruction |
| SUBJ-002 | Agreed | commit-point = обе записи monotonic; ритуал tmp→fsync→rename→fsync(dir) с fsync WAL fd после каждого append; tmp-lifecycle (чистка stale до записи, orphan — informational) |
| SUBJ-003 | Agreed | 5 слот-комментариев + reservations-абзац (L31) популяризируются ссылкой на общую формулировку; Step 4a/b/c — checkpoint-only, не durable-границы |
| SUBJ-004 | Agreed | wrapper-ритуал: 1 строка в скелете + binding-подсекция в index.md; actionability-строка оператору; связь с ca3-skipguard-подобным advisory — ссылкой, без реализации (отдельный changeset) |

## Conflicts & Disagreements
- SUBJ-002 (раунд 1): Architect (однозаписная: post-entry последней операцией, «missed-WAL-over-wrong-WAL») против требований RelSec (каждый обрыв rename→post давал ложную эскалацию). Разрешено в раунде 2: Adopted двухзаписная модель (Architect «was: one-entry»; RelSec verdict: eliminates false positive). Факт: artifact-without-post при полностью записанном артефакте — procedural, не data-loss.
- SUBJ-004 (раунд 1): HCD (checkpoint lines authoritative, WAL скрыть) против операторского Q1 (single session-WAL) и Arch F-N5. Разрешено: layered authority — WAL authoritative для resume, checkpoint для оператора; расхождение → WAL + note.

## Reservations
- **HCD:** бюджет скелета ~16 из ≤22 строк — запас 6; при разрастании финального diff сокращать прозу Anti-Patterns, не инвентарь и не префикс; ни одного нового файла в скелет.
- **RelSec:** hash-отказ допустим ровно до появления advisory-тулинга: `check_all.py` wal-vs-inventory проверка должна быть интегрирована до dogfood-V2; иначе durable-контракт остаётся непроверяемым (enforcement-долг, action item).
- **Architect:** `ts` в схеме сохраняем по умолчанию (отладочная ценность); снимется при подтверждении Q раунда clarifications; Q1-reconstruction компромисс (summary-line `self-heal` запись) принять в diff, если оператор не выберет иную гранулярность.

## Open Questions
— None — (все сняты в раунде 2 или вынесены в Post-Council Clarifications)

## Material Questions (per role)
- Architect: [0] (гранулярность reconstruction при WAL-absent), [2] (uniform vs graduated recovery)
- RelSec: [1] (operator-intervention clause)
- Human-Centric Designer: [1] (safety «retry» при torn post-entry — разрешён префиксом, см. Change Proposal D1.1; остаётся мониторинг)

## Change Proposal (diff-уровень; результат сессии, исполняется отдельным утверждённым коммитом)

### D1. `draft/session-consolidation-prompt.md`
1. **Замения reservations-абзаца (L31)** — общая формулировка durable-контракта в
   `## Phase Artifact Inventory` (≤8 строк, канон одна на все переходы):
   ```
   **Durable write contract (все фазовые переходы; механика: index.md
   §Session workspace convention → Durable write contract):** до записи артефакта
   append `pre-transition` в `sessions/<id>/wal.jsonl` (fsync WAL fd); артефакт:
   `<name>.tmp → fsync → atomic rename → fsync(dir)`; после rename append
   `post-transition` (fsync). Записи `{sequence_id, transition, status, ts}`,
   monotonic; на resume — обход сверху вниз, malformed-строки отбрасываются (счётчик
   в actionability-строке). pre-only → дописать запись; pre+post → skip; артефакт без
   pre-entry → эскалация; WAL отсутствует → операторски авторизованная реконструкция
   из настоящего Inventory. WAL authoritative для resume; checkpoint-строки — нарратив
   оператора; расхождение → WAL + однострочная пометка в рабочий вывод.
   ```
2. **5 ATOMICITY-SLOT-комментариев** (Pre-Phase 0/CA-3→Step 0, Step 0→1, 1→2, 2→3, 3→4):
   `reserved (R2: WAL+rename)` → `WAL: см. §Phase Artifact Inventory — Durable write contract`
   (по одной ссылке, без bespoke-тел).
3. **Step 4a/4b/4c** — остаются checkpoint-only (не durable-границы; одно пояснение в
   префиксе п.1, отдельной строки в слотах не требует). Бюджет D1: ≤10 строк net (≤22 гарантирован).

### D2. `draft/index.md` (§Session workspace convention)
1. **Новая подсекция «Durable write contract (WAL + atomic rename)»** (~12–14 строк,
   binding-механика, единственный владелец fsync-деталей):
   - путь/схема: `sessions/<id>/wal.jsonl`, JSONL `{sequence_id, transition, status, ts}`;
     append + fsync WAL fd на каждую запись; monotonic gate (не-monotonic → эскалация,
     concurrency-violation, не crash);
   - tmp-lifecycle: stale `.tmp` по известным именам вычищается перед записью; orphan
     `.tmp` при resume — informational (покрывается веткой «дописать»);
   - commit-point: переход коммичен, когда pre+post присутствуют monotonic; дерево resume
     (pre-only → дописать idempotent tmp+rename; pre+post → skip; артефакт без pre-entry →
     escalate; WAL отсутствует → действие `APPROVE: reconstruct / ABORT` по предвычисленному
     из Inventory кандидату + summary-line `self-heal` запись; torn-line → discard + счётчик);
   - layered authority + формат actionability-строки (одна строка: переход, статус, действие);
   - note согласования: CA-3 `ca3-clarify.jsonl` (persist-before-present), brief-archive
     (copy→fsync→atomic overwrite = одна transition), Phase 5 one-atomic-commit — не
     дублируются, ссылкаются; exemption сохранена (ни SessionManifest, ни phase-*.json,
     ни events.jsonl).
2. **Список файлов workspace** — буллет `wal.jsonl` (видимое имя, не `.wal`/`.log`:
   пост-обрыв оператор читает журнал напрямую — actionability).

### D3. Правило синхронности prose-контрактов (оба файла, как R1 D3)
Общая формулировка в Inventory — единственный текст ритуала в скелете; механика —
единственный текст в index.md; будущие правки — оба файла одним коммитом; скелет не
цитирует механику (fsync-термины в скелете запрещены).

### D4. commit-message note
«WAL two-entry commit-point; slots populated by shared-contract reference; hash deferred
to future advisory; R2 introduces no code enforcement (fallback prose contract, BLG-sess-swi-1).»

### Не входит
`tools/`, `.engine/`, `../council/fallback/`, пины/теги — без изменений; V2 dogfood —
отдельная сессия; advisory-правило `check_all.py` (wal-vs-inventory) — отдельный
changeset (action item RelSec); hash-in-WAL — отклонён.
Приёмка коммита: `gen_engine.sh` + `check_engine_sync.py` + engine-links чисты;
`check_gate_preflight.py` OK; smoke-обрыв (удалить half-written артефакт + сверить
WAL-резюме по дереву D2.1 → корректная ветка «дописать» без эскалации);
BLG-sess-swi-1 → `resolved` на operator approve.

## Action Items
- [ ] Исполнить change-коммит `draft/` по D1–D4 после operator approve (orchestrator; high — precondition dogfood-V2)
- [ ] Smoke-обрыв ритуал приёмки (имитация half-written артефакт + WAL-резюме по дереву resume) (ops)
- [ ] BLG-sess-swi-1 → `resolved` на approve change-коммита (orchestrator, write-path backlog)
- [ ] Отдельный changeset: advisory `check_all.py` wal-vs-inventory + hash-проверка (снять enforcement-долг до dogfood-V2) (project-adjacent, track R3+)

## Task Findings
- [HIGH] SUBJ-002 (Arch, RelSec): commit-point без двухзаписной модели порождает ложные эскалации (rename успел, post-entry потерян) и неоднозначность self-heal-vs-escalate — закрыто двухзаписной моделью.
- [HIGH] SUBJ-001 (RelSec, Arch): torn-line и отсутствие structural framing в WAL — решено JSONL + discard-with-report (CA-3 precedents alignment).
- [HIGH] SUBJ-003 (HCD, Arch): шесть bespoke-популяризаций слотов = ritual drift + слом ≤22-бюджета — решено общей формулировкой + ссылки.
- [HIGH] SUBJ-001/004 (RelSec, HCD): двойной учёт WAL vs checkpoint без правила примата — решено layered authority (WAL wins + note).
- [MEDIUM] SUBJ-001 (RelSec): WAL-absent не различал tamper и accident — решено operator-authorized exception (без silent self-heal).
- [MEDIUM] SUBJ-002 (RelSec): stale `.tmp` и non-monotonic append без правил — tmp-lifecycle + monotonic gate.
- [MEDIUM] SUBJ-004 (HCD, RelSec): fsync-внутренности в операторской прозе ломают trust-calibration — размещение index.md/скелет.
- [LOW] SUBJ-001 (Arch): имя/видимость журнала — видимый `wal.jsonl` (actionability пост-обрыв).

## Project-Wide Findings
— None — (0 marks received, 0 retained)

## Post-Council Clarifications
- [x] Q1 (Architect): **RESOLVED — A (Uniform).** pre-only → «дописать» для всех переходов; graduated-исключений нет.
- [x] Q2 (RelSec): **RESOLVED — A (Uniform escalate).** ручное вмешательство мимо ритуала = ветка «артефакт без pre-entry → эскалация»; bypass не вводится.
- [x] Q3 (Architect; HCD): **RESOLVED — A (Partial + summary).** реконструкция WAL только по верифицированным Inventory-артефактам + одна summary-line `self-heal` запись.

Ответы подтверждают default-формулировки Change Proposal (D1–D4 без правок); требований не меняют.

## Escalation References
— None —

## Footer
Active BLG: BLG-sess-swi-1 (open → resolved на approve R2 change-коммита), BLG-sess-swi-3 (open, D1 deferred). Resolved since previous session: —.

## Downgraded Critical Findings
— None — (критических с невалидным обоснованием не зафиксировано)

## Clarification Supplement Log
Answered: Q1, Q2, Q3 (все — подтверждение default diff). Dismissed: —. Unresolved-archived: —.
Consensus Document effective version: v1. Delta: роли позиций не меняли (ответы = drafted diff).

## Status
Resolved (consensus: 3/3 agree; clarifications closed, brief_version 2 unchanged).
