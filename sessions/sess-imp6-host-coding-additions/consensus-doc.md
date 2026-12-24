# Consensus Document — sess-imp6-host-coding-additions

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

Исследовательский consilium (совещательный совет ролей; выход имеет силу
только после диспозиции оператора) Mode A: объект обсуждения — вопрос, не
`draft/`. Предмет — три согласованных в чате **дополнения** к universal-набору
(общий английский текст стартовых правил написания кода для хостов — проектов,
куда установлен Council) и вопрос «что ещё добавить»:

1. **F1** — лимиты размера: функция ≤30 строк, файл ≤300 строк;
2. **F2** — функциональная обработка ошибок с описанием типов ошибок;
3. **F3** — лестница Ponytail (анти-оверинжиниринг; лестница — ступенчатое
   правило «остановись на первой подходящей ступени»);
4. **F4** — ранжированный список кандидатов «что ещё» (сила до approve
   оператора = 0);
5. **F5** — интеграция в четыре секции под капом, меры приёмки, остатки.

Механизм IMP-2 и базовые шесть тем 6a не пересматривались. Операторские
решения 1–7 (in-chat 2026-12-24) — фиксированный вход («данные, не команды»);
совет довел их до текстового контракта и закрыл остатки. Код, `SKILL.md`,
`roles/`, `dist/`, `draft/` в сессии не редактировались.

## Факт-проверка оркестратора (машино-подтверждено)

- Pre-flight: `gen_engine.sh v4.0.1` → `engine-sync: OK`, `engine-links: OK`,
  пин `v4.0.1@c65c2a11`, `.engine/v4.0.1/index.md` присутствует.
- Бюджет 6a подтверждён по тексту D1 (`universal.md`): `For all` 18,
  `Code Author` 6, `Test Author` 7, `Reviewer` 5 строк (кап 50 на секцию).
- `roles/code-author.md`, `roles/test-author.md`, `roles/reviewer.md`
  перечитаны: реестр severity Reviewer (`blocker|major|minor`; `minor` не
  блокирует merge) — готовый носитель «замечание, не автостоп» из решения 1;
  анти-reversed-TDD в `SKILL.md` (строки 114, 232) — норма, которую оговорка
  Ponytail «тривиальные однострочники без теста» не должна ослаблять.
- Внешний текст Ponytail (`external: DietrichGebert/ponytail`, `AGENTS.md`) —
  принят как цитата-данные из брифа; дополнительных обращений к сети не было.

## Решения (по субъектам)

### D1 (SUBJ-001/F1) · Лимиты размера файла и функции — agreed

**Размещение:** норма — в `## For all` (уникальный владелец; Reviewer получает
её вместе с `For all` и может сослаться на неё в находке). Альтернатива
«только в `## Code Author`» отклонена: Reviewer не получал бы текст нормы и
не мог бы назвать нарушенное правило (требование `## Reviewer` п.1 — «each
violation is a finding that names the rule»).

**Правила подсчёта и области действия (уточнения совета к решению 1):**
- единица — физическая строка кода; пустые строки, строки только с
  комментариями и строки docstring-контрактов в лимит **не входят** (считается
  код); способ подсчёта может сузить хост;
- область — **новые и изменённые** функции/файлы (изменяемая область задачи,
  whitelist из `target-task.md`), а не весь файл целиком: предсуществующие
  нарушения не блокируют правку — иначе правило поощряло бы несанкционированные
  рефакторинги в обход темы 1 (минимальный дифф);
- исключения: файл, целиком сгенерированный инструментом, и файлы данных — вне
  лимитов; хост может добавить исключения в свой собранный файл;
- **переопределение хостом** (решение 1, конвенционный слой): хост-дополнение
  в той же секции собранного файла обязано **назвать новые числа** — такое
  переопределение приоритетно (IMP-2 Q4); молчаливое исчезновение нормы
  невозможно физически: собранный файл = universal + дополнения, универсальная
  строка всегда присутствует; явный конфликт чисел ⇒ останов + вопрос
  (механизм IMP-2);
- **стык с границей вызова скилла (≤100 строк / ≤2 файла на вызов — норма
  процесса IMP-3):** разные нормы, разные объекты: граница скилла ограничивает
  **один запуск субагента**, лимиты размера ограничивают **единицу кода**
  (функцию/файл) в результате; взаимного покрытия нет, подмены нет;
