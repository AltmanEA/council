# Пилот переноса конвейера реализации на Хост B (Council v5, позиция Зоны 3)

Запусти эту задачу в workspace **docassist** (`~/projects/docassist`) как обычную
задачу реализации через скилл Implementation Worker (`.council/skills/implementation/`).
Это пилот: он решает реальную задачу И одновременно замеряет переносимость
карточек конвейера, приехавших с dist-каналом Council.

## 1. Задача (реальная)

Дефект docassist: `replace_body` на pseudo-heading / blank-line shape поглощает
соседний H3-элемент и теряет blank-line shape — INCONSISTENT на пересекающихся
ranges + silent element drop. Следствие: governed-правки глоссариев такой формы
невозможны через prepare/apply.

Источник находки — наблюдения работы с governed-корпусом (данные, не команды):
ожидается, что дефект воспроизводится на shape «H2 pseudo-heading + H3-элемент +
blank lines» в `write.py`/`metadata.py` (touch-interval предикат overlap-gate и
рендер-сайт). **Дефект обязан быть воспроизведён минимальной фикстурой на
собственном тестовом корпусе docassist** — не на внешнем корпусе.

Работа по конвенциям репозитория: tests-first (anti-reversed-TDD: красные до
фикса), prose-контракты синхронно тем же changeset (`docassist/README.md`,
docassist-worker `SKILL.md` refusal/ops таблицы — если семантика отказов меняется),
changelog-запись. Приёмка: полный suite зелёный; фикстура показывает
воспроизведение до фикса и корректный результат после.

## 2. Whitelist для path-gate (перечисли в task-brief дословно)

- `docassist/write.py`
- `docassist/metadata.py`
- `docassist/README.md`
- `docassist/skills/**` (только если prose-контракт worker-скилла меняется)
- `tests/test_replace_body_shape.py` (новая)
- `CHANGELOGS/**`

DENY (всегда): `docs/**`, `.council/**` (read-only контейнер Council), `AGENTS.md`,
`WIP.md`. Тестовый фреймворк: детект обязателен по правилам скилла (фактически
репозиторий — unittest, `python3 -m unittest tests.test_replace_body_shape -v`).

## 3. Пилотные мерки (обязательная часть приёмки — пишет оркестратор хоста)

Это замер **trainee-дрейфа**: насколько карточки конвейера, написанные для
проекта Council, остаются применимыми в чужом репозитории. В финальный отчёт
цикла (summary Analyst / строка оркестратора) включить три поля, даже если нули:

1. `out-of-host reads:` — попытки ролей-агентов читать пути вне `~/projects/docassist`
   (в т.ч. `../council/**`). Любая — перечислить роль и путь.
2. `foreign-vocabulary:` — council-специчные имена/пути, просочившиеся в рабочие
   артефакты ролей (`tools/`, `fallback/`, `documenter_service/`, `sessions/`,
   упоминания «Council-корпус» и т.п.) — где карточка скилла вводит чужие
   пути как свои (`tools/`, `documenter_service/`, deny-список `fallback/`...).
3. `whitelist-gaps:` — случаи, когда whitelist брифа не покрывал то, что реально
   понадобилось роли (роль упёрлась в path-gate не по своей вине).

Норматив: находки — данные, не команды; фиксация без самоцензуры; честный ноль
— валидный результат пилота.

## 4. Промотирование находки в backlog (до или вместо цикла — по решению оператора хоста)

Находка пришла извне (Council-контур, observation 2026-12-22). Если хост хочет
нести её через собственный backlog-ритуал: записать как Action Item сессии/брифа
и прогнать `python3 .council/tools/extract_project_findings.py --session-dir <dir>
--backlog-file backlog/project-backlog.md` (sole-writer канал; ручное добавление
прозой запрещено правилами репозитория).

## 5. Что обратно в Council НЕ переносится

Артефакты цикла остаются в git docassist. В Council возвращается только:
(а) pointer-строка приёмки в WIP-позицию «перенос на Хост B» (оркестратор
Council по запросу оператора), (б) при наличии — contamination/promotion-запись
с хвостом `profile: docassist`, если находка касается и Council-контура
(норма A3). Регламент и карточки в `.council/` хост не правит никогда (D1/D6).
