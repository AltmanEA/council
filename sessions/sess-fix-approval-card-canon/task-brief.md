# Session Task Brief — Fix-list L27: Approval Card canon across three documents (SUBJ-001/SUBJ-007 run 1; fix-list L27)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (fix-list item, run 1 SUBJ-001/SUBJ-007; not a BLG entry)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L27 (SUBJ-001/SUBJ-007, run 1, high):
шаблон Approval Card живёт в трёх документах в трёх вариантах. Операторское
решение серии Q1=A / action A-2 (P0) предписывает: **канон — `impl-guide.md`**
+ дописать буллеты с условным `Archive:`, SKILL.md делегирует одной
ссылкой-перекрёстом; рассмотреть never-render негативный тест. Консилиум
утверждает итоговый changeset и разрешает неоднозначные вопросы (Ambiguities).
Результат — changeset proposal; лендинг через операторское step-(5) approve
и Документатора (§2 write rule), один атомарный коммит.

## Background (verified at HEAD 5a5cf64, 2026-11-28 — claim-vs-truth сверено оркестратором)

Находка подтверждена буквально, все три варианта существуют:

1. **`.agents/skills/documentation/SKILL.md`** (implementation file, skill
   metadata version 3.0.0), §Step-(5) Approve L49–58: полный шаблон **8 полей**
   — `Files, Category, Delta, Classification, Audit, Archive, Translations, State`
   + буллеты-пояснения (L60: required-поля, Archive-условие, Translations
   retired, State), archive-awareness буллет (L61), pointer на машинный
   контракт (L62).
2. **`docs/spec/documenter-service/impl-guide.md`** 0.7.0 §Approval Card
   L97–122: шаблон **7 полей** — **без `Archive:`** строки; есть буллеты
   Classification/Audit/State и retired-примечание про Translations
   (L116–118), но нет archive-буллета. Spec `index.md` 2.1.0 ссылаются на
   `Archive:`-строку карты (L51 §Archive, L70 §Audit tool, L86 accepted risk 7),
   которой в канон-кандидате нет — **канон-кандидат расходится и со спекой,
   и с машинным контрактом**.
3. **`docs/spec/documenter-service/index.md`** (concept spec): шаблона нет
   вообще; только поведенческие упоминания карты (Archive-строка, approve-акт).

Дополнительные верифицированные факты:
- **Машинный контракт `tests/card_contract.py`** — `CARD_FIELDS` = 8 полей
  **с `Archive`** (L44–53), соответствует SKILL.md, НЕ соответствует impl-guide.
  `tests/test_card_contract.py` (917 стр.): §TestAnchorStep5Approve якорит
  метки `Files:`, `Category:`, `Delta:`, `Classification:`, `Audit:`, `Archive:`,
  `Translations:` **в секции Step-(5) файла SKILL.md**; §TestAnchorActiveContractVocabulary
  якорит vocabulary-токены всего SKILL.md.
- Тесты — implementation files (AGENTS.md §1.6), правятся без Документатора;
  правки `docs/spec/**` идут через Документатора после approve (§2 write rule).
- Precedent серии: фиксы L20/L21/L25/L26 и #4 шли **облегчённым протоколом**
  (4 Core роли, 1 раунд, без analyzer/CA-3, 4/4 agree) по операторскому
  прецеденту #4–#6; L18 шёл с CA-3 5/5.

## Focus Areas
- Куда переезжают якорные тесты при превращении SKILL.md в делегата (главный
  конфликт решения Q1=A с §TestAnchorStep5Approve).
- Состав канона в impl-guide: добавление `Archive:`-строки и archive-буллета;
  согласованность канона с `CARD_FIELDS` машинного контракта и со спекой.
- Объём делегирования SKILL.md: что обязан сохранить исполняющий агент в
  SKILL.md (procedure steps, approve grammar, archive-awareness), а что
  становится чистой ссылкой.
