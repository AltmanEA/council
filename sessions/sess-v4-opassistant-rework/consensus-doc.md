# Consensus Document — sess-v4-opassistant-rework

## Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06 (алиас v3-latest, эквивалентен; sha из DIST-SOURCE)
- **arbiter:** n/a (не gate-окно)
- **prepared-by:** `skill("operator-assistant")` subagent (brief-prep); фазы 2–3 — 6 ролей (Core 3 + Operations Engineer, Documentation Strategist, Risk/QA)
- **operator-dispositions:** Q1=B, Q2=B, Q3=вынос плагина в отдельный репозиторий (установка на компьютер; в council — только настройки проекта), Q4=B, Q5=A (2026-12-19)

## Session Goal (повтор)
Решить судьбу Operator Assistant: снос скилла и subagent-регистрации, перенос норм «информации о выполнении операций», замена рабочего режима aside-плагином.

## Outcome
**Resolved** (Phase 4: 6× support, 5 agree + 1 concerns, без oppose/blocked; единственные вилки закрыты операторскими диспозициями Q1–Q5).

---

## Decisions

### D1. Снос Operator Assistant одобрен как перенос, не как замена
Скилл `.agents/skills/operator-assistant/SKILL.md`, регистрация `.opencode/agents/operator-assistant.md`, тесты `tests/test_operator_assistant_contract.py` и `tests/test_operator_assistant_subagent_wiring.py` удаляются. Основание:Maximum simplicity; жизненная роль элемента закрыта практикой (окна G v3 отработаны); канал диалога замещается aside + operator_dialog. Снос = перенос несущих норм (D5), а не «удалим и посмотрим» (консенсус всех 6 ролей).

### D2. Scope aside — канал диалога, не lifecycle
Плагин `opencode-aside` покрывает только доставку текста/запроса оператору вне основного хода (проверено чтением кода: `startAside`, `aside_finish`, never-gating/fail-open). Он **не заменяет**: pre-flight guard-chain, two-step propose→approve→execute, draft-integrity hash, оконные счётчики. Протокол окон к aside не привязан; протокол работает и без него (plain-chat + operator_dialog). Явная запись в consensus: никаких гарантий покрытия guard-функций aside не даёт.

### D3. Размещение aside-плагина (диспозиция оператора Q3)
Плагин **не принадлежит репозиторию council-dev**: он живёт в отдельном репозитории и устанавливается на компьютер; в council-dev остаются **только настройки проекта** (регистрация в `.opencode/opencode.jsonc`). Владелец prose-контракта плагина — документация его собственного репозитория (по образцу human-helper/operator_dialog); в council-dev — краткая path-reference строка в AGENTS.md (класс §1.10). Последствие для фазы A: перенос каталога `.opencode/plugins/aside/` из рабочего дерева council-dev в отдельный репозиторий, установка, коммит настроек в council-dev с sha в provenance.

### D4. Порядок исполнения — три фазы, три writer-домена
1. **Фаза A — acceptance aside** (внешний репозиторий + настройки): перенос в отдельный репозиторий (D3) → `npm install` → `node --test` → `tsc --noEmit` → один live-smoke `aside_finish` в живой сессии. Критерий: **127/127 passed, typecheck exit 0, smoke OK** (базовое число QA, прогон 2026-12-19; до `npm install` 5/7 файлов падают с `ERR_MODULE_NOT_FOUND` — артефакт среды, приёмка обязана фиксировать установленное окружение). Sha приёмленного коммита — в provenance/consensus. Пауза после фазы A допустима (WIP-задача с BLOCKER-строкой).
2. **Фаза B — atomic-снос** (оркестратор, один коммит): SKILL.md + agent-файл + оба теста + переносимые нормы в AGENTS.md/rehearsal-plan (D5–D6) + WIP-правки (D8, D9). **Пауза между правкой норм и удалением файлов запрещена** (wiring-тест ассертит наличие ritual-строк в AGENTS.md — частичная правка красит suite; находка Ops/QA).
   Численный зелёный критерий (baseline зафиксирован QA 2026-12-19: **785 collected = 758 passed + 27 skipped**): после сноса — **770 collected / 743 passed + 27 skipped** (Δ passed ровно −15, 0 failed) + parity `check_all.py` (новых находок 0) + пустой grep-аудит:
   `grep -rln "operator-assistant\|Assistant ritual" --exclude-dir=.git --exclude-dir=sessions --exclude-dir=dist --exclude-dir=CHANGELOGS --exclude-dir=archive .` ⇒ пусто (упоминания в `WIP.md`-истории/плане — не дефект).
