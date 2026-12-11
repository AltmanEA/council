# Consensus Document — sess-v3-opassistant-lc

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-opassistant-lc

## Вердикт

**Resolved** (4/4 agree, 1 раунд обсуждения; stance support у всех ролей).
Расширяет consensus `sess-v3-operator-assistant` (2026-12-03): lifecycle-функции
добавляются к v1-набору, WIP-задача реализации переопределена ниже.

## Решение

### 1. Принцип: Lifecycle Scope ≠ Moderator (SUBJ-106) — согласовано всеми

Ассистент получает **операции жизненного цикла** как подготовительно-исполнительские
процедуры; ядро управления консенсусом (агрегация статусов ролей, Phase 4/5
Extension, EscalationRecord, CA-2/CA-3) остаётся запрещённым и зарезервированным
за code-Moderator (D4). Граница фиксируется в SKILL.md отдельной секцией
**«Lifecycle Scope»**: перечень операций-интерфейсов
`{materialize_engine, verify_sync, freeze_tag, open_gate, close_gate, build_dist,
classify_bump, propose_changeset, build_dist_dryrun}` с prose-сигнатурами (вход →
ожидаемый результат). D4 при появлении реализует **ту же абстракцию в коде**;
negative-contract v1 остаётся непререкаемым. Риск «закрыть consumer-gated DEFER
D4 заодно» управляется документированным разделением: Ассистент = подготовительные
операции цикла, D4 = контроль исполнения фаз.

### 2. Исполнительская модель (SUBJ-101) — согласовано всеми

- **Subagent Ассистента** — только чтение, анализ, формирование candidate-действий;
  shell НЕ вызывает.
- **Исполнение shell-команд** (git tag, `gen_engine.sh`, `build.sh`, проверки) —
  **только оркестратор** по процедурному контракту SKILL.md. Граница read→execute
  закрыта: Ассистент подготавливает команду целиком, оркестратор исполняет.
- **Необратимые/дорогие операции** — двухшаговый протокол propose→approve→execute
  (см. п. 3).

### 3. Матрица автономности (SUBJ-101…105) — согласовано всеми

Три уровня: **автономно** (show-only, оператор видит строку), **операторское «go»**
(двухшаговый propose→approve→execute), **запрещено** (абсолютное правило контракта).

| Операция | Уровень | Примечание |
|---|---|---|
| Materialize engine (`gen_engine.sh <pin>`), `check_engine_sync`, `check_gate_preflight`, kickoff-генерация сессий окна | автономно | pre-flight строка `LIFECYCLE PREPARE · <operation> · status · proceed` |
| Сбор статусов/счётчиков сессий окна (completed/aborted/invalid — механическая сверка артефактов по arbiter rules 2/4) | автономно | сводка обязана нести барьер «ASSISTANT PREPARED — not a verdict» |
| Контроль неизменности `draft/` в dogfood/gate-окнах | автономно (guard-процедура оркестратора) | хэш на kickoff каждой сессии окна + phase-boundary в окне + post-consensus; одиночные сессии — kickoff-only advisory |
| `check_forward_port` аудит, `test-dry-run.sh` dist | автономно | advisory-вывод в строку |
| Классификация версий (`classify_bump.py`), propose changeset | автономно | read-only замеры + предложение |
| Сборка dist в `out/` (`build.sh` + dry-run) | автономно | implementation-артефакты, вне Documenter |
| **Запуск каждой сессии окна** | операторское «go» | окно не открывается без «go»; единый чеклист-строка на окно |
| **Freeze-тег** (`git tag -a draft-freeze-N <sha>`) | операторское «go», двухшаговый | approve обязан явно содержать имя тега и sha (называние объекта по AGENTS.md §2); dry-run/snapshot proposes перед исполнением |
| **Открытие gate-окна** (после `check_gate_preflight → OK`) | операторское «go» | pre-flight ритуален (rule 8), решение открывать — оператор |
| **Verdict арбитра (`GATE VERDICT: PASS|FAIL`)** | **запрещено** | полномочие арбитр-сессии; утверждение — оператор (rules 5/7) |
| **Версии: запись в `docs/`/манифест** (`bump_version.py`, `gen_manifest.py`) | **запрещено Ассистенту** | только Documentation Worker после approve; hybrid: propose пакетом (одна проверка), исполнение по частям сразу после approve группы, без накопления |
| **Установка dist в `../council/`** (`install.sh`/`update.sh` за пределы `out/`) | **запрещено абсолютно** | нарушение = abort + escalate; единственный путь в operational — switch-over-процедура |
| Коммиты, движение существующих тегов/пинов, удаление пинов, правки `fallback/`, `.engine/` | **запрещено** | унаследовано из v1 negative-contract + §1.8 |

### 4. Форматы и прозрачность (SUBJ-102/107) — согласовано всеми

