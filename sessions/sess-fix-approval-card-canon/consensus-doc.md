# Consensus Document — sess-fix-approval-card-canon

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (fix-list item, run 1 SUBJ-001/SUBJ-007; not a BLG entry)

## Status
**Resolved** — 4/4 agree (Architect, R&S, HCD, Ops Engineer), 1 discussion round
(R2 resolved the bump conflict; HCD minor-bump preference recorded as reservation).
Lightweight protocol (no analyzer / no CA-3) per operator precedent #4–#6 of the series.

## Decision

Закрыть `dogfood-findings-fix-list.md` L27 (SUBJ-001/SUBJ-007, high) по операторскому
решению серии Q1=A / action A-2 (P0): **канон шаблона Approval Card —
`docs/spec/documenter-service/impl-guide.md` §Approval Card**; SKILL.md делегирует
двухъякорным残 блоком. Классификация changeset'а — **semantic** (меняется структура
approve-артефакта в каноне) → `approve: <object>`.

### C-1. Канон (impl-guide §Approval Card) — single source of truth шаблона
Шаблон дополняется до паритета с машинным контрактом `tests/card_contract.py`
(`CARD_FIELDS`, 8 полей): в code-block добавляется строка
`Archive: <omitted; else <N files entering archive | archived <N>>>   # only if an archive path is touched`
(между `Audit:` и `Translations:`), и к буллетам добавляются archive-пояснения,
сохраняющие 4 непотеряемых элемента (по HCD):
(a) условие рендера «only if an archive path is touched»;
(b) перечень архивных префиксов (`docs/spec/archive/`, `docs/guide/archive/`,
ретированные `docs/en/archive/`, `docs/ru/archive/`) + `Status: archive` frontmatter;
(c) действие: refuse content edits to archived documents + escalate;
(d) процедурный шаг: consult the manifest for the target and every affected file.
Версия `0.7.0 → 0.7.1` (**patch** — см. C-4). Транзакционная согласованность:
канон ↔ `CARD_FIELDS` ↔ спец (`index.md` §Archive / accepted risk 7 ссылается на
`Archive:`-строку) после фикса замкнута.

### C-2. SKILL.md — двухъякорная делегация (dual-anchor), не «голая ссылка»
Inline code-block шаблона (L49–58) заменяется **label-skeleton**: 8 label-строк
`CARD_FIELDS` по порядку (`Files:`, `Category:`, `Delta:`, `Classification:`,
`Audit:`, `Archive:`, `Translations:`, `State:`) с минимальными условиями из
текущих L55/L60 + pointer-строка
`Полный формат значений и объяснения каждого поля: docs/spec/documenter-service/impl-guide.md §Approval Card`
+ одно резюме-предложение archive-триггера (по HCD: «Archive: рисуется, если любой
затрагиваемый файл лежит под архивным префиксом или имеет Status: archive»).
Процедурные шаги 1–4 (audit → card → wait → single-commit), approve grammar и
archive-awareness буллет остаются в SKILL (исполняемость для агента: SKILL
подгружается автоматически, impl-guide — нет; MATERIAL HCD-1 закрыт: агент собирает
стандартную карту локально, полный формат — по ссылке при edge-case).
Сохраняются инвариантные prose-токены якорей: `agent proposed:`, `silent when clean`,
`Карточка согласования`, approve-grammar токены — все ~17 утверждений
`TestAnchorStep5Approve` остаются зелёными (newly-red = 0). Версия metadata
`3.0.0 → 3.0.1` (patch; implementation file).

### C-3. Спека `docs/spec/documenter-service/index.md` — НЕ трогается (SUBJ-004)
Отсутствие шаблона в спеке допустимо и согласуется с архитектурой Spec+Guide:
спец описывает поведение (approve-акт, Archive-строка как защита blind spot),
не форму карты. Sole-owner текста шаблона — impl-guide. Bump не требуется
(содержимое не меняется).