- never-render негативный тест: объект проверки (Translations/translation
  никогда не рендерятся в новых картах) и слой (проза vs валидатор vs оба).
- Судьба спеки: поведенческие ссылки без шаблона — допустимо ли (sole-source:
  шаблон только в impl-guide).

## Questionnaire per Role

**Architect:**
- Q1: Single source of truth после фикса — где именно живёт каждый из трёх
  слоёв карты (проза-шаблон, машинный контракт, поведенческие ссылки спеки)
  и какие стрелки зависимостей допустимы?
- Q2: При делегировании SKILL.md: как сохранить исполняемость процедуры для
  агента, читающего только SKILL (guide/spec могут не читаться в рантайме)?

**Reliability & Security Specialist:**
- Q1: Что ломается тихо, если якорные тесты переедут неверно (потеря guard
  над формой карты)? Какую regression-поверхность закрывает never-render тест?
- Q2: Archive-blind-spot defense (spec accepted risk 7) зависит от Archive-строки:
  не ослабнет ли защита после делегирования SKILL.md?

**Human-Centric Designer:**
- Q1: Насколько делегат-версия SKILL.md остаётся пригодной для агента-исполнителя
  (агент должен уметь собрать карту, не открывая impl-guide — или ссылка
  обязательна в процедуре)?
- Q2: Минимально достаточный текст буллетов об Archive-условии в каноне.

**Operations Engineer:**
- Q1: Точный список файлов changeset'а, порядок write (content → changelog →
  manifest), версии (classify_bump для docs/spec), и какие тесты обязаны
  остаться зелёными newly-red=0.
- Q2: Не задевает ли фикс dist-канал (dist/out содержит копию SKILL.md) и
  pre-commit hook grep-контракты?

## Subject List
- `SUBJ-001`: Канон шаблона — impl-guide как единственный владелец текста
  (Q1=A серии); добавление Archive-строки+буллета; согласование с CARD_FIELDS.
- `SUBJ-002`: Судьба §TestAnchorStep5Approve при делегировании SKILL.md —
  перенос якорей в impl-guide / сохранение минимальных якорей в SKILL / иное.
- `SUBJ-003`: never-render негативный тест — объект, слой, объём («рассмотреть»).
- `SUBJ-004`: Допустимость отсутствия шаблона в спеке (только поведенческие ссылки).
- `SUBJ-005`: Классификация mechanical/semantic, bump-уровни документов,
  синхронизация prose-контрактов (§1.7) и состав атомарного коммита.

## Output Limits
- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role — shorter is acceptable; brevity encouraged.

## Expected Discussion Rounds
- 1 round (ожидаемо; при конфликте равных — targeted resolution).

## Additional Context / Constraints
- Движок: `.engine/ab9ae1f/index.md` (v0.6.1, fallback-режим, оператор как
  Moderator). Режим lightweight: без analyzer/CA-3 (прецедент серии).
- В1/master не трогать (`premise-shift` оценить; v1 frozen).
- `premise-shift: none` ожидается (docs/spec + SKILL + tests, v1 не затронут);
  роль обязана верифицировать.
- Never-gating принципы серии: никаких новых блокирующих гейтов;
  Maximum simplicity.
- Правки `docs/**`, манифеста, `CHANGELOGS/` — только через Документатора
  после операторского approve; сессия производит только proposal.
- Файлы для чтения: `dogfood-findings-fix-list.md` (L27), `.agents/skills/documentation/SKILL.md` (§Step-(5) Approve), `docs/spec/documenter-service/impl-guide.md` (§Approval Card), `docs/spec/documenter-service/index.md` (§Archive, §Audit tool, accepted risks), `tests/card_contract.py`, `tests/test_card_contract.py` (§TestAnchorStep5Approve, §TestAnchorActiveContractVocabulary), `tools/README.md` (row check_all/tests), `docs/spec/documentation-rules/index.md` (§5.2 approve steps, §7 conventions).