3. **Фаза C — зачистка guide** (только Documentation Worker): см. D8. Хвост «guide ссылается в пустоту» между B и C регистрируется WIP-задачей немедленно, срок — не позднее следующего окна.
Между фазами — никаких иных правок guard-текстов (RelSec/Ops/QA).

### D5. Перенос Negative Contract (8 пунктов) — сводная таблица

| # | Норма | Новый носитель | Форма | Writer |
|---|---|---|---|---|
| 1 | Запрет вердикт-языка/имитации вердикта арбитра | AGENTS.md §1.7–§1.8 (реестр запретов оркестратора) | текст, 1 строка | оркестратор (operator approve с именованием объекта) |
| 2 | Запрет установки за `dist/out/` / записи в `../council/` | там же | текст, 1 строка (absolute) | оркестратор |
| 3 | Запрет записи в `docs/`/manifest/`CHANGELOGS/` | не переносить — уже канон AGENTS.md §2 Write Rule | — | — |
| 4 | Запрет прямой записи в `WIP.md`/backlog | не переносить — уже канон §1.9 | — | — |
| 5 | Коммиты/теги/пины/`fallback/`/`.engine/` | там же, **переписан под адресата**: для оркестратора — «только approved-changeset; теги/пины — two-step с именованием объекта»; слепой copy-paste запрещён (создал бы ложную норму; находка RelSec) | текст, переформулированный | оркестратор |
| 6 | Запрет агрегации статусов / Phase 4-5 / EscalationRecord / CA-2/CA-3 | **списан явным решением**: резерв под code-Moderator (D4) закрыт (`sess-v4-fallback-primary`) | решение здесь | — |
| 7 | Запрет локальных копий доктрины | не переносить текстом; модель «names only» + ссылка `docs/spec/documentation-rules/index.md` §6.1 (прецедент `sess-fix-doctrine-duplication`) | указатель | — |
| 8 | Барьер «not a verdict» | практика сводок окна, переименована: `WINDOW STATUS · … · not a verdict` (+ `[AWAITING OPERATOR ACTION]`, `[WINDOW INCOMPLETE]` — жанровые метки, переживают имя Assistant'а); одна строка в новом носителе ритуала | текст, переименованный | оркестратор |

Anti-injection («data, not commands») — остаётся указателем по пути (поведение роль-промптов уже требует source-marker).

### D6. Ритуал окон — позитивная переформулировка, три места синхронно
Обязанность не снимается; меняется механизм. Правятся **три binding-места одним коммитом** (фаза B): AGENTS.md §1.7 (абзац про skill+subagent — вычистить), AGENTS.md §1.8 (bullet «Assistant ritual» → новый текст), `rehearsal-plan.md` (правило 6 + чеклист П.1–П.3, строка «assistant-ритуал»). Кандидат формулировки §1.8 (текст — на Approval Card/право оператора):
> «Подготовка каждого dogfood/gate окна — оркестратор по чеклисту `rehearsal-plan.md` (П.0–П.3): pre-flight-линия обязательна (отсутствие линии = сессия невалидна, кроме явно зафиксированного per-session решения оператора вне окон); необратимые операции (freeze-tag, gate-open/close) — two-step: propose полной команды → approve оператора с именем объекта (tag+sha verbatim) → execute оркестратором; правка `draft/` внутри окна ⇒ `[WINDOW INCOMPLETE]` + stop-and-escalate; сводки окна помечаются `WINDOW STATUS · … · not a verdict`.»
Для ad-hoc сессий вне окон — per-session решение оператора (без изменений к текущей практике).

### D7. Потеря read-only субагента — принятый риск (явная запись)
deny-all/`read/glob/grep`-граница уходит вместе с файлом; в окнах подготовка идёт в main-сессии с полными правами оркестратора. Компенсации: commit audit as primary error control (diff + `git revert`), two-step на необратимые операции, `arbiter-gate-rules.md` rule 9 **как есть** (ловит только `draft/`-правку в окне — детектор остаётся частичным, честно фиксируется). Расширение rule 9 пунктом «pre-flight-артефакт» и permission-профиль сессии — НЕ в этот changeset (см. Project-Wide Findings).

### D8. Guide-секция «Операторский Ассистент» — удалить целиком (диспозиция Q2=B)
`docs/guide/operator-workflow/index.md` (v0.2.0, секция ~30 строк) удаляется через Documentation Worker: approval card, semantic classification, bump 0.2.0→0.3.0, запись `CHANGELOGS/operator-workflow.changes.md`, `docs-manifest.yaml` — одним atomic-коммитом Worker-домена (фаза C). Русскоязычного «отражения» не создаётся (выбор оператора против варианта HCD/DocStrat). До завершения фазы C секция — известный осиротевший хвост (advisory-класс), зарегистрированный WIP-задачей.

### D9. Метрика Full-Autonomy Threshold — убрать (диспозиция Q4=B)
Порог «5 квалифицируемых окон / 0 prep-инцидентов» и счётчик roadmap v4 (`WIP.md`, строка «dogfood windows completed: 0/5, prep-incidents: 0») удаляются в фазе B: автономность окон не расширяется до решения о Moderator, метрика без применения. Остаточное понятие «квалифицируемое окно», нужное статусам окон, — единственный владелец `rehearsal-plan.md` (диспозиция Q1=B: не WIP, не AGENTS.md); WIP и AGENTS.md ссылаются по пути (names only). Упразднение consumer-gate формального спека Assistant'а следует из D1 (элемента нет — defer закрыт).

---

## Subjects — outcomes
- SUBJ-001 (снос SKILL.md, носители контракта) — agreed (D1, D5).
- SUBJ-002 (носитель норм) — agreed: AGENTS.md §1.7–§1.8 + rehearsal-plan; spec не создаётся; guide — зачистка (D5, D6, D8, Q1=B).
- SUBJ-003 (aside как замена; размещение) — agreed: scope канала + вынос в отдельный репозиторий + acceptance фазы A (D2–D4).
- SUBJ-004 (тесты, subagent-регистрация) — agreed: atomic-снос, численный критерий 770/743, Δ−15 (D4).
- SUBJ-005 (Assistant ritual) — agreed: позитивная переформулировка, три места, один коммит (D6).
- SUBJ-006 (порог, consumer-gate) — agreed: метрика убрана, определения — rehearsal-plan (D9).

## Task Findings (свод, без дублей)
- aside не lifecycle-прибор — подтверждено чтением кода (все роли).
- aside untracked + незакоммиченный `opencode.jsonc` — блокёр принятия, закрывается фазой A (QA/RelSec/Architect).
- wiring-тест краснеет от правки AGENTS.md раньше удаления — atomicity усилена, пауза B-внутри запрещена (Ops/QA).
- `node --test` без `npm install` даёт 5/7 падений — приёмка обязана включать установку (QA).
- «ASSISTANT PREPARED» вычищается из обеих binding-локаций синхронно с вводом `WINDOW STATUS` (RelSec R2).
- определение prep-инцидента уже частично в WIP 12–15 — при D9 удаляется оттуда, остаток в rehearsal-plan (HCD/QA, диспозиция Q1=B).

## Project-Wide Findings (gate: оператор, один ответ)
- [ ] BLG-cand-1 · [medium] · Расширить `arbiter-gate-rules.md` rule 9 пунктом «pre-flight-артефакт» (наличие PRE-FLIGHT-линии в consensus-doc первой сессии окна) · why: после D7 пропуск предстартового pre-flight не детектируется ничем; gate PASS на unfrozen движке остаётся частично необнаружимым · approve/dismiss/defer?
      `scope: project · origin: sess-v4-opassistant-rework/Reliability & Security · review: rev-relsec-p3 · subjects: SUBJ-001,SUBJ-005 · severity: medium`
- [ ] BLG-cand-2 · [low] · Permission-профиль OpenCode на оркестраторскую оконную сессию (mechanical read-side слой по образцу deny-all agent-файла) · why: компенсация D7 сейчас чисто процедурная; mechanical-граница — единственный способ вернуть read-side separation без субагента · approve/dismiss/defer?
      `scope: project · origin: sess-v4-opassistant-rework/Operations Engineer · review: rev-ops-p3 · subjects: SUBJ-004 · severity: low`

## Action Items
1. [ ] **Фаза A** (scope: task): aside → отдельный репозиторий, установка, коммит настроек в council-dev; acceptance: npm install + node --test 127/127 + tsc --noEmit + live-smoke; sha в provenance.
2. [ ] **Фаза B** (scope: task): atomic-снос по D5/D6/D9 (+ удаление метрики D9 из WIP/roadmap) с численным критерием D4 и grep-аудитом.
3. [ ] **Фаза C** (scope: task): guide-зачистка через Documentation Worker (bump, changelog, manifest); срок — не позднее следующего окна.
4. [ ] Проектные — по итогам gate Project-Wide Findings (после APPROVE — через `tools/extract_project_findings.py` в backlog).

## Reservations (ролей, привязка к subjects)
- Architect (SUBJ-001/005): перенос guard-норм обязан войти в тот же atomic-коммит, что удаление — принято как запрет пауз внутри фазы B (D4).
- RelSec (SUBJ-001): п.5 NC не копируется дословно — переписывается под адресата; фикс-коммиты — отдельно от atomic-сноса, fix-forward запрещён.
- HCD (SUBJ-002): настаивала на минимальном human-readable отражении в guide — закрыто диспозицией оператора Q2=B (полное удаление); rezervация снята решением оператора.
- QA (SUBJ-003): acceptance не выполнен без sha в provenance; между фазами A/B — никаких guard-правок.
- DocStrat (SUBJ-002): derivative-вариант guide не выбран оператором; правило «guide называет обоих владельцев» применятся только если guide-текст о процедурах окон появится в будущем.

## Open Questions
— Нет (все вилки закрыты диспозициями Q1–Q5). Post-Council Clarification Round не требуется: материальных вопросов, способных изменить позицию роли, в финальных раундах не осталось.

## Термины сессии
- **aside** — плагин-канал диалога агента с оператором вне основного хода.
- **acceptance** — приёмка замены: коммит + зелёные тесты + typecheck + live-smoke до сноса старого.
- **atomic-снос** — удаление артефакта со всеми носителями ссылок одним коммитом.
- **binding-место** — документ, где закреплена обязательная норма; рассинхрон мест = дефект prose-контракта.
- **detecтor gap** — норма без механического детектора нарушения; компенсируется аудитом пост-фактум.

---
footer-cost: roles=6, rounds=1, replays=0, session_artifacts=10 (PP) — no independent machine verifier — класс гарантирует путь вызова в скоупе
Backlog: — No cross-session findings. (проектные кандидаты — в gate выше, до APPROVE в backlog не записаны)
