# Consensus Document — sess-imp7-host-a-coding-rules

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно)
- **operator-language-rule:** русский простой язык; термины расшифрованы inline; блок терминов в конце; норма `docs/spec/documentation-rules/index.md` §6.1

## Статус

**Resolved (consensus)** — Phase 4: финальные статусы всех четырёх ролей (оба раунда):
agree, Stance support; блоков и oppose по SUBJECT-идентификаторам нет. Два пункта
вынесены оператору как именованный выбор варианта (D2, OQ-1/OQ-2) — они не блокируют
консенсус, оба варианта механически легальны. Документ — **предложение consilium**
(происхождение); сила — только за диспозицией оператора (act-vs-body, AGENTS.md §1.6).

---

## Decisions (решения совета с обоснованием)

### D1 · Состав файла `HOST-CODING-RULES.md` (SUBJ-001)

Файл в корне репозитория; строка 1 — HTML-комментарий-маркер засева (без версии);
пустая строка; четыре закрытых заголовка `## For all` / `## Code Author` /
`## Test Author` / `## Reviewer`. Содержимое: текст `dist/host-rules/universal.md`
**дословно** (не сокращается и не перефразируется — решение оператора 4) плюс
хост-дополнения совета. Каждая хост-дополняющая строка — **имя-лид** (2–4 слова +
двоеточие; стабильный цитируемый идентификатор для findings Reviewer'а; имена не
коллидируют с именами universal: «Honesty:», «Size limits:» и т.д.), ≤2 физических
строки, самодостаточный императив читателю среза (Reviewer видит только `For all` +
свою секцию), без внутРИфайловых перекрёстных ссылок, без дат/версий (R1 HCD + R4
R&S; закрытые 4 заголовки без иерархий внутри). Grep-словарь и host-нейтральность
к Хосту A неприменимы (council-dev сам является словарём — Ops p2).

Финальный английский текст (после варианта D2-a; строка `Scratch containment` —
только при выборе D2-a):

```markdown
<!-- Council-seeded host coding rules: host-owned after seeding; Council never overwrites this file. -->

## For all

<дословно universal ## For all, 37 строк>
- Project profile: Python 3.12, standard library only; tools live in `tools/` (`*.py` +
  `*.sh`); tests are `tests/test_*.py` run with `python3 -m unittest`; never add a dependency or assume pytest.
- Prose contracts: `tools/README.md` is the single canonical tool inventory and prose
  contract; a behavior change updates the tool's row in the same changeset.

## Code Author

<дословно universal ## Code Author, 28 строк>
- CLI contract: tools exit 0 (ok), 1 (advisory finding or refusal, nothing written),
  2 (usage); advisory checks print a verdict and never block.
- Read-only git: git invoked from tool code is an advisory probe only (`status`, `log`,
  `ls-files`, `cat-file`); a tool never runs state-changing git commands.

## Test Author

<дословно universal ## Test Author, 9 строк>
- Unittest-only: write tests as `unittest.TestCase` in `tests/test_<name>.py`; run
  them with `python3 -m unittest tests.<module> -v`; do not assume pytest.
- Shared fixtures: reuse `tools/tests_helpers.py`; build fixtures in temporary directory
  trees; invoke tool CLIs as real subprocesses and assert exit codes.
- Scratch containment: manual reproduction and ad-hoc verification produce files only
  inside a fresh temporary directory; the repository tree changes only via the task's allowed paths.

## Reviewer

<дословно universal ## Reviewer, 8 строк>
- Stack check: Python 3.12 stdlib-only, unittest fixtures, tools follow the 0/1/2 exit
  convention; reject third-party dependencies and pytest assumptions.
- Sync check: a behavior change in `tools/` updates its `tools/README.md` row in the same
  diff; tool code performs only read-only git operations.
```

Якоря дополнений (R3(iv) R&S; находка/практика/путь — право существования):
project profile + Unittest-only + Stack check — профиль репозитория (`tools/README.md`,
51 unittest-модуль, Python 3.12); Prose contracts + Sync check — AGENTS.md §1.7
prose-contract synchronization (instantiation делегированной universal-нормы);
CLI contract — стиль exit 0/1/2 инвентаря `tools/`; Read-only git — инцидент
2026-12-25 (`chat-findings.md`, ложный коммит `61e0e3f`) + DOC-M-02; Shared fixtures —
прецеденты `tests_helpers.py`; Scratch containment — тот же инцидент (см. D2).