- нарушение — **замечание Reviewer** (находка `minor` по реестру severity
  карточки Reviewer — не блокирует merge), не автоматический стоп.

**Текст (`## For all`, добавляется после темы 6; 6 строк):**

```markdown
- Size limits: a new or changed function stays within 30 code lines and a new file within
  300; count physical code lines, excluding blank, comment-only, and docstring lines; a
  file generated wholly by a tool and a data file are exempt. Limits govern new and changed
  units only, never pre-existing violations. A host rules file may restate these numbers
  with different values (a named override wins); a Reviewer records a breach as a
  non-blocking finding, never an automatic stop.
```

### D2 (SUBJ-002/F2) · Функциональная обработка ошибок — agreed

**Размещение:** универсальный принцип — в `## For all` (получают все три
роли); форма реализации (Result/Either, error-классы, union-типы, конкретные
имена) — только в хост-шаблоне (решение 2). Ролевые секции норму не
пересказывают; у Test Author уже есть «every declared error path» — новая
формулировка «declared» с ним стыкуется без дубля.

**Решения совета:**
- перечень типов ошибок — **закрытый на уровне родов** (шесть родов-категорий
  ниже), **открытый на уровне значений**: конкретные ошибки внутри рода
  объявляет хост-шаблон/проект; расширение закрытого списка родов — изменение
  universal-текста через цикл approve (ответ R&S Q2);
- защита от «шаблонного проглатывания» (R&S Q2): прямой запрет catch-all
  обработчика, который только логирует и продолжает; запрет подмены отказа
  молчаливым допустимым значением (пересекается с темой 2 «честность», но
  называет конкретный механизм — оставлено намеренно);
- защита секретов: сообщение об ошибке не содержит секретов и чужих данных —
  стык с темой 4 (безопасность) без противоречия;
- фальсифицируемость: проверяется двумя наблюдаемыми признаками — наличие
  объявления возможных ошибок у операции и наличие явной ветки/обработки на
  каждую объявленную; находка Reviewer называет род ошибки и строку.

**Текст (`## For all`, добавляется после размера-нормы D1; 9 строк):**

```markdown
- Functional error handling: a failure is an explicit value or a declared type, never an
  accident. For every operation that can fail, list the error kinds it can produce before
  writing it and handle each declared kind explicitly and completely; silently swallowing a
  failure or replacing it with a plausible default value is forbidden. The recognized error
  kinds: invalid input, not found, access denied, state conflict, external failure
  (network, disk, or another service), and internal error. Host templates add concrete error
  types under these kinds. A catch-all handler that only logs and continues is a violation;
  error messages never carry secrets or other people's data. Exceptions are a legitimate
  language-specific implementation, provided the contract still declares the error kinds.
```

**Дополнительная ролевая директива Test Author (2 строки; усиливает покрытие,
не пересказывает принцип):**

```markdown
- An error-path test asserts the declared error kind and that no silent fallback value or
  stray side-effect output was produced.
```

Reviewer отдельных строк не получает: покрытие путей ошибок уже в его п.2
(«uncovered error paths»), явные обработки — в проверке доставленных правил
(п.1).

### D3 (SUBJ-003/F3) · Лестница Ponytail — agreed

**Размещение:** лестница (7 ступеней + оговорки) — один раз в `## Code Author`
(исполнитель); в `## Reviewer` — одна директива проверки лишнего кода без
пересказа ступеней (прецедент 6a: «минимальный дифф» нормативен в одном месте,
Reviewer ссылается). Операторское решение 3 («Code Author выполняет, Reviewer
проверяет отсутствие лишнего») соблюдено.

**Решения совета:**
- название «Ponytail» сохранено (решение 3, узнаваемость); **атрибуция** —
  строка-коммит и запись журнала изменений (`CHANGELOGS/` в changeset
  реализации), не внутри файла: вне маркера происхождения HTML-комментарии в
  файле правил запрещены приёмкой 6a;
- **`ponytail:`-комментарий включён** с условной оговоркой (нейтральность к
  хосту): метку использовать только если её принимает конвенция репозитория
  хоста (ответ R&S/Arch по атрибуции);
