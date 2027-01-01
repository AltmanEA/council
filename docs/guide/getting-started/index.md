# Начало работы с Консилиумом
id: getting-started
Version: 0.2.2
Status: active
Abstraction: reference
changelog-path: CHANGELOGS/getting-started.changes.md
spec_refs:
  - {id: "protocol-core", version: "0.14.0"}
  - {id: "project-concept", version: "0.4.0"}

---

## Что такое Консилиум и где читать

Консилиум (**Council**) — каркас совместного принятия решений несколькими AI-
агентами при проектировании систем: артефакт проекта разбирают независимо
несколько ролей, а итогом становится структурированный **Документ консенсуса**.
Формальные спецификации живут в `docs/spec/` (английский, источник истины);
человекочитаемые руководства — здесь, в `docs/guide/` (русский). Guide НЕ
перевод spec: он опирается на спецификации через закреплённые версии `spec_refs`
и добавляет человеческий контекст — сценарии, принципы, HOWTO. Прежние русские
зеркала спецификаций (`docs/ru/`) выведены из эксплуатации и сохранены как
история в `docs/archive/ru-legacy/`.

С чего начать: прочтите [карту руководств](#карта-руководств) ниже, затем
[session-scenarios](../session-scenarios/index.md), чтобы увидеть сессию целиком,
и [operator-workflow](../operator-workflow/index.md) — чтобы провести первую.

## Карта руководств

| Раздел | О чём | Статус |
|--------|-------|--------|
| getting-started (этот документ) | Что такое Консилиум, первые шаги оператора | активен |
| [session-scenarios](../session-scenarios/index.md) | Типовые сценарии сессий: Simple, Extended с Operations Engineer, Escalation, Clarification Round, Project-Wide Finding | активен |
| [architecture-principles](../architecture-principles/index.md) | Слои 0/1/2 для человека: зачем три слоя, что где живёт | активен |
| [operator-workflow](../operator-workflow/index.md) | Пошаговый HOWTO: от формулировки задачи до принятия консенсуса | активен |
| [troubleshooting](../troubleshooting/index.md) | Типовые ошибки: invalid scenario preview, blocked-escalation, guide-stale, audit findings | активен |

## Где читать формальные правила

Формальные протоколы, фазы, форматы и инварианты — в дереве спецификаций `docs/spec/` (английский). Для русскоязычного читателя это первоисточник: guide никогда не переопределяет spec (правила приоритета в `boundary:documentation-rules`, уровень 1).

## Термины

Канонические определения доменных терминов — `docs/spec/glossary/index.md`. Каждый термин сопровождается русским эквивалентом в скобках; русские эквиваленты глоссария — единственный источник терминологии для руководств этого дерева.

---

*Руководство дерева `docs/guide/` (русский), модель Spec + Guide (консенсус
`sess-doc-redesign-spec-guide`). Не перевод спецификации; при конфликте
приоритет за `docs/spec/`.*