- Строка подготовки: `LIFECYCLE PREPARE · <operation> · status:<ok|fail> · proceed|halt`.
- Сводка окна — двусоставная: `ASSISTANT PREPARED — not a verdict` (статусы,
  счётчики) + разделитель + `[AWAITING OPERATOR ACTION]`; при ≥1 invalid/aborted —
  маркер `[WINDOW INCOMPLETE]` и **отдельная видимая строка на каждую**
  invalid/aborted-сессию со ссылкой на её consensus-doc и краткой причиной.
- Push-канал для invalid/aborted не вводится (оператор участвует в каждой сессии
  как fallback-Moderator; batch post-window + строки сводки достаточно).
- Операторские точки окна: запуск окна, freeze-approve, (для gate) утверждение
  вердикта; версии — approve группой ≤3 элементов с мгновенным исполнением.

### 5. Деградация и целостность трасс (SUBJ-101) — согласовано всеми

- Незакрытая pre-пара WAL подготовки без post при следующем чтении = дефект →
  stop-and-escalate (таймеров в fallback нет; post-factum-контроль).
- Отсутствие строк подготовки = «Ассистент не участвовал», оркестратор работает
  по текущей практике (наследие v1).

### 6. Порог полной автономии — согласовано всеми

Полная автономия (снятие части «go»-точек) — не ранее **5 завершённых dogfood-окон
с нулём инцидентов подготовки** (инцидент: FAILED preflight, INVALID из-за правки
`draft/`, неверный пин). Метрика рентабельности — R4 baseline (duration/replays).

## Subjects — итоги

| Subject | Исход |
|---|---|
| SUBJ-101 dogfood-окна | agreed — подготовка автономно, запуск сессий операторским «go», guard draft/ — процедура оркестратора |
| SUBJ-102 gate/арбитр | agreed — preflight+счётчики автономно, вердикт запрещён, открытие окна оператором |
| SUBJ-103 freeze-теги | agreed — двухшаговый propose→approve (тег+sha явно)→execute оркестратором |
| SUBJ-104 версии | agreed — classify/propose автономно, write только Worker, гибрид propose-пакет/execute-по-частям |
| SUBJ-105 dist | agreed — build в out/ автономно, установка в operational запрещена абсолютно |
| SUBJ-106 граница Moderator | agreed — Lifecycle Scope секция + наследуемые prose-сигнатуры, negative-contract непререкаем |
| SUBJ-107 операторские точки | agreed — минимальный набор «да» + форматные барьеры, batch-чеклист |

## Reservations

- **Ops:** непрерывный guard вне окон — только advisory (цена false-positive выше
  пропуска); порог автономии привязан к R4-базлайну.
- **HCD:** форматный барьер сводки и «одна строка на каждую неудачную сессию» —
  обязательны, иначе доверие к сводке подменяет вердикт.
- **R&S:** двухшаговый протокол и абсолютный запрет install — строки negative-contract
  в SKILL.md, не устная договорённость.

## Open Questions

- Точная форма строки `LIFECYCLE PREPARE` (поля, порядок) — фиксируется при
  написании SKILL.md, сверяется с форматом pre-flight Стартового ритуала.
- Отношение Ассистента к forward-port аудиту hotfix'ов (`check_forward_port.py`)
  как к периодической функции — включить в v1 или v2 набора; дефолт — advisory
  по запросу.

## Action Items

- `scope: task` — переписать WIP-задачу «Operator Assistant v1 implementation»:
  SKILL.md включает секцию Lifecycle Scope (prose-сигнатуры), двухшаговый протокол,
  расширенный negative-contract (install в operational, вердикт, автономный git tag),
  форматы строк; subagent-контракт — read-only.
- `scope: task` — реализация через implementation-цикл после операторского proceed.
- `scope: task` — после 5 окон с 0 инцидентов: пересмотр «go»-точек (полная автономия)
  и порога спеки.

## Project-Wide Findings

- [x] (нет принятов) — находки остались в границах задачи; `Project-Wide` не помечено.

## Critical findings downgraded (transparency)

- Критические находки R&S (#1 тег/пин, #2 install→../council) закрыты в раунде 1
  принятием mitigations; понижены самими авторами до high/закрытых, не даунгрейдом
  за невалидное обоснование.

## Backlog mention

— No cross-session findings. (Активные BLG: BLG-sess-fix-1/2/5/6/7, BLG-sess-swi-3,
BLG-sess-sel-2/3, BLG-sess-v3--2/3/4 — см. WIP «v3 development cycle».)

---
— Cost baseline: duration=~45min wall-clock (оркестратор, от формулировки оператора до consensus; provenance: orchestrator wall-clock) · touchpoints=1 (стартовое расширение функции оператором) · replays=0 [no anomaly detected by operator during observation; provenance: orchestrator observation]
