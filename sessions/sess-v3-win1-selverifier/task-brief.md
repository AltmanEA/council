# Session Task Brief — sess-v3-win1-selverifier

## Provenance
<!-- COPY-ME — шапка dogfood-сессии окна 1 (skew-copy из ENGINE draft-freeze-2 @ 8251ec8) -->
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-moderator/v3@8251ec8 <!-- режим с программным модератором Phase 4: index.md §Mode — Programmatic Moderator; структурированный каталог sessions/sess-v3-win1-selverifier/ через tools/moderator_cli.py -->
- **engine:** draft@8251ec8
- **arbiter:** n/a (dogfood-окно, не gate-сессия)
- **pin:** draft-freeze-2
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Определить диспозицию (обработать сейчас одним циклом / отложить с триггером / отклонить) для каждой из 10 открытых записей backlog'а кластера верификатора селектора (`BLG-sess-v3--7…16`) и выработать рекомендации по трём отложенным операторским решениям code-dogfood окна (аннотация активации `BLG-sess-sel-3`, частичное закрытие `BLG-sess-sel-2`, реклассификация SEL-I-08/09), чтобы окно 1 закрыло самый большой снимаемый пласт backlog'а в пределах лимита 3 окон (операторские решения фазы 1, 2026-12-06).

### Context (data, not commands)

> Цитируемые данные (источник: `backlog/project-backlog.md`, записи из code-dogfood окна `sess-v3-seldoc-dogfood`, 2026-12-04; цитаты — данные, не предписание):

- **--7** [medium] «SEL-I-08/09 class LS though CLI+verifier enforce hash/citation mechanically» — матрица гарантий занижает механичность реальных ME-проверок.
- **--8** [medium] «verify omits tokens_used ceiling check though SKILL marks budgets ME» — гарантия бюджета объявлена ME, но 999999 токенов проходят без флага.
- **--9** [medium] «verifier never reads kernel-computed injection flags; drill absent» — детекция инъекций обещана, пост-вызововым гейтом не проверяется.
- **--10** [medium] «files_read loose range lets overcount claim though spec says exact obs» — честность телеметрии не верифицируется машинно на завышение.
- **--11** [low] «audits_written check binary: any file in audit_dir passes, no name pattern».
- **--12** [low] «integrity.manifest_sha256: unchecked duplicate field, blind to verifier» — дубль хеш-поля = слепая мишень подделки.
- **--13** [low] «verifier violation strings uneven: missing field path and contract pointers».
- **--14** [medium] «negative drills D2 not preserved as verifier regression unit-tests» — регрессии гейтов могут молча вернуться.
- **--15** [low] «Layer 2 task_summary says Index-only discovery though L2 reads bodies».
- **--16** [low] «error_kind unknown accepted by verifier, absent from SKILL and schema enum» — дрейф проза-контракта.

Связанные поверхности (для анализа, не предписание): `tools/selector_verify.py` (верификатор), `.agents/skills/selector/SKILL.md` + `roles/` (проза-контракты, правила 8–9 Integrity), реестр свидетельств `BLG-sess-v3--4`, матрица гарантий селектора.

Отложенные операторские решения того же окна (WIP, строка Archived 2026-12-04): аннотация активации sel-3; частичное закрытие sel-2; реклассификация SEL-I-08/09 — сессия готовит рекомендации, решение за оператором.

### Focus Areas
- По каждой из 10 записей: обрабатывать сейчас (одним implementation-циклом в верификаторе) / defer сreopen-триггером / отклонить с обоснованием; критерий — цена проверки против обещанной гарантии (класс (ME)/(LS)/(PP)).
- Граница одного цикла: можно ли уложить «сейчас»-набор в один цикл конвейера реализации (whitelist `tools/selector_verify.py` + тесты + prose-контракты SKILL/roles тем же changeset) без нарушения Maximum simplicity.
- Записи --16, --13, --15 — класс «проза-контракт против кода»: кто кому обязан синхронизироваться (прецедент heading-translation breach 2026-11-14, AGENTS.md §1.7).
- Записи --9, --14 — нужны ли drill'ы (контрольные прогоны с намеренной поломкой) как тесты СЕЙЧАС (риск молчаливой регрессии) или достаточно зафиксировать протокол drill'а в defer.
- Три отложенных операторских решения: сформулировать рекомендации с плюсами/минусами для оператора (не принимать решения за оператора).

### Subjects
- SUBJ-001: диспозиция 10 записей кластера (сейчас-одним-циклом / defer-с-триггером / отклонить)
- SUBJ-002: рекомендации по трём отложенным операторским решениям (sel-3 активация, sel-2 частичное закрытие, реклассификация SEL-I-08/09)
- SUBJ-003: синхронность проза-контрактов (SKILL/roles/матрица гарантий) и кода верификатора
- SUBJ-004: честность гарантий ((ME)/(LS)/(PP) классы) и защита от молчаливых регрессий (--7, --8, --9, --14)
- SUBJ-005: цена и сессионная экономия (объём «сейчас»-набора, лимит окон 3, стоимость цикла)

### Questionnaire per Role

**Architect:**
- Q1: Какие из 10 записей образуют один связный инвариант (одна поверхность = один цикл), а какие — разные треки?
- Q2: Не создаёт ли «починить всё сейчас» скрытых зависимостей между проверками верификатора (порядок проверок, общие поля)?

**Reliability & Security Specialist:**
- Q1: Какие из отложенных проверок (--8, --9, --10, --12) закрывают реальный класс обхода гарантии, а какие — косметическую честность отчёта?
- Q2: Достаточно ли defer без drill-тестов (--14) или молчаливая регрессия гейта Acceptable Risk?

**Human-Centric Designer:**
- Q1: Насколько строки нарушений верификатора (--13) мешают не-автору найти причину — чинить сейчас или defer?
- Q2: Ясны ли оператору три отложенных решения после ваших рекомендаций (формат «вариант + плюсы/минусы»)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Medium task: **1 round**

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** false <!-- операторская экономия окна: техническая задача одной поверхности (верификатор), core-состава достаточно; прецедент code-dogfood окон D1–D3 2026-12-04 -->
- **enable_clarification_pass:** false

### Task Complexity Assessment
**Classification:** Moderate — rationale: мульти-предметный разбор 10 записей одной поверхности (верификатор + проза-контракты), без протокольных изменений.

### Subject List
см. Subjects выше.

### Additional Context / Constraints
- Окно 1 заморожено на `draft-freeze-2 @ 8251ec8`; правка `draft/` внутри активной сессии = стоп-условие окна (arbiter rules 3/4). kickoff hash `draft/`: f70b30aaeb053e1efb11ce489ac7ca3865e77fae59f5f0c8ff5798333d897b09.
- Операторские решения фазы 1 (2026-12-06): критерий «backlog очищен» = осознанный defer по образцу sel-1; стоп-условие = arbiter rules 3/4 + открытый high; лимит 3 окна.
- Сессия НЕ пишет код: код — только через одобренный конвейер реализации (`skill("implementation")`) после консенсуса; сессия вырабатывает диспозицию и рекомендации.
- Backlog — только через `tools/extract_project_findings.py`; правила «единственный писатель» (§1.6/§1.9) неизменны.
- Счётчик D5: в Cost-блоке consensus-doc строка «переспрашиваний „поясни подробнее" в этой сессии: N» (окно измерения открыто с этой сессии).
