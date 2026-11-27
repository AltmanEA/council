# Руководства (Guides)

id: guide-index
title: Guide Index
Version: 0.1.0
Status: draft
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
(`documentation-rules` §3). Guide никогда не переопределяет spec
(`documentation-rules` §2.7, уровень приоритета 1).

## Карта руководств

| Guide | О чём | Статус |
|-------|-------|--------|
| [getting-started](getting-started/index.md) | Что такое Консилиум, первые шаги оператора | draft |
| `session-scenarios` | Типовые сценарии сессий (Simple, Extended, Escalation, Clarification Round, Project-Wide Finding) | `[COMING]` (M3) |
| `architecture-principles` | Слои 0/1/2 для человека: зачем три слоя, что где живёт | `[COMING]` (M3) |
| `operator-workflow` | Пошаговый HOWTO: от формулировки задачи до принятия консенсуса | `[COMING]` (M3) |
| `troubleshooting` | Типовые ошибки: invalid scenario preview, blocked-escalation, drift, audit findings | `[COMING]` (M3) |

## Где формальные правила

Протоколы, фазы, форматы и инварианты — в `docs/spec/` (английский). Канонические
определения доменных терминов — `docs/spec/glossary/index.md`; русские
эквиваленты глоссария — единственный источник терминологии для этого дерева
(`documentation-rules` §4).

## История

Прежние русские зеркала спецификаций (`docs/ru/`, модель 1:1 EN↔RU-перевода)
выведены из эксплуатации и сохранены как история в `docs/archive/ru-legacy/`.

---

*Черновик переходного периода (миграция M2); наполнение guide-дерева — этап M3.*
