# Consensus Document — sess-v3-d4-lock-contract

Status: **Resolved** (Clarification Round 1 complete, 1 answered, 0 dismissed; effective version v2).

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-d4-lock-contract

## Decision

Контракт залипшего замка `.lock` для persistence-слоя кода-модератора = **flock-only модель без cleanup-логики**: единственный механизм — эксклюзивный advisory `flock(2)` на файле `.lock` (инкапсулирован в `persistence/`, PID-метка владельца запрещена); очистка после краха не требуется (ядро снимает блокировку при гибели владельца, любой смерти, включая потерю питания); при истечении 30-секундного ожидания захвата — стоп и эскалация оператору через стандартный эскалационный путь (`EscalationRecord` + `escalation.opened`, поле `reason`), модерирующие действия модератора запрещены; старт модератора на не-локальной файловой системе — fatal pre-flight (whitelist ext4/xfs/btrfs/zfs + коды ошибок EREMOTE/EXDEV).

## Rationale

- **CA-3 (operator, authoritative):** модель A — только ядровый замок (залипание блокировки невозможно по конструкции); поведение при таймауте A — стоп и эскалация (без ожидания, убийств, снятия чужого замка).
- **R&S finding 1 (critical→positive):** `flock(2)` освобождается ядром при terminate владельца (man flock(2)/fcntl(2)); пункт «cleanup не требуется» верен для локальных ФС.
- **R&S finding 3 + Round 1 (whitelist):** flock на NFS не даёт гарантий эксклюзивности → fatal pre-flight вместо README-предупреждения (позиция Architect: whitelist надёжнее blacklist; R&S: дополнить проверкой EREMOTE/EXDEV против bind-mount/overlayfs, флаг в payload, не блокер).
- **Architect F3 (converged):** единый эскалационный путь (без отдельного события `lock.timeout.escalated`) — Maximum simplicity, без дублирования маршрутизации.
- **Architect F1 (converged):** acquire/release в `persistence/`, вызывает orchestrator — слой `persistence/` не зависит от `orchestrator/` (§Layer 1 Boundaries).
- **HCD F1/F2/R1/R2 (converged):** эскалационное сообщение двухкейсное (занято чужим процессом / невозможно создать), самодостаточное, с инструкцией выхода (fuser → проверка, что PID принадлежит коду-модератору; нет процесса → перезапуск; есть → остановить копию).
- **Convergent (все три, Round 1):** `fallback_strategy=none` — молчание оператора = сессия стоит; автоматический перезапуск без замка запрещён (детерминированный риск двух писателей; целостность выше доступности).

## Subjects with Outcomes

| Subject | Status | Notes |
|---|---|---|
| SUBJ-301 модель блокировки | agreed | flock-only; PID-метка запрещена (явно отвергнутая модель фиксируется в спецификации); `.lock` — пустой маркер, content-ignore директива |
| SUBJ-302 детекция мёртвого владельца | agreed (as dissolved) | PID-детекция снята как предмет контракта (нечего детектировать); переиспользование PID неактуально; живый-но-зависший владелец покрыт эскалацией |
| SUBJ-303 безопасное освобождение | agreed | освобождение не является операцией модератора вообще; путь — эскалация; запрещены: ждать дольше, убивать процессы, снимать чужой замок, повторять захват |
| SUBJ-304 fallback + crash-resume | agreed | fallback `.lock` не заводит (заморожен, не правим); crash semantics без модификаций; readers без замка, фазовые файлы — после release writer'а |

## Conflicts & Disagreements

Resolved внутри Round 1:
- HCD F5 (видимый consequence при молчании → «перезапуститься без замка») vs anti-two-writer → контр-предложение принято единогласно: `fallback_strategy=none`, молчание = блокировка до явного решения.
- R&S Q2 (повтор захвата на NFS) vs одноразовость → отказ от повтора (повтор = гонка).
- Отдельное событие `lock.timeout.escalated` vs стандартный `escalation.opened` → стандартный путь + поле `reason` (Architect, поддержано).

## Reservations

— None — (все concerns Round 1 разрешены в open items не-блокирующего класса)

## Open Questions

1. Формат/длина текста эскалационного сообщения (поля, ≤1 команда fuser/ps, plain language) — специфицировать при правке `execution-runtime` (цикл ② plan).
2. Точный API `persistence/` (mount-check, acquire/release — единая точка входа vs функции) и различение errno в прозе — уровень плана цикла ②.

## Material Questions (per role)

— None — (материальных операторских вопросов от ролей нет; единственный операторский выбор — ниже, Post-Council)

## Action Items

