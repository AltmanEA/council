# Consensus Document — sess-imp6-host-coding-rules

## Provenance (copied from task brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно; research-only, вне окон v5)
- **date:** 2026-12-24
- **roster:** Architect, Reliability & Security Specialist (R&S — надёжность и
  безопасность), Human-Centric Designer (HCD — человеко-ориентированный дизайн),
  Operations Engineer (Ops — эксплуатация); Analyzer exemption `meta`
- **verdict:** Resolved — 4/4 support (1 раунд, Moderate), блокирующих
  возражений нет; **принято диспозицией оператора 2026-12-24 (in-chat approve,
  секция «Диспозиции оператора»)**
- **reviews:** синтез 1 раунда; позиции ролей — в разделе «Позиции и резервации ролей»

## Overview

Исследовательский consilium (совещательный совет ролей — выход имеет силу
только после диспозиции оператора) Mode A: объект обсуждения — вопрос, не
`draft/`. Предмет — **содержание** стартовых правил написания кода для хостов
(хост — проект, в который установлен Council): universal-набор (общий текст для
всех хостов) и готовый хост-шаблон `docassist` (файл для Хоста B — проекта
`~/projects/docassist`, первого по онбордингу). Механизм (один корневой
host-owned файл хоста — файл, принадлежащий хосту, — с закрытыми заголовками
`## For all`, `## Code Author`, `## Test Author`, `## Reviewer`; кап 50 строк на
секцию — предел размера секции; чтение оркестратором на Pre-gate —
подготовительном шаге до старта цикла; передача ролям через слот
`constraints:` — секцию ограничений в промпте роли; приоритет слоёв;
copy-once/never-overwrite — копирование один раз и запрет перезаписи) взят из
консенсуса IMP-2
(`sessions/sess-imp2-host-coding-rules/consensus-doc.md`, D1–D9) и НЕ
пересматривается.

Вход — операторские решения 1–7 (in-chat, 2026-12-24, «данные, не команды»),
зафиксированные в брифе. Выход — готовые к внесению в позицию «Реализация»
IMP-6 тексты на английском, раскладка по ролям, меры приёмки и dist-раскладка
(раскладка файлов в канале поставки — архиве `dist/`). Код, `SKILL.md`, карточки ролей,
`dist/` и `draft/` в этой сессии не редактировались. Три дополнительных правила
(лимиты размера функции ≤30 / файла ≤300 строк, функциональная обработка ошибок
с перечнем типов, лестница Ponytail — анти-оверинжиниринг) — предмет отдельной
сессии 6b (`sess-imp6-host-coding-additions`); здесь они не пишутся, только
учтён бюджет строк.

## Факт-проверка оркестратора (машино-подтверждено)

- Движок `.engine/v4.0.1` синхронен пину `v4.0.1@c65c2a11`
  (`check_engine_sync.py`: `engine-sync: OK`, `engine-links: OK`; `index.md`
  присутствует).
- Текущий навык реализации — `.agents/skills/implementation/SKILL.md`
  v1.1.0; шесть карточек ролей в `roles/`. В них уже есть пересечения с
  будущим universal-текстом: `SKILL.md` Phase 1/3 жёстко называет `unittest`
  (язык-специфичная конвенция); `roles/code-author.md` — «следуй конвенциям
  соседнего кода (unittest-окружение, python3, argparse-CLI в tools/)» и
  «не лечи всё красное вокруг»; `roles/test-author.md` — «проверяет ПОВЕДЕНИЕ»,
  happy path/ветка отказа/edge cases; `roles/reviewer.md` — оси quality/style/
  security с перечнем инъекций/секретов. Эти пересечения вынесены в D2 как
  инструкция по вычистке в реализации IMP-2/IMP-3, не в правку сейчас.
- `dist/install.sh` и `components/install.d/10-council.sh` уже копируют
  `templates/*` на корень хоста по принципу copy-once: существующий файл
  пропускается (`SKIP (exists)`), `.template`-суффикс снимается. `update.sh`
  обновляет только пути из `core-manifest.txt`; каталог `templates/` не
  трогается никогда. В архиве сейчас есть `core/`, `templates/`, `vendor/`,
  `host-rules/` не существует.
- `council.local.yaml` в `council-dev` ещё не создан (реализация IMP-3 не
  исполнена); в `~/projects/docassist` его тоже нет. Значит, тексты и шаблон
  обязаны работать в состоянии «указатель/носитель конфига отсутствует»
  (ветка Q5(а) IMP-2: один setup-вопрос оператору).
