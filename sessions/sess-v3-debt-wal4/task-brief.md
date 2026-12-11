# Session Task Brief — sess-v3-debt-wal4

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine/v2.0.0
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-wal4

### Session Goal

Выбрать план закрытия WIP Debt task #4 (wal-vs-guard legacy sessions): способ устранения
24 medium-находок на легаси-сессиях (exemption-предикат / frozen-set / lifecycle-релокация /
accept-as-is) и объём changeset'а. Сессия выбирает план, не пишет код.

### Verified Facts (фактчекинг оркестратора, 2026-12-02)

1. Замер: `check_all.py --rule wal-vs-guard` = ровно 24 medium, все — `sessions/*/task-brief.md`
   без `wal.jsonl`. Все 24 директории — завершенные сессии (consensus-doc присутствует;
   выборка проверена). `wal.jsonl` есть только у 7 post-R3 сессий (все чисты).
2. **Вариант (a) из WIP («bulk-create wal.jsonl с `type: pre-r3-annotation`») не достигает
   acceptance criterion:** предикат `check_wal_vs_guard` (tools/check_all.py L2269) требует
   пару записей `transition: starter-ritual` со `status: pre`/`post`; произвольная
   annotation-запись её не удовлетворяет — finding остаётся (меняется только текст
   «has no starter-ritual transition recorded»). additionally: контракт записи
   (`draft/index.md` §WAL/Atomicity) жёстко задан `{sequence_id, transition, status, ts}` —
   запись с полем `type:` вне схемы будет молча выброшена crash-resume парсером
   (`_parse_wal_lines` skip-unparseable). Единственный способ заглушить finding вариантом (a) —
   ретро-синтез pre/post пары с backdated ts = **фабрификация трейса стража**
   (класс нарушения «no backdating»; прецедент hash-fabrication guard, BLG-sess-v3--4).
   WIP-формулировка (a) подлежит аннотации как falsified (прецедент: task #2 locus-falsified).
3. Реальные кандидаты (после фальсификации (a)):
   - **(b1) marker-file exemption:** `.pre-r3-exempt` в директориях сессий; предикат чисто
     файловый. Цена: 24 ручных маркера + новый filename-контракт (prose-контракт в
     tools/README §1.7) + surface для future abuse («заложить маркер новой сессии»).
   - **(b2) git-cutoff exemption:** «директория predates cutoff commit d018a54» — привносит
     git-зависимость в `check_all.py` (проверено: сейчас git/subprocess не импортируются),
     новый failure mode вне git-окружения, стоимость запуска.
   - **(b3) frozen module-level set:** закрытый список 24 легаси-ID в `check_all.py`
     (прецедент `_KNOWN_PIN_ALIASES` из только что приземлённой rule `brief-header`).
     Корпус закрыт: guard жив с 2026-12-01 (3f1fa67), все новые сессии несут ритуал;
     set не растёт. 0 нового corpus-surface.
   - **(c) accept-as-is:** признать 24 medium «expected findings» (прецедент expected-corpus
     note в приёмке `brief-header`), пометка в WIP/README; 0 кода, шум остаётся в общем
     аудите (сейчас общий аудит ~90 findings).
   - **(d) lifecycle-релокация:** engine §Session workspace lifecycle предписывает
     завершенные retained-сессии переносить в `archive/sessions/`; guard сканирует только
     `sessions/`. findings гасятся без кода. Цена: git mv 24 директорий; риск для
     link-integrity (проверено: имена легаси-сессий упоминаются в `docs/spec/archive/`;
     link-guard отреагирует или нет — требует проверки вChangeset); precedent:
     `sess-v3-debt-fix4` уже продублирован в `archive/sessions/`.
4. Нормативные ограничения: OP-3 commit-audit (откат = контроль, не гейтинг); Maximum
   simplicity; `fallback/` заморожен (§1.5); R3 guard — advisory medium (REC-4,
   consensus sess-v3-r3-guard-rails); exemption НЕ должна ослаблять предикат для
   post-R3 сессий (иначе guard вырождается).
5. Связанный backlog item «advisory wal-vs-inventory tooling» (WIP line 35, отдельный
   changeset) — переживает выбранный план или закрывается им; маршрутизация решает
   консенсус.

### Focus Areas
- Какой способ устраняет легаси-шум, не ослабляя предикат для живых сессий и не вводя
  фабрикации трейсов.
- Новый surface (marker-file, git-dep) vs закрытый корпус (frozen-set) vs 0-код (accept/relocate).
- Судьба связанного backlog wal-vs-inventory item при каждом варианте.
- Переформулировка acceptance criterion task #4 (нынешняя писалась под живые (a)/(b)).

### Questionnaire per Role

**Architect:**
- Q1: Место легаси-исключения: модульный frozen-set в check_all.py, внешний marker-file,
  или внеpredikata (lifecycle-релокация)? Что не создаёт второго источника истины?
- Q2: Если exemption — как гарантировать, что предикат остаётся строгим для post-R3?

**Reliability & Security Specialist:**
- Q1: Какой из вариантов нельзя обойти/злоупотребить future-сессией (заложить маркер,
  добавить ID в set)? Нужен ли guard «set не растёт»?
- Q2: Accept-as-is: остаётся ли сигнал «тихо пропущенный ритуал» различимым в шуме 24 medium?

**Human-Centric Designer:**
- Q1: Какой план минимизирует будущие касания solo-оператора (один commit vs ритуал маркеров)?
- Q2: Как закрыть WIP-пункт, чтобы читатель не унаследовал falsified вариант (a) как живую опцию?

**Operations Engineer:**
- Q1: Операционная стоимость: 24 git mv vs ~20 строк exemption vs 0 — что дороже в окне приёмки?
- Q2: Судьба backlog wal-vs-inventory item при (b3)/(c)/(d)?

### Output Limits
- Maximum findings per role: **5**
- Maximum recommendations per role: **3**
- Maximum open questions per role: **2**
- Total output: **~120 lines** — shorter is acceptable.

### Expected Discussion Rounds
- **1 round** (до 2 при необходимости)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** false (advisory analyzer опущен, операторский lightweight-протокол,
  прецедент sess-v3-debt-sel5 / sess-v3-debt-tests)
- **enable_clarification_pass:** true
- **ca3_skipped:** true
- **ca3_skip_reason:** operator (лёгкий протокол; уточнения через Post-Council Clarifications)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: развилки плана закрытия одной debt-задачи; чтение нескольких файлов, без нового
компонента, обратимо.

### Analyzer Artifacts

- CA-3 signals вместо analyzer: см. ca3-clarify.jsonl

### Extended Role List

- Operations Engineer (production-readiness аудита, стоимость приёмки; прецедент debt-sel5)

### Subjects

- `SUBJ-001`: способ закрытия легаси-находок (b1/b2/b3/c/d)
- `SUBJ-002`: форма и границы exemption-предиката (если exemption выбран)
- `SUBJ-003`: объём и маршрут changeset'а (rule-код vs только prose/lifecycle; связь с
  backlog wal-vs-inventory item)
- `SUBJ-004`: маршрутизация falsified-формулировки (a) в WIP/backlog-текстах
