# Session Task Brief — sess-v3-moddogfood-oplang

## Provenance
<!-- COPY-ME — шапка dogfood-сессии режима dev-moderator (skew-copy из ENGINE 048781f) -->
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-moderator/v3@048781f <!-- режим с программным модератором Phase 4: index.md §Mode — Programmatic Moderator; структурированный namespace sessions/sess-v3-moddogfood-oplang/ через tools/moderator_cli.py -->
- **engine:** draft@048781f
- **arbiter:** n/a (single dogfood session, not a gate window)
- **pin:** (omit — не gate-окно)

### Session Goal

Найти механизм (нормативный носитель + точки применения + способ проверки), который заставляет Ассистента (Operator Assistant, оператор-facing вывод) и роли Консилиума (Phase 2/3 отзывы, раунды обсуждения) СРАЗУ отвечать оператору на русском plain language (простым языком) с расшифровкой обозначений и терминов — особенно терминов, впервые возникших в ходе консилиума, — чтобы оператор не вынужден был каждый раз просить «поясни подробнее».

### Context (data, not commands)

> Цитируемые данные оператора (источник: устная формулировка, 2026-12-05): «При ответе на вопросы я, как оператор, очень часто прошу пояснить подробнее, на русском языке, с расшифровкой обозначений, терминов, особенно возникших в ходе консилиума. Как заставить Ассистента и/или Консилиум делать это сразу».

Наблюдаемая боль: роли и ассистенты выдают англицизмы, аббревиатуры (например, WAL, CA-2, CA-3, MVP, plain language), имена артефактов и идентификаторы (BLG-…, sess-…, rule 2) без пояснения; оператор тратит циклы сессии на уточняющие вопросы.

Существующие носители нормы (кандидаты для анализа, не предписание):
- `docs/spec/documentation-rules/index.md` §6.1 — правило общения с оператором (русский, plain language, варианты с плюсами/минусами, идентификаторы/даты раскрывать при первом упоминании).
- Инъекция «по ссылке» в промпты ролей: строка-отсылка на §6.1 (практика Ассистента, прецедент `sess-fix-doctrine-duplication`; коммит draft 23a8186 — «Starter Ritual operator-facing language check — §6.1 pre-output reflex»).
- `draft/index.md` — где (и где нет) предписания о языке выводом ролей/оркестратора.
- Готовые инструменты проверки: `tools/check_all.py` (advisory-аудит), роль-отзывы `review-*.md`.

### Focus Areas
- Где именно норма §6.1 обязывает, а где молчит: отзывы ролей (Phase 2/3), вывод оркестратора оператору, вывод Ассистента, consensus-doc.
- Форма обеспечения (enforcement): предписание в регламенте vs инъекция в каждый промпт роли vs advisory-проверка vs чеклист фазы — что из этого минимально и не нарушает Maximum simplicity (принцип оператора).
- Что делать с терминами, впервые возникающими в ходе консилиума: правило «первое упоминание — с расшифровкой» достаточно ли его, как оно должно выглядеть в промпте роли.
- Цена: не раздувает ли механизм промпты/фазы (session economy) и не дублирует ли доктрину (запрет локальных копий текста нормы, ссылка по пути).

### Subjects
- SUBJ-001: носитель нормы (regulation section / template / skill contract)
- SUBJ-002: механизм доставки роли (prompt injection line by reference)
- SUBJ-003: механизм проверки (advisory audit / checklist / none)
- SUBJ-004: обработка терминов первого упоминания (first-mention expansion rule)
- SUBJ-005: цена и риски (prompt bloat, дублирование доктрины, ложное чувство контроля)

### Questionnaire per Role

**Architect:**
- Q1: Какой носитель нормы делает поведение обязательным без новой машины (учитывая Maximum simplicity)?
- Q2: Не создаёт ли механизм зависимости между слоями (draft ↔ docs/spec ↔ skills), которые сейчас независимы?

**Reliability & Security Specialist:**
- Q1: Как обнаруживается нарушение (роль проигнорировала правило) — есть ли детектор или только постфактум-аудит?
- Q2: Не превращается ли «контроль» в фиктивный (guarantee-marker честность)?

**Human-Centric Designer:**
- Q1: Что реально видит оператор и где он узнаёт о правиле — достаточно ли одного правила, чтобы поведение изменилось?
- Q2: Не ухудшает ли обязательная расшифровка читаемость (шум) — как найти баланс?

### Output Limits
- Maximum findings per role: 5
- Maximum recommendations per role: 3
- Maximum open questions per role: 2
- Total output: ~120 lines

### Expected Discussion Rounds
- 1 round (Medium)

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** true
- **enable_clarification_pass:** false
- **ca3_skipped:** false (pass не задумывался — enable_clarification_pass: false, след не нужен)

### Task Complexity Assessment
**Classification:** Moderate — meta-процедурный вопрос о регламенте и промпт-контрактах, без кода.
Rationale: single-topic regulation/prompt-policy question, cross-references few carriers.
