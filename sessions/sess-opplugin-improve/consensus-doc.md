# Consensus Document — Пробный консилиум по улучшению плагина operator_dialog

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (пробная ad-hoc сессия вне окна; цель — проверить работу плагина operator_dialog на реальной сессии)

**Вердикт:** `conditionally-resolved` — Architect support-with-concerns, R&S
support-with-concerns, HCD support-with-concerns. Оппозиции нет
(oppose/blocked-escalation = 0). Направление fully agreed; условия закрытия
резерваций выразимы в converged-списке (P0 до любых расширений).

**Объект:** `.opencode/plugins/operator_dialog/` + `tools/operator_dialog_core.py`
(implementation-файлы; в этой сессии ничего не менялось — только анализ).
Основание: task-brief `sessions/sess-opplugin-improve/task-brief.md`,
Phase 2 review (три роли), Phase 3 (один раунд обсуждения), Phase 4
(consensus check).

---

## Консенсус-решения (D-итоговый приоритизированный список)

### P0 — блокирующие до любого live-расширения ветвей

- **D1. Live-пилот одним прогоном** (SUBJ-4/6/3): живой прогон в настоящем TUI
  (не API-драйв) — (а) видимость synthetic-отчёта ЗАВЕРШЕНИЯ для оператора;
  (б) metadata-доезжаемость пунктов (в)–(г) архитектуры §7; (в) кап
  АВТОПРОДОЛЖЕНИЯ на медленной модели. Converged всеми тремя ролями
  (Architect «до кода», R&S P0-пилот, HCD пилот-блок). Без пилота ветвь
  ЗАВЕРШЕНИЕ считается недоказанной для оператора.
- **D2. Claim/lock global-budget + фикс reset startedAt** (SUBJ-3): инкремент
  `GLOBAL_DAILY_ITERATIONS` — read-modify-write без lock/CAS (index.ts:961/1020)
  → claim-паттерн или короткий lock вокруг записи (зеркально фиксу находки 3
  пилота С12); `chainForAttempt` reset `startedAt` — зафиксировать семантику в
  D4 (одна строка) или привести к wall-clock цепочки. Все три роли: гонки
  экземпляров ломают доверие к статусам.