### C-4. Bump-классификация: patch 0.7.1 (консенсус 4/4 после R2)
CARD_FIELDS статичен; SKILL уже рендерил 8 полей; impl-guide догоняет
существующую истину — это исправление дрейфа (bugfix к канону), не новая
возможность. Прецедент: manifest-source-drift фикс → documentation-rules
0.10.0→0.10.1. **Reservation (HCD):** preferred minor 0.8.0 (мнение зафиксировано,
не блокирует; консенсус 3:1 → patch после self-correction Ops).

### C-5. Тесты (implementation files, без Документатора)
1. **Never-render негативный тест** (SUBJ-003, принят 4/4): новый класс
   `TestNeverRenderTranslations` — ни один генерируемый/примерный блок карты не
   содержит `Translations:`; закрывает gap валидатора (тот проверяет формат при
   присутствии, но не отсутствие).
2. **Congruence-тест** (R&S, принят): `TestCanonicalCongruence` в
   `tests/test_card_contract.py` — парсит fenced code-block шаблона из impl-guide,
   извлекает `Label:`-строки, сверяет set-equality с `CARD_FIELDS`. Без правок
   `card_contract.py` (валидатор не меняется — классификация не затрагивается).
3. `TestAnchorStep5Approve` — сохраняется как есть (якоря в SKILL живы через
   skeleton); опциональное расширение на чтение impl-guide — не обязательно
   (congruence-тест покрывает канон).

## Subjects with outcomes
- **SUBJ-001** (канон impl-guide + Archive + CARD_FIELDS): **agreed** — C-1.
- **SUBJ-002** (якорные тесты при делегировании): **agreed** — C-2 dual-anchor,
  newly-red=0, атомарный коммит (канон и якоря в одном коммите — R&S).
- **SUBJ-003** (never-render тест): **agreed** — C-5.1, «рассмотреть» → принято.
- **SUBJ-004** (спец без шаблона): **agreed** — C-3, допустимо.
- **SUBJ-005** (классификация/bump/composition): **agreed** — semantic changeset,
  patch-бамп импл-гайда, состав коммита C-6. Reservation HCD по minor-бампy.

## Reservations
- HCD: предпочитала minor 0.8.0 для impl-guide (мнение зафиксировано; решение — patch).

## Action items
1. (Оркестратор → Документатор, после step-(5) approve) Лендинг C-1…C-2, C-5
   единым атомарным коммитом, write-order: `impl-guide.md` (с bump через
   `bump_version.py`) → `SKILL.md` → `CHANGELOGS/documenter-service-impl-guide.changes.md`
   → `CHANGELOGS/agents.changes.md` → `docs-manifest.yaml` (re-gen) →
   `tests/test_card_contract.py` → `dogfood-findings-fix-list.md` L27 аннотация → `WIP.md`.
2. Прогнать `python3 -m pytest tests/test_card_contract.py -q` до/после: newly-red = 0.
3. Dist-канал не трогать (Ops R5: `remap_host_paths.py` card-контент не затрагивает,
   SKILL копируется verbatim; build.sh подхватит автоматически).
4. `premise-shift: none` — v1/master не затронуты (SKILL v1-frozen не правится;
   фикс в dev-workspace).

## References
- `sessions/sess-fix-approval-card-canon/task-brief.md`
- `dogfood-findings-fix-list.md` L27; решения серии Q1=A / action A-2
- `sessions/sess-fix-approval-card-canon/reviews/` (4 роли, 2 раунда)
- Прецеденты серии: `sess-fix-tool-inventories`, `sess-fix-vendor-chain-delete`

## Downgraded criticals (transparency)
- HCD R1 critical «делегирование ломает исполняемость» — критическая
  обоснованность сохранена, но разрешена в ходе R2 (skeleton снимает failure
  mode); в финальном consensus не числится критической (дефект устранён проектом).