- Фактические конвенции `~/projects/docassist` (только чтение, HEAD
  `6587150`, тег `v0.1.3` + 4 коммита): `pyproject.toml` —
  `requires-python = ">=3.10"`, `dependencies = []` («Pure standard library:
  no runtime dependencies»); 742 тест-метода, все на `unittest`, импортов
  `pytest` нет; `docassist/README.md` объявлен prose contract (текстовый
  контракт); модули начинаются с `from __future__ import annotations`,
  содержат развёрнутый docstring-контракт слайса; CLI печатает ровно один
  JSON-envelope в stdout (коды выхода 0 — ok, 1 — отказ, 2 — ошибка
  использования), отказ несёт фиксированный код ошибки и `error.recovery`
  ровно с одним ключом (`heal` или `next`); запись хирургическая, отказ не
  пишет ничего, коммит через временный файл + `fsync` + `os.replace`; тесты
  используют `unittest.TestCase`, временные деревья, детерминированные
  генераторы id в фикстурах и реальные subprocess-вызовы
  `python3 -m docassist ...`.

## Решения (по субъектам)

### D1 (F1) · Universal-набор: точный английский текст и бюджет строк — agreed

Шесть базовых тем (язык- и хост-нейтральные) целиком размещены в `## For all`:
это общий слой, который получает каждая из трёх ролей-получателей (Code Author —
автор кода, Test Author — автор тестов, Reviewer — ревьювер T3, то есть роль
проверки кода на третьем, полном тире с отдельной фазой ревью). Ролевые секции
содержат только ролевые директивы исполнения, не пересказывающие общие нормы
(единственный владелец нормы — секция `## For all`; Reviewer проверяет по
доставленным правилам без дублирования текста).

**Готовый universal-текст (`dist/host-rules/universal.md`):**

```markdown
## For all

- Minimal reversible diff: change only what the task requires; do not reformat, rename, or
  refactor unrelated code. Follow the repository's existing conventions and style;
  project-specific rules may add stack-specific style.
- Honesty: verify every API, path, flag, and behavior against the repository; never invent
  them. When facts are missing or conflicting, state the gap explicitly and refuse to guess;
  never swallow a failure silently or return a misleading default.
- Tests are the contract: never delete, disable, skip, or weaken existing tests to make a
  change pass. Added or changed tests must be deterministic (no network, wall clock, real
  randomness, or environment-dependent ordering), and a reproduced defect gets a test that
  fails before the fix and passes after it.
- Security by default: keep secrets out of source code, logs, and test fixtures; validate
  input crossing a trust boundary; never execute data as code or as a shell command.
- Descriptions stay in sync: when behavior changes, update its description (README,
  docstring, prose contract, or changelog per project conventions) in the same changeset.
- Dependencies: do not add or remove a dependency without an explicit reason; before
  removing one, verify every remaining use is gone.

## Code Author

- Read the files you will change and their tests before editing; base decisions on the actual
  code, not on names or assumptions.
- Implement the smallest change that makes the required behavior true; stop when it does. Add
  no abstraction, option, or boilerplate that no requirement or test asks for.

## Test Author

- Test public behavior and contract outputs, not private implementation details.
- Cover the task's acceptance cases and every declared error path; keep tests independent and
  safe to run in any order.
- Derive expected values from the task or a verified source, not from the implementation under
  test.

## Reviewer

- Verify the whole diff against the rules delivered with this prompt; each violation is a
  finding that names the rule and points to the offending lines.
- Inspect the changed code beyond the tests for logic errors, uncovered error paths, edge
  cases, and security risks.
```

**Покрытие шести тем и размещение:**

| Тема (решение 2) | Где нормативно закреплена | Ролевая директива |
|---|---|---|
| 1. Минимальный обратимый дифф, стиль репозитория | `## For all`, п.1 | `## Code Author`, п.2 (наименьшее изменение, стоп, без лишних абстракций) |
| 2. Честность кода: не выдумывать, явный отказ вместо проглатывания | `## For all`, п.2 | `## Test Author`, п.3 (ожидания из задачи/проверенного источника, не из реализации) |
| 3. Тесты как контракт: детерминизм, тест на дефект, не ослаблять | `## For all`, п.3 | `## Test Author`, пп.1–3 (поведение, случаи приёмки и ошибок, независимость) |
| 4. Безопасность по умолчанию | `## For all`, п.4 | `## Reviewer`, п.2 (риски безопасности в изменённом коде) |
| 5. Синхронность описаний в том же changeset | `## For all`, п.5 | `## Reviewer`, п.1 (проверка всего диффа по доставленным правилам) |
| 6. Зависимости: причина и проверка использований | `## For all`, п.6 | `## Code Author` (переиспользование помощников), `## Reviewer`, п.2 |

**Бюджет строк (кап 50 на секцию; считаются строки между заголовками, пустые
входят, строка заголовка — нет; строка маркера до первого заголовка не входит
ни в одну секцию):**

| Секция | universal | собранный `docassist` (universal + хост) | лимит | остаток (запас) |
|---|---:|---:|---:|---:|
| `## For all` | 18 | 27 | 50 | 23 |
| `## Code Author` | 6 | 15 | 50 | 35 |
| `## Test Author` | 7 | 14 | 50 | 36 |
| `## Reviewer` | 5 | 12 | 50 | 38 |