- **D3. Visibility-минимум** (SUBJ-4/3): одна строка «ход завершён агентом,
  секретарь не вмешался» вместо молчаливых выходов (ЗАВЕРШЕНО АГЕНТОМ ≠ тишина);
  confirm-строка после interrupt-and-serve («серия прервана вашей репликой»).
  Converged (Architect #6/#7, R&S P1-visibility, HCD improvements).

### P1 — после P0

- **D4. Модуль InstanceCoordination** (SUBJ-6): минимальный модуль-владелец
  поверх существующих механизмов (boot-lock, completion-маркер, storage-зеркала):
  пер-ессионный ключ `awaiting:<sessionKey>` (F-R5 внутри), дедуп ветвей,
  fencing судьи. Не переписывать всё — инкапсуляция трёх разрозненных хотфиксов
  в один API «один экземпляр делает работу».
- **D5. Пре-фильтр судьи** (SUBJ-2): только явные правила 2/4 (awaiting/stop_word
  → ДИАЛОГ без side-сессии); судья остаётся при неопределённых фактах; D2
  (анти-инъекционная асимметрия: судья лишь направляет в ДИАЛОГ) не ослабляется.
  Отдельная правка от экранирования ввода судьи (F-R2) — не объединять.

### P2 — после живого kap-drill (D1)

- **D6. Генерация JS-констант из python-ядра** (SUBJ-6): JSON-manifest констант/
  вердиктов (JUDGE_D/A/Z/S, RESPONSE_ID_RE, формат блока) — eliminar ручной
  sync-класс silent-drift (F-A1); путь к core — единоточечный параметр сборки.
- **D7. Fencing промпта судьи** (SUBJ-2): экранирование/delimiters внутри блока +
  лог raw-вывода судьи для post-hoc аудита инъекций. Дешёвый немедленный патч;
  пре-фильтр (D5) его не заменяет.

### P3 — по решению оператора (Instant operator approval)

- **D8. Зеркальная команда-включатель** (SUBJ-5): «секретарь обратно» как класс
  предиката у STOP_WORD; симметричный контроль (F-H1 — cheapest fix, high trust).
- **D9. Consent на первое ветвление** (SUBJ-5): раскрытие на первом ЛЮБОМ
  ветвлении (ДИАЛОГ тоже), а не только на АВТОПРОДОЛЖЕНИИ (F-H5).
- **D10. Понятные формы** (SUBJ-1/4): «СБОЙ ПЛАГИНА» → «Секретарь не смог
  завершить цикл»; убрать «Дальше: ничего не требуется» при cap-исчерпании
  (F-H6/F-H7).
- **D11. Hard-stop точка расширения** (SUBJ-4): отметить в спеке
  `ctx.session.interrupt` (зонд OQ-1) как future-задачу — soft-only D5 остаётся
  явным временным решением (F-A5).

### Отложенное согласованно (all three against)

- **Консолидация капа / схлопывание triple-guard** (F-A7/R4): запрещена до
  живого kap-drill (D1). Architect counters прямо, R&S откладывает до P0-пилота,
  HCD — только внутренний рефакторинг без изменения цикла.

---

## Subjects with outcomes

| Subject | Outcome |
|---|---|
| SUBJ-1 (classify_stop таблица) | conditionally agreed — D5/D10 (пре-фильтр, формы); тотальность в бытовом смысле — low, вне критического пути |
| SUBJ-2 (судья) | conditionally agreed — D5 (пре-фильтр) + D7 (fencing) как две правки; D2-асимметрия не ослабляется |
| SUBJ-3 (АВТОПРОДОЛЖЕНИЕ) | conditionally agreed — D2 (budget lock) + D1 (kap-drill); кап-консолидация отложена |
| SUBJ-4 (ЗАВЕРШЕНИЕ) | conditionally agreed — D1 (synthetic visibility) + D3 (visibility-минимум); блокирующий класс закрыт пилотом |
| SUBJ-5 (управление) | conditionally agreed — D8/D9 (команда-включатель, consent) по решению оператора |
| SUBJ-6 (устойчивость/экземпляры) | conditionally agreed — D4 (InstanceCoordination) + D6 (константы) |

## Role reservations

- **Architect**: (1) F-R1 и F-H4 — blockers до live-расширения; (2) кап-
  консолидация и guards — только при живом kap-drill; (3) любой changeset
  ядро/плагин — через полный регресс 2183 тестов; (4) пре-фильтр — лишь с
  доказательством неизменности D2-асимметрии.
- **R&S**: (1) кап-консолидация не раньше kap-drill; (2) пре-фильтр ≠ фикс
  инъекционной поверхности (F-R2 — независимый пункт); (3) P0-пилот обязателен
  до любых расширений ветви ЗАВЕРШЕНИЯ.
- **HCD**: (1) визуальный UX непригоден без live-проверки synthetic/TUI; (2)
  мультиэкземплярные гонки must-fix до усиления autonomy; (3) формулировка при
  cap-исчерпании обманывает оператора; (4) предложения 5–8 — уровень фич, не
  условий приёмки (решение оператора по Instant operator approval).

## Open questions

1. **[OQ-1, R&S]** Как reconcile различает «оборвалась доставка synthetic» и
   «оператор ответил, а процесс умер до записи артефакта» — есть ли durable-след
   между стадиями C7 (delivered:false → synthetic)?
2. **[OQ-2, HCD]** Рендерится ли `session.synthetic(resume:false)` в переднем
   TUI вообще? Архитектура фиксирует dead-form канал для форм, про synthetic-
   видимость документального ответа нет — пилот (D1) обязан ответить.
3. **[OQ-3, Architect]** Допустим ли генерируемый синхрон констант
   (manifest из ядра в TS) как изменение implementation-границы, или
   «без правок ядро/плагин вне конвейера» запрещает и его? Влияет на D6.

## Action items

- `scope: task` · D1 live-пилот (synthetic + metadata + kap-drill) — перед
  любым кодом; вердикт за оператором.
- `scope: task` · D2 claim/lock global-budget + фикс reset startedAt —
  первый кодовый changeset после пилота (конвейер implementation + регресс).
- `scope: task` · D3 visibility-минимум (строка «ход завершён агентом» +
  confirm interrupt) — в том же changeset, что D2.
- `scope: task` · D8/D9 (команда-включатель, consent) — по решению оператора,
  вне критического пути.
- `scope: project` · кап-консолидация — после D1; reopen-условие: живой
  kap-drill зафиксирован.

## References

- `sessions/sess-opplugin-improve/task-brief.md` — brief сессии
- `sessions/sess-v3-opplugin-council/architecture.md` — владелец контракта
- `sessions/sess-v3-opplugin-secretary/consensus-doc.md` — D1–D8 секретаря
- `sessions/sess-v3-opplugin-secretary/pilot-report.md` — пилот С12
- `tools/operator_dialog_core.py`, `.opencode/plugins/operator_dialog/index.ts`

## Visibility footer

— No cross-session findings. (Пробная сессия; backlog не затрагивался —
implementation-анализ плагина, не документация.)