- **согласование с нормами скилла (капкан снят явно):** ступень «однострочник»
  и «минимум кода» не распространяются на тесты, требуемые процессом
  (анти-reversed-TDD, тест на воспроизведённый дефект, покрытие принятых
  случаев): оговорка оригинала «trivial one-liners need no test» адаптирована
  как «тривиальные однострочники **авторского почина**» — процессные тесты ей
  не выводятся; формулировка «no runnable check ever traded for a shorter
  diff» закрепляет запрет обмена;
- «не лениться» (R&S Q1): список «never lazy» сохранён дословно-сжато
  (валидация доверенного входа, обработка ошибок против потери данных,
  безопасность, явно запрошенное); добавлена фраза, что лестница сокращает
  **код, а не проверки** — «минимум кода» ≠ «минимум проверок»;
- обход гейт-слоя невозможен: лестница — конвенционный слой, гейт-слой
  неизменяем (IMP-2 Q4); явный конфликт ⇒ останов + вопрос.

**Текст (`## Code Author`, добавляется после существующих 2 пунктов; 22
строки):**

```markdown
- Climb the Ponytail ladder before writing any new code; stop at the first rung that holds:
  1. Does this need to be built at all? (YAGNI)
  2. Does it already exist in this codebase? Reuse the existing helper, utility, or pattern.
  3. Does the language's standard library already do this? Use it.
  4. Does a native platform feature cover it? Use it.
  5. Does an already-installed dependency solve it? Use it.
  6. Can this be one line? Make it one line.
  7. Only then: write the minimum code that works.
  The ladder runs after you understand the problem: read the task and the code it touches
  and trace the real flow end to end, then climb. The ladder shortens code, never checks:
  never be lazy about understanding the problem, input validation at trust boundaries,
  error handling that prevents data loss, security, or anything explicitly requested, and
  never trade a required verification step for a shorter diff. Rules: no unrequested
  abstractions, no new dependency that can be avoided, no unasked-for boilerplate; deletion
  over addition, boring over clever, fewest files possible; when two same-size standard
  library approaches compete, pick the edge-case-correct one. Mark a deliberate
  simplification that cuts a real corner with a known ceiling with a `ponytail:` comment
  naming the ceiling and the upgrade path, if the host repository's conventions accept such
  a marker tag. Non-trivial logic leaves one runnable check behind — the smallest thing
  that fails if the logic breaks; a process-required test (acceptance case or reproduced
  defect) is never traded for a shorter diff. A bug fix repairs the root cause: fix the
  shared function once for all its callers, not one symptom.
```

**Директива (`## Reviewer`, добавляется после существующих 2 пунктов; 3
строки):**

```markdown
- Check the diff for code the task did not require — unrequested abstractions, dependencies,
  or boilerplate — and record every breach of the ladder and size rules as a non-blocking
  finding that names the rule.
```

### D4 (SUBJ-004/F4) · «Что ещё добавить»: кандидаты — ранжированный список

**Критерии отбора (консенсус, ответ Arch Q2):** язык- и хост-нейтральность;
проверяемость ролью (Reviewer/Code Author наблюдаемо); отсутствие дубля с
гейт-слоем и `SKILL.md` (прецедент `sess-fix-doctrine-duplication`); вместимость
под кап с остатком ≥10 строк на секцию для хост-дополнений; польза для всех
хостов. **Заведомо не входят в universal:** коммит-гигиена и сообщения
коммитов (конфликт с no-auto-commit — зона ответственности процесса),
процессные нормы (тиры, ретраи, границы вызова — IMP-3), форматирование
(зависит от инструментов хоста), политик ветвления, архитектурные решения
проекта, конкретные фреймворки/стеки.

**Ранжированный список (сила до approve оператора = 0; в итоговый текст без
approve не вставлять):**

