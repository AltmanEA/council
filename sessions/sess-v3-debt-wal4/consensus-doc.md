# Consensus Document — sess-v3-debt-wal4

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine/v2.0.0
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-wal4

## Decision

Закрытие WIP Debt task #4 (wal-vs-guard legacy sessions) вариантом **(d) lifecycle-релокация**
(git mv 24 легаси-директорий `sessions/` → `archive/sessions/`), без изменения предиката
`check_wal_vs_guard`. Итог ролей: 3/4 agree на (d) (Architect, Reliability & Security,
Operations Engineer), 1 concerns→reservation (Human-Centric Designer,reservation за (b3)).
Протокол: lightweight (CA-3 skip по операторскому решению), 1 раунд обсуждения.

### Обоснование выбора (d) vs (b3)

Развилка (b3 frozen-set) vs (d relocation) разрешилась в пользу (d) по аргументу
интегритета стража (RelSec, решающий разворот раунда 1):

- **(d) не трогает предикат вообще** → ноль surface для future-модификации guard'а;
  векторы b1 (marker-file fabrication) и b2 (git-dep failure mode) уничтожаются
  *архитектурно*, а не процедурно; нет растущего corpus-surface (в отличие от frozen-set).
- Реализует **существующий контракт** engine §Session workspace lifecycle (завершённые
  retained-сессии → `archive/sessions/`); guard уже сканирует только `sessions/`
  (`_brief_files_under_sessions`, check_all.py L1917–1939).
- `archive/sessions/` уже содержит прецеденты дублирования (≥5 идентичных пар), что
  подтверждает консистентность практики.
- (b3) отклонён как второй источник истины: конечный корпус из 24 ID дублируется между ФС
  и кодом; прецедент `_KNOWN_PIN_ALIASES` применим к бесконечному словарю алиасов, а не к
  фиксированному корпусу. Immutability-guard (frozenset + approve-to-change) смягчает, но не
  устраняет риск рассинхронизации (Architect SUBJ-002, остаётся concerns против b3).

Отклонённые варианты: **(a)** bulk-create wal.jsonl — falsified (см. ниже); **(b1)**
marker-file — fabrication vector (RelSec high); **(b2)** git-cutoff — новый failure mode
вне git; **(c)** accept-as-is — «сигнал тонет» в 24/90 medium (~27%), маскирует реальные
находки.

### SUBJ-001 — способ закрытия
Принят **(d) relocation**. Предикат `check_wal_vs_guard` НЕ изменяется (строг для всех
live-сессий в `sessions/`).

### SUBJ-002 — форма exemption
**N/A при (d)**: легаси исключается из scan-scope архитектурно (переносом из-под
сканируемого корня), дополнительный predicate не вводится. Резервация HCD (b3 самодокументируемый
module-level exemption) зафиксирована как меньшинство; принята альтернатива (d).

### SUBJ-003 — объём и маршрут changeset'а
Changeset приземления (**не** в этой сессии; требует операторского Approve по §2):

1. **Implementation-files commit** (вне Documenter scope, пишет оркестратор):
   - 24 × `git mv sessions/<id>/ archive/sessions/<id>/` (список — 24 finding'а
     `check_all.py --rule wal-vs-guard`).
   - Атрибуция acceptance: «guard сканирует только `sessions/`; relocation в `archive/` —
     реализация engine §Session workspace lifecycle».
2. **ADR provenance-правка** (Documenter scope, `docs/spec/planned-architecture/decisions/index.md`
   — manifest-tracked → через Documentation Worker + Approve): 3 prose-пути
   `sessions/{p3-operator-surface-impl-plan, sess-operator-surface-split,
   sess-solo-operator-activation}/consensus-doc.md` в ADR-015/016/017. Фактчекинг: это
   provenance-цитаты (колонка «evidence»), НЕ content-зависимости; 016/017 описывают
   уже удалённый documenter-service/Operator-Surface subsystem. Решение: переписать на
   `archive/sessions/<id>/consensus-doc.md` (сохраняет исторический provenance, путь
   остаётся в git-истории). link-integrity guard (`_LINK_DOC_PATH_RE`) `sessions/`-пути не
   флагает — правка ручная, guard не блокирует и не требует.
   *Два коммита (implementation vs Documenter-prose) разделены по §2 single-commit invariant.*
3. **WIP.md** (implementation file, оркестратор): task #4 → `[x]` + archived-строка;
   аннотация falsified (a); disposition wal-vs-inventory (см. SUBJ-004/action items).

### SUBJ-004 — маршрутизация falsified-формулировки (a)
Вариант (a) «bulk-create wal.jsonl с `type: pre-r3-annotation`» **falsified** и удаляется из
WIP как живая опция (прецедент truthful-replacement, sess-v3-debt-sel5 #2). Rationale
аннотации: «не достигает acceptance — предикат требует пару `transition: starter-ritual,
status: pre|post`; запись с `type:` вне схемы silently drop'ается `_parse_wal_lines`
(check_all.py L2252–2266); единственная заглушка = ретро-синтез pre/post = фабрикация трейса
стража (запрещено, прецедент hash-fabrication BLG-sess-v3--4)».

## Open Questions
- Нет блокирующих. (Разрешены в ходе сессии: link-integrity-поведение guard'а; provenance vs
  content характер ADR-ссылок; git-независимость check_all.py.)

## Action Items
- `scope: task` — Приземлить changeset (d) после операторского Approve (два коммита:
  implementation git mv + Documenter ADR-provenance; затем WIP-обновление в составе
  implementation-коммита по §1.9).
- `scope: task` — WIP wal-vs-inventory item (line ~35): **superseded** при (d) (guard
  сканирует только `sessions/`; после relocation inventory ≡ scan-target, отдельный tooling
  redundancy). WIP-only item, правка аннотации оркестратором (не backlog-file).
- `scope: project` — нет (находки этого класса уже учтены; promotion gate 0/3).

## Reservations
- **Human-Centric Designer (minority):** предпочитала (b3) frozen-set (минимальный будущий
  touch, самодокументируемость exemption). Принята (d); reservation не блокирует (d дешевле и
  при приземлении, и по sustained toil — Ops таблица; dead ADR-пути связаны=3 и правятся).

## Post-Council Clarifications
- **Q1 (Operations Engineer)** — «codify scan-only-`sessions/` + relocation-closure invariant
  as explicit tools/README prose row, or rely on engine §Session workspace lifecycle?» →
  **Ответ оператора: (b)** — отдельный правочный коммит в `tools/README.md` НЕ нужен; регламента
  движка (§Session workspace lifecycle) достаточно. Effect: no-action; follow-up prose-commit
  не создаётся. Противоречий с принятым решением нет (решение (d) опирается на тот же
  engine-lifecycle контракт). `answers.md` (round 1). Learning round не требуется (позиции
  ролей не меняются).

## Footer
- Протокол: lightweight (CA-3 `ca3_skipped: true · operator`), Phase 1→3 (1 раунд)→4→5→
  Post-Council Clarifications.
- Итог статусов: agree ×3 (Architect, RelSec, Ops), concerns/reservation ×1 (HCD). No blocks,
  no escalations. No critical downgrades.
- Clarifications: answered 1 (Q1=b), dismissed 0, unresolved-archived 0.
- Итоговый статус: **Resolved**. Приземлено коммитом `eb2cce6` (single-commit invariant);
  acceptance: wal-vs-guard 24→0, total audit 90→66, suite 986 passed / 28 skipped.
- Cross-session findings: — No cross-session findings.