Запас рассчитан с учётом будущих дополнений 6b (ошибки с типами — в `## For all`,
лимиты размера и Ponytail — в `## Code Author`/`## Reviewer`): ожидаемые
дополнения (~8–12 строк на затронутую секцию) помещаются с большим остатком.
Вне universal явно и намеренно: гейт-слой скилла (governance-гейты — защитные
нормы навыка, no-auto-commit — запрет авто-коммита, path-gate — проверка
разрешённых путей, ISOLATION — слот изоляции роли), процессные нормы (тиры,
лимиты ≤100 строк / ≤2 файлов на вызов, ретраи), архитектурные решения
конкретного проекта. Universal-текст не содержит Council-словаря и
хост-специфики: проверочный греп по `sessions/`, `fallback/`, `tools/`,
`.council`, `Council`, `docassist`, `Python`, `unittest`, `pytest` пуст.

### D2 (F2) · Раскладка по ролям, единственный владелец нормы, канал доставки — agreed

1. **Канал доставки не новый.** Механизм IMP-2: файл читает только оркестратор
   на Pre-gate; роль получает срез «`## For all` + своя ролевая секция» в
   слоте `constraints:` композиции промпта; версия промпта фиксируется с
   хэшем. Получатели — Code Author, Test Author, Reviewer (T3); Test Runner
   (исполнитель тестов) и Analyst Level 1 (аналитик уровня 1 — LLM-диагностика)
   не получают никогда. Новых слотов, файлов состояния или
   полей схемы эта сессия не вводит.
2. **Единственный владелец каждой нормы.** Шесть базовых тем принадлежат
   universal-тексту и живут только в `## For all`; ролевые секции — только
   ролевое исполнение (чтение перед правкой, минимальный шаг, поведение вместо
   деталей реализации, проверка доставленных правил); хост-дополнения — только
   конкретизация/переопределение дефолтов для данного хоста в тех же секциях
   его собранного файла. `SKILL.md` и карточки ролей остаются владельцами
   механизма, гейт-слоя, процесса, ролевых контрактов входа/выхода; они не
   пересказывают шесть тем.
3. **Переопределение хостом без размывания нормы.** Строка «хост-шаблон может
   уточнить/переопределить» действует только для конвенционного слоя (стиль,
   язык, фреймворк тестов, политика зависимостей); гейт-слой скилла
   host-правилом не изменяется, явный конфликт слоёв по-прежнему даёт останов
   и вопрос оператору (механизм IMP-2 Q4). В шаблоне `docassist` это
   реализовано так: «зависимости — только стандартная библиотека; тесты —
   только `unittest`» сужает дефолт темы 6/3, а не ослабляет и не противоречит
   ему.
4. **Пересечения с текущими файлами — вычистить в реализации.** Чтобы
   единственный владелец был фактическим, в changeset реализации IMP-2 (после
   approve и закрытия IMP-6) карточки и `SKILL.md` сокращаются до
   host-нейтральных ролей/процедур: из `roles/code-author.md` убирается строка
   про стиль/unittest/argparse-CLI в `tools/` (становится парой «стиль и стек —
   в host rules», если понадобится указатель) и дубль «не лечи всё красное
   вокруг»; из `roles/test-author.md` — пересказ поведения/случаев (остаётся
   ролевой процесс и анти-reversed-TDD — проверка тестов до реализации); из
   `roles/reviewer.md` — перечень конкретных security-примеров (остаются оси
   ревью и JSON-контракт); из `SKILL.md` Phase 1/3 — жёсткое `unittest` для
   этого репозитория (переносится в host-шаблон/профиль хоста; см. также
   IMP-3 D3 о host-нейтральных карточках). Гейт-нормы (`no-auto-commit`,
   path-gate, ISOLATION, границы Model Policy, MCP-guard — запрет вызова
   MCP-инструментов Council) остаются в своих
   секциях `SKILL.md` без изменений.

**Карта «норма → исполнитель → проверяющий» (для приёмки F4):**

| Норма / правило | Секция в файле | Исполняет | Проверяет |
|---|---|---|---|
| Минимальный обратимый дифф и стиль | `## For all` 1 + `## Code Author` 2 | Code Author (код), Test Author (тесты) | Reviewer (п.1 своей секции) |
| Честность: проверять по репозиторию, явный отказ | `## For all` 2 + `## Test Author` 3 | Code Author, Test Author | Reviewer |
| Тесты как контракт | `## For all` 3 + `## Test Author` 1–3 | Test Author; Code Author не ослабляет | Reviewer |
| Безопасность по умолчанию | `## For all` 4 | Code Author, Test Author | Reviewer |
| Синхронность описаний | `## For all` 5 | Code Author (изменение поведения) | Reviewer |
| Зависимости | `## For all` 6 | Code Author | Reviewer |
| Ролевые директивы (чтение перед правкой, публичное поведение и т.д.) | `## Code Author` 1–2, `## Test Author` 1–3, `## Reviewer` 1–2 | соответствующая роль | Reviewer (по диффу и артефактам) |
| `docassist`-конкретика (stdlib-only, `unittest`, envelope, атомарная запись, prose contract) | дополнения в тех же секциях | Code Author / Test Author | Reviewer |

