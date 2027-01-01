# Руководства (Guides)

id: guide-index
title: Guide Index
Version: 0.3.2
Status: active
Abstraction: reference
changelog-path: CHANGELOGS/guide-index.changes.md

---

## Назначение

Это дерево — человекочитаемые руководства (guides) проекта Консилиум на русском
языке. Модель **Spec + Guide** (консенсус `sess-doc-redesign-spec-guide`,
2026-11-27): формальные спецификации живут в `docs/spec/` (английский, источник
истины), а руководства — здесь. Guide НЕ является переводом spec: он опирается
на спецификации через закреплённые версии `spec_refs` и добавляет человеческий
контекст — сценарии, принципы, пошаговые HOWTO.

Язык определяется деревом: `docs/spec/` → английский, `docs/guide/` → русский
(the language policy in `boundary:documentation-rules`). Guide никогда не переопределяет spec
(правила приоритета в `boundary:documentation-rules`, уровень приоритета 1).

## Карта руководств

| Guide | О чём | Статус |
|-------|-------|--------|
| [getting-started](getting-started/index.md) | Что такое Консилиум, первые шаги оператора | active |
| [session-scenarios](session-scenarios/index.md) | Типовые сценарии сессий (Simple, Extended, Escalation, Clarification Round, Project-Wide Finding) | active |
| [architecture-principles](architecture-principles/index.md) | Слои 0/1/2 для человека: зачем три слоя, что где живёт | active |
| [operator-workflow](operator-workflow/index.md) | Пошаговый HOWTO: от формулировки задачи до принятия консенсуса | active |
| [troubleshooting](troubleshooting/index.md) | Типовые ошибки: invalid scenario preview, blocked-escalation, guide-stale, audit findings | active |
| [version-workflow](version-workflow/index.md) | Цикл разработки регламента: workspace, пины, драфты, rehearsal, gate, switch-over | active |

## Где формальные правила

Протоколы, фазы, форматы и инварианты — в `docs/spec/` (английский). Канонические
определения доменных терминов — `docs/spec/glossary/index.md`; русские
эквиваленты глоссария — единственный источник терминологии для этого дерева
(глоссарий и правила терминологии в `boundary:documentation-rules`).

## История

Прежние русские зеркала спецификаций (`docs/ru/`, модель 1:1 EN↔RU-перевода)
выведены из эксплуатации и сохранены как история в `docs/archive/ru-legacy/`.

---

*Руководства дерева `docs/guide/` (русский), модель Spec + Guide (консенсус
`sess-doc-redesign-spec-guide`). Guide не переопределяет spec; терминография —
по русским эквивалентам глоссария.*