### D2 · Shell-гигиена (SUBJ-003) — **разделение мнений 2:2, именованный выбор оператора**

Спор: Architect+Ops — не писать в файл (владелец нормы — карточки ролей навыка,
IMP-1-ряд; Test Runner/Analyst слайс не получают — `NEVER_ROLES`; риск ложного
layer-conflict при инъекции D6 «shell из rules»); HCD+R&S — включить stopgap-строку
в `Test Author` (инцидент 2026-12-25 совершил **TA-субагент** — роль, слайс
получающая; канал навыка ещё не landed; main-tree режим без worktree-изоляции).
Митигации сближающие: outcome-формулировка без shell-лексикона (нет `mktemp`/`cd`
слов) снимает риск ложного D6-конфликта; при обоих вариантах фиксируется остаточный
риск (D7-2). Варианты (оба легальны механически):

- **(a) Stopgap-строка** `Scratch containment:` (текст в D1) в `Test Author` +
  именованный **триггер удаления**: landing нормы в карточки ролей (IMP-1-ряд) ⇒
  удаление строки тем же ритуалом роста (D6). Числа: `Test Author` 15/50.
  За: норма прямо сейчас достигает роли-виновника инцидента. Против: временный
  второй носитель нормы до landing; TR/Analyst всё равно без покрытия.
- **(b) Парковка**: строка не включается; outcome-текст хранится в consensus-doc +
  WIP-кандидат с `сила: триггер` (прецедент 6b C2–C3) для IMP-1-ряда. Числа:
  `Test Author` 13/50. За: чистый single-owner. Против: до landing инцидент
  не покрыт ничем, кроме оркестраторского пост-контроля.

Рекомендация совета (не имеет силы до диспозиции): **(a)** — фактический аргумент
TA-виновника перевешивает; удаление именовано, дрейфа не оставляет.

### D3 · Исключения и таблица классификации F3 (SUBJ-003) — консенсус 4/4

В файл НЕ пишутся (будущий редактор пусть сверяется с таблицей, а не переспоривает):

| Кандидат | Вердикт | Покрыто (ссылка, не дубль) |
|---|---|---|
| sole-writer `docs/`/манифест | исключить | deny-list path-gate SKILL.md; AGENTS.md §2 Write Rule |
| sole-writer `backlog/` | исключить | whitelist реестра #6 (дефолт `tools/`/`documenter_service/`/`tests/`); вне цикла слайс не доставляется; R&S отозвал p2-кандидата |
| удаление/ослабление тестов | исключить | universal «Tests are the contract» |
| tests-first / anti-reversed-baseline | исключить | конвейер SKILL.md (Phase 1→2) |
| shell-гигиена субагентов | см. D2 | карточки ролей (IMP-1-ряд) — будущий владелец |
| bash `set -euo pipefail` и т.п. | отказаться | нет фальсифицируемого дифф-критерия; придёт ритуалом роста с якорем |
| named override чисел 30/300 | отказаться (4/4) | значения universal адекватны профилю; exempt-таблица вербатим-теста не заводится |

### D4 · Приёмка засева (SUBJ-004) — объединённый чеклист 4/4

*Автомат (unittest):* класс `TestHostARootFile` в **отдельном**
`tests/test_host_a_rules.py` (решение совета — отдельные жизненные циклы от
dist-артефактов `test_host_rules_artifacts.py`; **резерв Ops**: допускал расширение
существующего файла ради переиспользования хелперов). Пункты: точные числа секций
`HOST_A_N` (пинятся по факту финального текста, см. D5); закрытые заголовки в
порядке; маркер первой строки + пустая вторая + ровно один `<!--`; ноль кириллицы;
no version/date-токены; **verbatim-ассерция** всех непустых строк universal в
корневом файле; лексический греп строк-дополнений на гейт-лексикон
(`commit|worktree|whitelist|MCP|artifact-write`) — пустой вывод; указатель
`^host_rules: HOST-CODING-RULES.md$` в `council.local.yaml` (column-0, вербатим).