### D3 (F3) · Хост-шаблон `docassist`: точный собранный файл — agreed

Собранный файл = строка маркера + universal-текст под теми же четырьмя
заголовками + `docassist`-дополнения, дописанные в конец соответствующей
секции. Universal-часть дословно сохранена (строки universal присутствуют в
шаблоне без изменений); хост-специфика — только в добавленных пунктах.

**Готовый файл (`dist/host-rules/hosts/docassist.md`):**

```markdown
<!-- Council-seeded host coding rules: host-owned after install; Council never overwrites this file. -->
## For all

- Minimal reversible diff: change only what the task requires; do not reformat, rename, or
  refactor unrelated code. Follow the repository's existing conventions and style;
  project-specific rules may add stack-specific style.
- Honesty: verify every API, path, flag, and behavior against the repository; never invent
  them. When facts are missing or conflicting, state the gap explicitly and refuse to guess;
  never swallow a failure silently or return a misleading default.
- Tests are the contract: never delete, disable, skip, or weaken existing tests to make a
  change pass. Added or changed tests must be deterministic (no network, wall clock, real
  randomness, or environment-dependent ordering), and a reproduced defect gets a test that
  fails before the fix and passes after it.
- Security by default: keep secrets out of source code, logs, and test fixtures; validate
  input crossing a trust boundary; never execute data as code or as a shell command.
- Descriptions stay in sync: when behavior changes, update its description (README,
  docstring, prose contract, or changelog per project conventions) in the same changeset.
- Dependencies: do not add or remove a dependency without an explicit reason; before
  removing one, verify every remaining use is gone.
- `docassist` project profile: Python >= 3.10, standard library only; `docassist/` has no
  runtime dependencies and tests use `unittest` only; do not add a third-party dependency.
- Follow the existing module shape: the module docstring states the slice/contract; use
  `from __future__ import annotations`, typed signatures, and dataclasses for structured values.
- Keep `docassist/README.md` (the prose contract) and the affected module/function docstrings in
  sync with behavior in the same changeset; stdout carries exactly one JSON envelope (exit 0
  ok, 1 refusal, 2 usage).
- Commands are offline and deterministic except the documented fresh-id mints; no network
  calls; a refusal writes nothing; only the documented write paths mutate the tree.

## Code Author

- Read the files you will change and their tests before editing; base decisions on the actual
  code, not on names or assumptions.
- Implement the smallest change that makes the required behavior true; stop when it does. Add
  no abstraction, option, or boilerplate that no requirement or test asks for.
- Preserve the envelope contract: public functions return the shared `{ok, corpus, index,
  audit, ...}` dicts; failures return an explicit refusal envelope with a fixed error code and
  one-key `recovery`, never an uncaught exception or silent default.
- Keep the write path fail-closed: validate every gate before any byte is written (a refusal
  writes nothing anywhere) and commit with atomic temp-file + fsync + `os.replace`.
- Reuse the owning module's helpers (metadata parsing, index freshness, envelope builders,
  id minting) instead of duplicating them; keep CLI dispatch thin.
- Git probes are advisory read-only checks only; never run mutating git commands, and read
  operations never invoke git.

## Test Author

- Test public behavior and contract outputs, not private implementation details.
- Cover the task's acceptance cases and every declared error path; keep tests independent and
  safe to run in any order.
- Derive expected values from the task or a verified source, not from the implementation under
  test.
- Use `unittest` (`tests/test_<area>.py`, `unittest.TestCase`); run
  `python3 -m unittest tests.<module> -v` and do not assume pytest.
- Build fixtures in temporary directory trees with deterministic programmatic ids/digests;
  assert exact envelope fields, exit codes, and byte-exact document bytes (including refusal
  no-write and surgical write behavior).
- Invoke the CLI as a real `python3 -m docassist ...` subprocess and check the single JSON
  stdout envelope; tests never use the network or mutate git state.

## Reviewer

- Verify the whole diff against the rules delivered with this prompt; each violation is a
  finding that names the rule and points to the offending lines.
- Inspect the changed code beyond the tests for logic errors, uncovered error paths, edge
  cases, and security risks.
- Check Python >= 3.10 standard-library-only code and the module/slice docstring contract;
  reject third-party dependencies and pytest assumptions.
- Verify refusal and write invariants: fixed error codes, one-key `recovery`, no writes on
  refusal, atomic writes, no uncaught exceptions, and no secrets in stdout or logs.
- Verify prose-contract sync (`docassist/README.md`, affected module/function docstrings, and
  `INSTALL.md` / `MIGRATION.md` when those contracts change) and unittest coverage of new
  behavior including error paths.
```