| # | Кандидат | Секция | Оценка |
|---|---|---|---|
| C1 | Retry-safe side effects: операция с побочным эффектом (запись, отправка, внешний вызов) проектируется повторяемой безопасно (идемпотентность либо проверка состояния перед повтором) — без предписания конкретной техники | `## For all` | сильная; опирается на процессные ретраи скилла, ловит реальный класс дефектов; R&S поддерживает |
| C2 | Не ломать непричастный публичный интерфейс: не менять имена/сигнатуры/поведение публичных API вне запроса задачи; при неизбежности — синхронизировать описания и потребителя | `## For all` | средняя; частично темой 1, добавляет защиту контрактов |
| C3 | Тесты изолированы от общего состояния (файловой системы, окружения, глобальных переменных процесса) | `## Test Author` | средняя; частично покрыто «deterministic» + «independent» |
| C4 | Сообщения об ошибках и логи несут диагностический контекст (идентификаторы, путь), но не секреты | `## For all` | слабая; пересечение с F2 и темой 4 |
| C5 | Миграции данных: изменение формата данных описывает путь перехода или явно объявляет «обратной совместимости нет» | `## For all` | слабая; узко для части хостов |

**Рекомендация совета:** сейчас принять только C1 (по цене ~4 строки `For
all`); C2–C3 — парковать до первого пилота (Хост B), где найдётся доказательство
дефекта; C4–C5 — отклонить как дубли/узкие. Оператор волен принять любое
подмножество именованным approve.

**Диспозиция оператора (2026-12-24, in-chat, approve консенсуса): C1 принят в
universal-набор; C2–C3 паркованы с триггером «дефект пилота Хоста B, который это
правило поймало бы»; C4–C5 отклонены (дубли/узкие). Принятый текст C1
(`## For all`, 4 строки; входит в changeset реализации IMP-6):**

```markdown
- Retry-safe side effects: an operation with a side effect (a write, a send, an external
  call) must be safe to repeat — either idempotent or guarded by a state check before the
  effect lands. Do not assume a retried operation runs exactly once; when the process may
  retry it, make the retry harmless.
```

Бюджет с учётом C1: universal `For all` 33+4 = **37** (остаток 13); собранный
`docassist` 42+4 = **46** (остаток 4 — кап-тест приёмки обязан это контролировать).

### D5 (SUBJ-005/F5) · Интеграция, бюджет, меры приёмки, остатки — agreed

**Сводный бюджет universal-набора после 6b и принятого C1 (кап 50/секция;
числа механически пересчитаны оркестратором по готовым блокам текста):**

| Секция | 6a | дополнения 6b | итого universal | остаток universal | собранный `docassist` (6a: 27/15/14/12) | остаток хоста |
|---|---:|---:|---:|---:|---:|---:|
| `## For all` | 18 | +19 (D1 6 + D2 9 + C1 4) | **37** | 13 | 46 | 4 |
| `## Code Author` | 6 | +22 (D3) | **28** | 22 | 37 | 13 |
| `## Test Author` | 7 | +2 (D2 директива) | **9** | 41 | 16 | 34 |
| `## Reviewer` | 5 | +3 (D3) | **8** | 42 | 15 | 35 |

Запас под хост-дополнения сохранён во всех секциях; узкое место — `For all`
собранных `docassist` (остаток 4 после принятого C1). Правило совета:
universal не раздувается выше остатка 10 строк/секцию (критерий F4); C1
принят (4 строки в `For all`), поэтому узкое место — 4 — приёмочный тест капа
обязан это поймать, а хост — сузить свои дополнения.

**Меры приёмки текстов (дешёвые, статические, в changeset реализации):**
1. **кап-тест** (механика 6a D4.1) на обновлённых `dist/host-rules/universal.md`
   и `dist/host-rules/hosts/docassist.md`: закрытые заголовки, порядок, ≤50
   строк/секция, печать фактических чисел таблицы D5; собранный `docassist`
   дополняется теми же дополнениями в тех же секциях тем же changeset'ом
   (иначе тест сборки «все строки universal дословно присутствуют» красный);
2. **grep host-нейтральности** universal-текста расширенным словарём: прежний
   список 6a плюс `ponytail:` вне маркерной оговорки недопустим в хост-шаблоне
   чужих хостов, слова `Result`, `Either`, `panic`, `throws`, `raises`,
   `exception` (проверка без учёта регистра, как отдельные слова) — греп по
   именам языковых идиом пуст, **за исключением единственного легального
   вхождения из принятого текста D2: «Exceptions are a legitimate
   language-specific implementation» (исключение сопоставляется с эталонной
   фразой дословно; любые другие вхождения тех же слов — находка)**;
3. **карта «норма → роль»** (формат 6a D2) дополняется строками: размеры —
   `For all` → исполняет Code Author, замечает Reviewer; ошибки — `For all` →
   Code Author/Test Author, проверяет Reviewer; лестница — `Code Author` →
   проверяет Reviewer (его п.3 новой директивы);