- [ ] AI-1a Внести контракт в `docs/spec/execution-runtime/index.md` §Persistence Mechanics + расширение enum `escalation_reason` в `docs/spec/service-contract/index.md` §EscalationRecord (+1 значение **`infrastructure-error`** — операторский выбор 2026-12-04) — через Documentation Worker после approve, одним пакетом: flock-only, content-ignore, запрещённая PID-модель, таймаут→эскалация (reason `infrastructure-error`), fatal ФС-whitelist, fallback_strategy=none, readers-правило. `scope: task · subjects: SUBJ-301…304`
- [ ] AI-1b Открытый вопрос формата эскалационного сообщения и API `persistence/` — carry into план цикла ② (task-brief цикла ②). `scope: task · subjects: SUBJ-303`
- [ ] AI-1c Проверить на имплементации цикла ② рекомendацию R&S `.gitignore`-строку в `.lock`-директиве (вероятно не требуется: runtime state вне git по §Session Directory Contract). `scope: task · subjects: SUBJ-301`

## Task Findings

- [high] SUBJ-301 — NFS/сетевые ФС: flock не гарантирует эксклюзивность → fatal pre-flight whitelist + EREMOTE/EXDEV флаг (R&S; окно bind-mount/overlayfs принято как наблюдаемое, не блокирующее)
- [high] SUBJ-303 — эскалационный payload без ветки действий = оператор зависает на «что теперь»; mitigation: двухкейсное самодостаточное сообщение с инструкцией выхода (HCD, Architect F5)
- [medium] SUBJ-303 — дублирование эскалационного пути новым событием → стандартный EscalationRecord+escalation.opened (Architect F3)
- [medium] SUBJ-301 — содержимое `.lock` — потенциальный источник audit-аномалий → content-ignore директива + запрет записи (R&S)
- [low] SUBJ-304 — TOCTOU readers при rename — покрыт существующим atomic rename + «tolerate missing last phase file» (R&S)

## Project-Wide Findings

— None —

## Post-Council Clarifications

Resolved: Consensus Document effective version: v2 (Clarification Round 1 complete; 0 unresolved; status Resolved (clarifications answered)).

- [x] Q1 (Architect + HCD): значение `escalation_reason` для lock-таймаута — финальный enum не содержит подходящего значения. · **ответ оператора: A-широкое** — расширить перечень значением широкого технического класса (спор замка, зависания, перегрузки, сбои ФС и пр.), кандидатное имя `infrastructure-fault`; окончательное имя — финальная развилка оператора ниже. · Options: [A расширение enum / B переиспользование] — **A**

## Clarification Supplement Log

Answers: Q1=A-wide (`answers.md`, questionnaire_version 1, supplement_rounds_used 1/2; brief v3 hash sha256:7bc533ea…2fb9 pre-amendment). Dismissed: — . Unresolved-archived: — .

| Роль | Subject | Pre | Post | Delta |
|---|---|---|---|---|
| Architect | SUBJ-303 | A-vs-B, предпочтён lock-contention | широкий класс, имя `infrastructure-fault` | согласен; класс = техотказы инфраструктуры любой локальности (вкл. потерю сети LLM-провайдера), КРОМЕ отказов модели как контента/семантики |
| Human-Centric Designer | SUBJ-303 | отдельный reason нужен (QO2) | широкий класс, имя `infrastructure-error`; UI: единая метка + раскрываемые примеры (deadlock, hang, OOM, FS unresponsive, timeout upstream) | уточняю имя (fault→error: «отказ оборудования» vs «условие эксплуатации») |
| Reliability & Security | — | — | — | не пересматривался (материальных вопросов нет) |

**Финальный операторский выбор (2026-12-04):** имя значения enum — **`infrastructure-error`** (выбран вариант HCD поверх кандидата Architect `infrastructure-fault`; content класса идентичен). Границы класса (конвергентно): покрывает технические отказы инфраструктуры (спор замка, зависания, перегрузки, сбои ФС, недоступность внешних сервисов), не покрывает отказ модели как контента/семантики (там — существующие information-gap/risk-threshold-breach).

Контрактные последствия ответа: AI-1a расширяется — правка enum в `service-contract` §EscalationRecord (+1 значение широкого класса) пакетом с правкой `execution-runtime`, Documentation Worker, после approve.

## Footer

Активные BLG: BLG-sess-sel-3 (precondition цикла ④), BLG-sess-sel-2, BLG-sess-swi-3, BLG-sess-fix-1/2/5/6/7 (D1); разрешено с прошлой сессии: нет. Gate ledger: 0 marks received, 0 retained.
— Cost baseline: duration≈55min · touchpoints=4 · replays=0 [no anomaly detected by operator during observation; provenance: wal.jsonl phase timestamps + operator replies observed]

## Downgraded Critical Findings

— None — (critical-находка R&S №1 — подтверждение корректности, не дефект)