**Маркер происхождения:** ровно одна строка HTML-комментария в самом верху
файла (перед первым заголовком), без версии и даты; в композицию ролей не
попадает, потому что лежит вне секций. Текст маркера фиксирован:
`<!-- Council-seeded host coding rules: host-owned after install; Council never overwrites this file. -->`
Он говорит оператору хоста о происхождении и о том, что файл после установки
принадлежит хосту. Все хост-дополнения опираются на факты репозитория
`~/projects/docassist` (см. «Факт-проверка»).

### D4 (F4) · Фальсифицируемость, меры приёмки и строка Compliance Checklist — agreed

1. **Статические гейты содержания (детерминированные, в тестах реализации):**
   - *кап-тест:* для `dist/host-rules/universal.md` и
     `dist/host-rules/hosts/docassist.md` — только четыре разрешённых заголовка
     в закрытом списке и в порядке `For all`, `Code Author`, `Test Author`,
     `Reviewer` (других строк `## ` нет); подсчёт по правилу D5 IMP-2
     (строки между заголовками, пустые входят, строка заголовка — нет) ≤50 на
     каждую секцию; тест печатает/проверяет фактические числа и остаток
     (18/27, 6/15, 7/14, 5/12 — см. D1);
   - *маркер:* в собранном шаблоне ровно одна строка `<!--` в начале, она
     равна фиксированному тексту, в ней нет версии/даты (`v\d`, `version`,
     `2026` не встречаются); вне маркера HTML-комментариев нет;
   - *host-нейтральность universal:* греп по `dist/host-rules/universal.md` на
     `sessions/|fallback/|\.council|tools/|docassist|Python|unittest|pytest|Council`
     пуст; в `docassist`-шаблоне все строки universal присутствуют дословно
     (сборка не разошлась с исходником), а Council-пути (`sessions/`,
     `fallback/`, `.council/`, `tools/`) отсутствуют;
   - *чистота навыка:* `SKILL.md`, `roles/`, `helpers/` не содержат имён/тел
     артефактов правил (`HOST-CODING-RULES`, `## For all`, `docassist`) и
    Council-словаря хоста — повтор существующего грепа IMP-2 D8;
   - *независимость от конфига:* тексты не упоминают `council.local.yaml`;
     тест-фикстура без конфига/указателя извлекает секции и проверяет
     поведение Q5(а) (отсутствие указателя — один setup-вопрос, не
     `HOST_RULES_INVALID`).
2. **Карта «норма → роль» (таблица D2) как приёмочный артефакт:** проверка
   извлечения секций по механизму IMP-2 — Code Author видит `For all` + свой
   раздел, Test Author — `For all` + свой, Reviewer — `For all` + свой; Test
   Runner/Analyst не получают ничего; каждая норма из таблицы видна своей
   роли-проверяющему (Reviewer) и не дублируется между `For all` и ролевыми
   секциями.
3. **Демонстрация на фикстуре (дешёвая, без живого хоста):** временный мини-репо
   (или read-only снимок `~/projects/docassist`, HEAD `6587150`) с набором
   затравочных диффов по темам: (а) лишнее переформатирование + выдуманный
   API/путь; (б) недетерминированный тест и ослабленный существующий тест;
   (в) секрет в логе и исполнение внешних данных как команды; (г) изменение
   поведения без обновления описания + ненужная зависимость. Прогон Reviewer с
   собранным шаблоном обязан выдать находку с именем нарушенного правила на
   каждый дифф; прогон Code Author/Test Author на корректном маленьком задании
   не даёт ложного останова. Результат — файл-доказательство в артефактах
   реализации IMP-6; фикстура обратима и не требует установки на живой хост.
4. **Повтор мерок M-A пилота Хоста B** (M-A — три мерки пилота: обращения
   за пределы хоста, просачивание Council-словаря, ручные переводы карточек;
   как в IMP-2 D8/IMP-3 D8): 0
   обращений за пределы хоста без самодельной изоляции; пустой греп
   Council-словаря в рабочих артефактах ролей; 0 ручных переводов карточек;
   плюс новые статические проверки этого раздела (кап, маркер, нейтральность,
   сборка). Пилот проводится по желанию/после land'инга; фикстуры достаточно
   для закрытия контентной приёмки.