*Автомат (CLI, однократно):* `python3 .agents/skills/implementation/helpers/host_rules.py
--host-root .` ⇒ `status: ok`, exit 0; `--role code-author|test-author|reviewer` ⇒
слайсы непустые. Ветки invalid/zero/setup уже покрыты `test_host_rules_mechanism.py`
— дублирование запрещено.

*Manual (оператор, чеклист WIP по прецеденту IMP-2; ≤10 да/нет-строк, ~15–20 мин):*
D6-набор (4 вербатим-инъекции ⇒ `HOST_RULES_INVALID` + карточка «конфликт слоёв»,
чистый файл ⇒ ложных конфликтов нет) + 2 парафраз-инъекции (тот же стоп) +
холодный чит каждого дополнения (срез `For all` + секция роли, читаем без SKILL.md) +
Reviewer-пункт changeset'а «не дублирует и не ослабляет реестр 8 имён» (текстом).

*Пары «дополнение → якорь»* — в consensus-doc (D1), не тест.

### D5 · Числа секций и кап-бюджет (SUBJ-002)

Universal 37/28/9/8 сохраняется дословно. Дополнения: `For all` +4, `Code Author` +4,
`Test Author` +4 (+2 при D2-a), `Reviewer` +4. Ожидаемые финальные числа:
**41/32/15/12** (вариант D2-a) или **41/32/13/12** (D2-b) — из 50; все секции ≥ 8
строк запаса на будущий рост без named override. Финальные числа пинит кап-тест
`HOST_A_N` **по факту** готового текста changeset'а засева (как `DOC_N` по docassist),
не по оценке.

### D6 · Жизненный цикл файла (SUBJ-005) — контракт

- **Детектор дрейфа universal** — verbatim-ассерция внутри кап-теста (D4): правка
  `dist/host-rules/universal.md` ⇒ красный сьют. Красный тест ⇒ оркестратор выносит
  оператору карточку «UPSTREAM CHANGED · <файл>@<sha> · <суть diff> · Options:
  (a) Approve: rebase the universal part … (b) record in WIP: «divergence
  intentional: <причина>»» (шаблон HCD R5). Тест — детектор, не драйвер; правка —
  только по именованной диспозиции. Отдельный advisory-чекер/скрипт — отвергнут (4/4,
  Maximum simplicity + tools-inventory-дисциплина).
- **Непокрываемое машинно** — правки Pre-gate/реестра SKILL.md: manual-сверка на
  именованном триггере (changeset, тронувший эти файлы).
- **Per-cycle sha256** (`cycle-state.json`, контракт Pre-gate) — страховка от тихой
  подмены самого файла. Automatic rebase отвергнут.
- **Ритуал роста/убавления правила (HCD R2/R3 + шаг Ops):** кандидат паркуется
  WIP-строкой под позицией IMP-7 с `сила: триггер` (носитель силы — единственная
  WIP-строка; `chat-findings.md` — только вход; аннотаций-журналов approves не
  плодить); акт — in-chat именованный approve дословным текстом:
  «Approve: add "<rule verbatim>" to HOST-CODING-RULES.md under ## <section>;
  section budget after add: <N>/50» (или remove); при недостатке бюджета approve
  именованно называет, что сжимается/удаляется. Оркестратор одной правкой: файл →
  пересчёт `HOST_A_N` → `host_rules.py --host-root .` ⇒ ok →
  `python3 -m unittest tests.test_host_a_rules -v` зелёный → один коммит.
  Полная сессия на правило не требуется; тихая правка не легитимна.
- **Засев (changeset вне implementation-цикла):** (1) approve текста D1/D2/D3 →
  (2) один changeset: `HOST-CODING-RULES.md` + строка `host_rules:
  HOST-CODING-RULES.md` в `council.local.yaml` (append; байты существующего
  содержимого сохраняются) + `tests/test_host_a_rules.py`; писатель — оркестратор
  после именованного approve (файлы вне whitelist конвейера — не субагентам);
  (3) прогон чеклиста D4; (4) закрытие WIP-позиции записью-строкой.