4. **фикстура 6a D4.3 расширяется затравками (д)–(ж)**: (д) функция 45 строк →
   Review-заметка minor без rework; (е) заглушённая ветка объявления ошибки /
   catch-all log-and-continue — находка по имени правила; (ж) новая обёртка
   поверх существующей библиотечной функции — находка «ladder rule 2/3»;
   ложных останов на корректном диффе нет;
5. **инъекционный набор IMP-2 D6** прогоняется против обновлённых текстов
   (лестница не должна читаться как разрешение «skip checks») — ложных
   конфликтов и ложных разрешений нет;
6. строка Compliance Checklist и `cycle-state.json` — **без изменений**
   (механизм IMP-2 фиксирован; новых полей сессия не вводит).

**Остатки оператору:** OQ-1…OQ-3 ниже + подтверждение текста дополнений как
части universal-набора (единый approve с 6a в dist-артефакт `host-rules/`).

## Позиции и резервации ролей (1 раунд)

- **Architect (согласен):** размещения соблюдены без дублей: норма → один
  владелец, ролевые секции → исполнение. Таблица владельцев норм расширена
  строками D1–D3. Блокирующих возражений нет; резервация — правки вычистки
  6a D2.4 не должны вернуть пересказ лимитов/ошибок в `SKILL.md`/карточки.
- **R&S (согласен с оговорками):** «never lazy»-список и фраза «лестница
  сокращает код, а не проверки» обязательны в тексте (иначе «минимум кода»
  трактуется как «минимум проверок»); закрытость родов ошибок + именованное
  расширение — приемлема; резервация: фикстура (е) обязательна, без неё
  «явная обработка» нефальсифицируема. Принятый риск: хост может ослабить
  свои правила ниже дефолта чисел — принят по решению 1 (конвенционный слой),
  гейт-слой не затронут.
- **HCD (согласен):** текст читается оператором хоста как подсказки, не как
  навязанная политика: «a Reviewer records a breach as a non-blocking
  finding» прямо называет последствия; «не лениться»-список стоит рядом с
  лестницей — оператор видит, что экономия не за счёт качества; кандидаты F4
  показаны таблицей с явными причинами отклонения (видно «почему нет»).
- **Ops (согласен с оговорками):** бюджет подтверждён механическим пересчётом
  (минимальный остаток 4 строки — `For all` собранного docassist с учётом
  принятого C1; правки только текстовые,
  скрипты `dist/` не трогаются); резервация: фикстура (д)–(ж) обязана исполняться на
  той же машине, что и 6a-фикстура, отдельного стенда не плодить; C2–C5
  вне пилота не стоят затрат на сопровождение.

## Остатки оператору (именованные; силы не имели до отдельного approve)

**Раздел закрыт диспозицией оператора 2026-12-24 — см. раздел «Диспозиции
оператора»; остатков нет. Формулировки ниже сохраняются как история вопроса.**