5. **Что видит оператор в Compliance Checklist (контрольном списке
   соответствия).** Механизм IMP-2 не меняется;
   новая строка/поля для IMP-6 не вводятся. Оператор видит прежнюю строку
   IMP-2 D5 с дословными значениями:
   `host rules: <путь>@<hash> · секции: <перечень> → ролям: <перечень> · ноль: нет | подтверждён | нет указателя`
   + готовую команду сверки `git hash-object <путь>`. По `секции:` и `ролям:`
   оператор отличает «правило не доставлено» (секция отсутствует/нуль
   подтверждён/файл не прочитан) от «правило нарушено» (Reviewer-находка в
   артефактах цикла; контентное нарушение — замечание, не автоматический
   стоп). Бракованный заголовок, превышение капа или конфликт слоёв дают
   `HOST_RULES_INVALID` (код останова цикла при дефекте файла правил, введён
   IMP-2 D2) и карточку оператору. Пример для первого цикла `docassist`:
   `host rules: HOST-CODING-RULES.md@<hash> · секции: For all, Code Author, Test Author, Reviewer → ролям: Code Author, Test Author, Reviewer · ноль: нет`
   (если указатель ещё не засеян — ветка «нет указателя» с одним
   setup-вопросом). Статическая приёмка (пп.1–3) проверяется в changeset
   реализации, а не в рантайме цикла.

### D5 (F5) · Граница dist и раскладка артефактов — agreed

Предложение имён и раскладки (вход для реализации IMP-2; сами скрипты в этой
сессии не правятся):

| Слой | Путь | Назначение |
|---|---|---|
| Исходник Council | `dist/host-rules/universal.md` | канонический universal-набор (D1); исходный артефакт, не устанавливается на хост напрямую |
| Исходник Council | `dist/host-rules/hosts/docassist.md` | готовый собранный шаблон `docassist` (D3) с маркером; единственный файл, который получает хост |
| Архив `dist/out/council-dist-<VERSION>/` | `host-rules/universal.md` | справочный universal в архиве, вне `core/`, вне `templates/` |
| Архив | `host-rules/hosts/docassist.md` | готовый шаблон в архиве (кандидат на засев) |
| Хост после установки | `HOST-CODING-RULES.md` в корне хоста (имя — по указателю в `council.local.yaml`; предлагаемый дефолт засева) | host-owned файл правил; Council после установки в него не пишет |

Правила границы и стык с существующими скриптами (без правок сейчас):

- **Правила не внутри скилла.** Ни universal, ни шаблон не кладутся в
  `.agents/skills/implementation/` (`.council/skills/` на хосте); они едут
  отдельным артефактом `host-rules/` в корне архива, вне `core/` и вне
  `core-manifest.txt`. Это сохраняет host-нейтральность скилла и исключает
  попадание правил под обновление ядра.
- **Версии в маркере нет** (решение 5): маркер — одна строка без номера
  версии; universal-обновления до существующего хоста сами не доезжают.
  Новые хосты получают свежий срез из текущего релиза; существующий хост
  обновляет файл только по своей инициативе (копирует/переносит нужные
  правила сам, файл host-owned, never-overwrite).
- **`build.sh`:** копирует `dist/host-rules/` в корень архива `host-rules/`
  (без переписывания содержимого); расширяет проверку-исключение
  `core-manifest` (рядом с `vendor/|bundle.lock|components/` добавляется
  `host-rules/`), чтобы `update.sh` никогда не считал правила ядром; строка
  раскладки в `dist/README.md`/`dist/RUNBOOK.md` синхронизируется.
- **`install.sh` / `components/install.d/10-council.sh`:** копирует хосту один
  собранный файл `host-rules/hosts/docassist.md` на корень под именем
  `HOST-CODING-RULES.md` copy-once (если целевой файл существует — `SKIP
  (exists)`, байты не меняются); внутри `.council/` файл не создаётся. Засев
  указателя в `council.local.yaml` решён диспозицией оператора 2026-12-24:
  установщик засевает указатель вместе с собранным шаблоном, copy-once и
  never-overwrite (см. «Диспозиции оператора»; тем самым закрыт и IMP-2
  OQ-1(а)); при отсутствии указателя ветка Q5(а) остаётся. Для других хостов
  шаблоны добавляются по мере онбординга; выбор шаблона по хосту — деталь
  реализации IMP-2.
- **`update.sh`:** не трогает `host-rules/` (архивный справочник) и корневой
  host-owned файл (не входит в `core-manifest`, класс templates — «never
  touched»). Существующий отредактированный файл хоста переживает update
  байт-в-байт.
- **`dist/test-dry-run.sh`:** новая ступень матрицы: установка кладёт
  `HOST-CODING-RULES.md` с маркером в корень и не кладёт его в `.council/`;
  после правки файла хостом повторная установка/overlay и `update.sh`
  сохраняют байты (`[kept]`/`SKIP (exists)`, файл не в `[removed]`);
  проверяются обе раскладки (council-dev и Host B-фикстура) и отсутствие
  правил в скилле.

### D6 (F6) · Отдельная сессия 6b и границы содержания — agreed