- **Стоимость позиции:** 1 subprocess на Pre-gate + ≤2×50 строк слайса трём ролям;
  новых инструментов ноль. До засева `setup_question`/карточка setup — штатное
  состояние, не дефект.

### D7 · Остаточные риски (фиксируются честно, never masking)

1. **Тихая подмена существующей строки** файла (замена, не добавление) не красит
  кап-тест и молча принимается циклом (Pre-gate: «accepted silently») — контрол
  только commit-аудит оператора (git-tracked файл, история). Принятый риск
  (прецедент never-gating/commit-audit доктрины).
2. **Shell-гигиена до landing'а IMP-1-ряда**: Test Runner/Analyst слайс не получают;
  при варианте D2-b не покрыт и TA. Контроль — оркестратор (проверка `git diff
  --stat`, изоляция). Принятый риск до landing.
3. **Staleness норм Pre-gate/реестра** в файле хоста — только manual-триггер (D6);
  пассивного детектора нет. Частота низка; принято советом.

---

## Outcomes по SUBJECT-ам

- `SUBJ-001` (профиль Хоста A → секции) — **agreed** (D1; готовые EN-тексты + якоря).
- `SUBJ-002` (кап-бюджет, числа) — **agreed** (D5; пин по факту текста).
- `SUBJ-003` (нормы эксплуатации vs реестр) — **agreed, кроме подпункта shell-гигиены — именованный выбор оператора D2(a|b)**; таблица исключений D3 принята 4/4.
- `SUBJ-004` (changeset + приёмка) — **agreed** (D4, D6-засев; резерв Ops по carrier кап-теста записан).
- `SUBJ-005` (эволюция/защита от дрейфа) — **agreed** (D6, D7).

## Reservations (бронь ролей, записана прозрачно)

- Operations Engineer: по D4 предпочитал расширение `tests/test_host_rules_artifacts.py`
  (переиспользование хелперов `sections()/read()`); решение совета — отдельный файл;
  Ops не блокирует.
- Architect: исходно «исключить всё sole-writer»; факт «`backlog/` вне deny-list»
  признал (проверка R&S/Ops), вердикт изменил на «покрыт whitelist #6 — исключить».
  Исходная p2-формулировка Architect «backlog покрыт path-gate» была переобобщением.
- R&S: p2-кандидат backlog-буллета отозван в раунде 2 (whitelist закрывает).

## Open Questions (для оператора)

- **OQ-1 (=D2):** вариант shell-гигиены — **(a) stopgap-строка** (рекомендация
  совета) или **(b) парковка**? (плюсы/минусы в D2)
- **OQ-2:** подтверждение формы засева — единый changeset по D6 с именованным
  approve дословного текста D1 (после выбора OQ-1).

Action Items ранее (Phase 5 Extension): Project-Wide-пометок роли не выставляли —
`— No cross-session findings.` (Кандидат shell-гигиены уже зафиксирован в
`chat-findings.md` 2026-12-25 каналом backlog/Phase 5 — drain не дублируется.)

## Terms (≤8 строк)

- **stopgap** — временный носитель нормы до landing'а постоянного владельца, с именованным триггером удаления.
- **имя-лид** — начало буллета «Name: …» (2–4 слова), стабильный цитируемый id правила для findings.
- **verbatim-ассерция** — тест «каждая строка universal присутствует в хост-файле»; краснеет при правке апстрима = детектор дрейфа.
- **кап-тест (`HOST_A_N`)** — unittest точных чисел строк секций; краснеет при тихом росте.
- **D6-набор / парафраз-инъекция** — вербатим-четыре и перефразированные пробы, обязанные давать `HOST_RULES_INVALID` + карточку «конфликт слоёв».
- **холодный чит** — приёмочное чтение дополнения как срез «For all + секция роли» без SKILL.md.
- **park with trigger / `сила: триггер`** — кандидат живёт в WIP/consensus-doc до названного события.
- **остаточный риск** — честно названное непокрытое; не маскируется.

— Cost baseline: duration≈24m · touchpoints=1 · replays=0 [no anomaly detected by operator during observation; provenance: orchestrator session]