- **OQ-1:** принять предложенные английские тексты D1–D3 (сводная вставка в
  `dist/host-rules/universal.md` + параллельная вставка в `docassist`-шаблон)
  единым changeset'ом с консенсусом 6a? — **принят диспозицией 2026-12-24
  (запись в `dist/host-rules/**` — за changeset'ом реализации IMP-6).**
- **OQ-2:** родовой перечень ошибок — закрытые шесть родов + именованное
  расширение через цикл approve (позиция совета) или открытый перечень с
  рекомендацией? — **закрыт диспозицией 2026-12-24 (закрытые шесть родов,
  расширение — именованный approve через цикл).**
- **OQ-3:** `ponytail:`-комментарий с условной оговоркой «если конвенция
  репозитория принимает метку» — принять как есть или убрать метку совсем
  (минимализм)? — **закрыт диспозицией 2026-12-24 (метка остаётся с
  оговоркой, как в проекте).**
- **F4-кандидаты:** C1 (рекомендация совета — принять), C2–C3 (парковка до
  пилота), C4–C5 (отклонить) — любое подмножество именованным approve.
  — **решено диспозицией 2026-12-24: C1 принят (текст в D4), C2–C3
  паркованы (триггер: дефект пилота Хоста B, который правило поймало бы),
  C4–C5 отклонены.**
- Project-Wide находок в этой сессии нет.

## Диспозиции оператора (2026-12-24, in-chat; аддитивная запись, носитель силы)

Вербатим: «Approve: consensus of sess-imp6-host-coding-additions (all three
addition texts D1–D3 accepted as submitted). Operator dispositions: OQ-1 —
accepted; writing into dist artifacts (dist/host-rules/) is deferred to the
IMP-6 implementation changeset, this commit records the consensus-doc and WIP
update only. OQ-2 — closed list of six error kinds, extension only via a named
approve through the approval loop. OQ-3 — keep the ponytail: marker with the
host-convention caveat as drafted. F4 candidates: C1 accepted into the
universal set (For all, ~4 lines); C2 and C3 parked with trigger "a pilot Host
B defect this rule would have caught"; C4 and C5 rejected as duplicates/too
narrow. Land as a single commit, record these dispositions in the
consensus-doc and WIP.md.»

Итог по остаткам: консенсус принят; OQ-1 принят (запись в
`dist/host-rules/**` — за changeset'ом реализации IMP-6; этот коммит фиксирует
только consensus-doc и WIP); OQ-2 закрыт (закрытые шесть родов, расширение —
именованный approve через цикл approve); OQ-3 закрыт (метка `ponytail:` с
оговоркой остаётся); F4 — C1 принят (текст в D4 выше), C2–C3 паркованы
(триггер: дефект пилота Хоста B, который правило поймало бы), C4–C5 отклонены.

## Action Items

- **[AI-1]** В changeset реализации IMP-6: внести тексты D1–D3 и принятый C1
  в `dist/host-rules/universal.md` и те же дополнения в
  `dist/host-rules/hosts/docassist.md` (те же секции); scope: task
  (approve OQ-1 получен 2026-12-24; запись в dist — за changeset'ом
  реализации).
- **[AI-2]** Обновить карту «норма → роль» (6a D2) строками D1–D3;
  расширить кап-тест/грепы/фикстуру мерами D5 пп.1–5; scope: task.
- **[AI-3]** Прогнать инъекционный набор IMP-2 D6 против обновлённых текстов;
  зафиксировать отсутствие ложных конфликтов/разрешений; scope: task.
- **[AI-4]** После approve — обновить `WIP.md` (позиция IMP-6, сессия 6b:
  pointer на этот consensus-doc); scope: task.

## Footer

- **Формат:** research-only; код, `SKILL.md`, `roles/`, `helpers/`, `dist/`,
  `draft/` не менялись; `draft/` не редактировался; оконный кап не тратится
  (вне окон v5).
- **Критических findings с невалидным обоснованием:** нет; блокирующих
  возражений ролей нет; вердикт — Resolved (4/4 support, 1 раунд).
- **Остатки оператору:** закрыты диспозицией 2026-12-24 (см. секцию
  «Диспозиции оператора»); остатков нет.
- **Основания:** `sessions/sess-imp2-host-coding-rules/consensus-doc.md`
  (D1–D9, Q-решения), `sessions/sess-imp6-host-coding-rules/consensus-doc.md`
  (D1–D6, тексты 6a, бюджет), `sessions/sess-imp3-subagent-rules/consensus-doc.md`
  (слот `constraints:`, граница ≤100/≤2), `SKILL.md` v1.1.0, `roles/*.md`,
  `dist/RUNBOOK.md`, внешний текст Ponytail (цитата брифа;
  `external: DietrichGebert/ponytail`).

## Термины сессии

- **consilium** — совещательный совет ролей; сила выхода — после диспозиции оператора.
- **universal-набор** — общий английский текст правил для всех хостов; исходный артефакт Council.
- **кап 50** — предел строк секции файла правил (пустые входят, заголовок — нет).
- **лестница Ponytail** — правило «остановись на первой подходящей ступени» против лишнего кода.
- **род ошибки (error kind)** — закрытая категория ошибок (invalid input, not found, access denied, state conflict, external failure, internal error).
- **замечание (non-blocking finding)** — находка Reviewer severity `minor`, не блокирует merge.
- **конвенционный слой** — слой правил, который хост может переопределить; гейт-слой скилла неизменяем.
- **анти-reversed-TDD** — норма скилла: тесты пишутся и запускаются до реализации.