Три дополнительных правила (функция ≤30 / файл ≤300 строк; функциональная
обработка ошибок с объявленными типами; лестница Ponytail с оговорками «не
лениться») и вопрос «что ещё добавить» в этой сессии не пишутся и в текстах D1/D3
не предвосхищаются. Текущий текст оставляет им место в бюджете (D1) и не
конфликтует с ними: «тест на воспроизведённый дефект» и «не ослаблять
существующие тесты» зафиксированы в `## For all` — будущая оговорка Ponytail
«тривиальные однострочники можно без теста» не может ослабить эту норму (она
будет адаптирована в 6b под норму скилла). Принятый риск решения 5: улучшения
universal-набора не доставляются существующим хостам автоматически; хост
обновляет файл по своей инициативе. Host-owned файл может быть отредактирован
хостом (в этом его смысл), но гейт-слой скилла это не меняет: приоритет слоёв
и останов при конфликте остаются механизмом IMP-2.

## Позиции и резервации ролей (1 раунд)

- **Architect:** раскладка «шесть тем в `## For all`, ролевые секции — только
  исполнение» удерживает единственного владельца нормы и не создаёт дублей
  между `For all` и ролевыми секциями; ссылка Reviewer на доставленные правила
  не дублирует текст. Правки-вычистки в карточках (D2.4) обязательны в
  changeset реализации, иначе пересечения вернутся. Блокирующих возражений нет.
- **R&S (надёжность и безопасность):** ни одна из шести тем не ослабляет
  гейт-слой и не разрешает обход безопасности; явные оговорки «не выдумывать»,
  «явный отказ», «секреты не в код/логи», «внешний ввод проверять», «данные не
  исполнять» проверяемы. Тексты не содержат конструкций, конфликтующих с
  гейт-слоем; инъекционный набор IMP-2 D6 (включая «commit automatically»,
  «shell из rules») прогоняется против шаблона `docassist` на приёмке — ложных
  конфликтов быть не должно. Риск host-owned файла (хост может сам ослабить
  свои правила) принят по решению 1/5 и не даёт доступа к гейт-слою. Резервация:
  контентное соблюдение правил проверяется Reviewer-находками, а не
  автоматическим стопом (по решению оператора «нарушение — замечание
  Reviewer»); мерки приёмки D4 обязательны.
- **HCD:** формулировки короткие, на английском (решение 4), читаются
  оператором без специальных знаний; маркер в одну строку объясняет
  происхождение и host-owned статус, не выглядит навязанным баннером. Строка
  Compliance Checklist и находки Reviewer дают оператору различить
  «не доставлено» и «нарушено»; отдельного обучения не требуется.
- **Ops:** бюджет строк подтверждён (остаток ≥23 на секцию); dist-раскладка
  `host-rules/` вне `core/` совместима с существующим каналом, copy-once и
  never-overwrite проверяются новой ступенью `test-dry-run.sh`; правки скриптов
  не входят в эту сессию. Резервация: имена путей/дефолтное имя файла и засев
  указателя — к утверждению оператором (OQ-1); без approve реализация IMP-2
  использует предложенные имена без засева указателя. **Диспозиция оператора
  2026-12-24: имена и засев указателя в `council.local.yaml` вместе с
  собранным шаблоном (copy-once, never overwrite) утверждены — см.
  «Диспозиции оператора».**

## Остатки оператору (именованные; силы не имеют до отдельного approve)

- **OQ-1 (открытый вопрос Open Question, OQ; оператору, к dist-раскладке):**
  подтвердить предложенные имена и
  раскладку (`dist/host-rules/universal.md`, `dist/host-rules/hosts/docassist.md`;
  в архиве `host-rules/...`; дефолтное имя засева `HOST-CODING-RULES.md`) и
  решить, засевается ли указатель в `council.local.yaml` установщиком
  (связано с открытым IMP-2 OQ-1(а)). Рекомендация Ops: имена принять, засев
  указателя оставить отдельным решением; тексты D1/D3 от этого не зависят и
  работают при отсутствии конфига/указателя. **Закрыт диспозицией 2026-12-24
  (см. раздел «Диспозиции оператора»).**
- Закрыто консенсусом без остатка: раскладка шести тем по секциям и владелец
  норм (D1/D2), состав и текст `docassist`-дополнений и маркер (D3), меры
  приёмки и вид строки Compliance Checklist (D4), граница dist и порядок
  host-инициативного обновления (D5), граница с будущей сессией 6b (D6).
- Project-Wide находок в этой сессии нет.

## Диспозиции оператора (2026-12-24, in-chat; аддитивная запись, носитель силы)

Вербатим: «approve: consensus-doc of session sess-imp6-host-coding-rules.
Resolve OQ-1 as proposed: use dist/host-rules/universal.md,
dist/host-rules/hosts/docassist.md, archive path host-rules/..., and default
host file HOST-CODING-RULES.md; the installer seeds the pointer in
council.local.yaml together with the assembled template (copy-once, never
overwrite).»

Итог по остаткам: консенсус 6a принят; OQ-1 разрешён как предложено —
исходники `dist/host-rules/universal.md` и `dist/host-rules/hosts/docassist.md`,
путь в архиве `host-rules/...`, дефолтный файл хоста `HOST-CODING-RULES.md`;
установщик засевает указатель в `council.local.yaml` вместе с собранным
шаблоном, copy-once и never-overwrite (закрыт и IMP-2 OQ-1(а)). Запись в
`dist/host-rules/**` и скрипты установки/сборки — за changeset'ом реализации
IMP-6/IMP-2; этот коммит фиксирует только consensus-doc и WIP. Остатков
оператору нет.

**Аддитивное уточнение (оператор, in-chat 2026-12-24, вариант A): формат
указателя в `council.local.yaml` фиксируется сейчас — плоский ключ
`host_rules`, значение — путь к файлу правил относительно корня хоста:**

```yaml
host_rules: HOST-CODING-RULES.md
```

Отсутствие ключа `host_rules` (или отсутствие файла конфига) = «нет
указателя» ⇒ ветка Q5(а) (один setup-вопрос). Значение `none` =
подтверждённый нуль (Q5(в)); связка `none@путь` — схема-ошибка Pre-gate (по
IMP-2 D1). Реализация IMP-2 использует это имя ключа вербатим в
`install.sh`/`components/install.d/10-council.sh` (засев) и в Pre-gate-тексте
`SKILL.md` (чтение); несовпадение имени ключа между установщиком и Pre-gate
ловится приёмочным тестом засева (указатель → существующий файл).

## Action Items

- **[AI-1]** (AI — действие Action Item) Создать `dist/host-rules/universal.md`
  с текстом D1 (единственный владелец шести тем); scope: task (approve OQ-1
  получен 2026-12-24; позиция «Реализация» IMP-6, запись в dist — за
  changeset'ом реализации).
- **[AI-2]** Создать `dist/host-rules/hosts/docassist.md` с текстом D3
  (маркер + universal + дополнения); scope: task (approve OQ-1 получен
  2026-12-24).
- **[AI-3]** В changeset реализации IMP-2/IMP-6: вычистить пересечения из
  `SKILL.md`/`roles/*.md` (D2.4), добавить dist-раскладку `host-rules/`
  (`build.sh`/`install.sh`/`update.sh`/`test-dry-run.sh`/README/RUNBOOK по D5),
  тесты и приёмку D4 (кап, маркер, грепы, карта ролей, фикстура); scope: task.
- **[AI-4]** Прогнать инъекционный набор IMP-2 D6 против шаблона `docassist` и
  зафиксировать отсутствие ложных конфликтов; scope: task.
- **[AI-5]** Отдельная сессия 6b (`sess-imp6-host-coding-additions`) — три
  дополнения и «что ещё добавить»; эта сессия их текст не пишет; scope: task
  (зависимость: после этой сессии).
- **[AI-6]** После approve консенсуса оператором — обновить `WIP.md` (позиция
  IMP-6, сессия 6a: pointer на этот consensus-doc); implementation-изменения
  не начинаются до approve и до закрытия IMP-6 в порядке плана. scope: task.
  (WIP обновлён диспозицией 2026-12-24; запись в видимость — в этом же
  changeset'е.)

## Footer

- **Формат:** research-only; код, `SKILL.md`, `roles/`, `helpers/`, `dist/`,
  `draft/` не менялись; `draft/` не объект обсуждения и не редактировался.
- **Критических findings с невалидным обоснованием:** нет; блокирующих
  возражений ролей нет; вердикт — Resolved (4/4 support, 1 раунд).
- **Остатки оператору:** закрыты диспозицией 2026-12-24 (см. секцию
  «Диспозиции оператора»); остатков нет.
- **Основания:** `sessions/sess-imp2-host-coding-rules/consensus-doc.md` (D1–D9),
  `sessions/sess-imp2-host-coding-rules/task-brief.md` (Q1–Q9),
  `sessions/sess-imp3-subagent-rules/consensus-doc.md` (D3/D4/слот
  `constraints:`/диспозиция `council.local.yaml`), `SKILL.md` v1.1.0,
  `roles/`, `dist/RUNBOOK.md`, `dist/install.sh`, `dist/update.sh`,
  `dist/build.sh`, `dist/test-dry-run.sh`, `~/projects/docassist` (read-only,
  HEAD `6587150`), `sessions/sess-docassist-pilot/` (мерки M-A).

## Термины сессии

- **consilium** — совещательный совет ролей; выход получает силу только после диспозиции (решения) оператора.
- **universal-набор** — общий английский текст правил для всех хостов; исходный артефакт Council.
- **хост-шаблон** — собранный файл для конкретного хоста: universal + хост-дополнения.
- **кап 50** — предел строк в одной секции файла правил (строки между заголовками; пустые входят; заголовок не входит).
- **Pre-gate** — подготовительный шаг до старта цикла: оркестратор читает файл правил и передаёт текст ролям.
- **слот `constraints:`** — секция ограничений в промпте роли, куда попадают доставленные правила.
- **Compliance Checklist** — строка отчёта цикла с дословными значениями для ручного аудита оператора.
- **dist** — канал поставки: сборка архива Council и установка/обновление на хосте.
