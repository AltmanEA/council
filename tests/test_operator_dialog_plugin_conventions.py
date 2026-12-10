"""Контракт-проверки TS-каркаса operator_dialog (С2, В2).

С2 — тонкий TS-слой `.opencode/plugins/operator_dialog/index.ts` (служебный
файл вне правила единственного писателя; путь `.opencode/` в deny-списке
конвейера implementation, поэтому ступень ведётся как служебный коммит с
оркестраторскими контракт-проверками — прецедент force-subagent-model, см.
architecture.md §6).

Две группы проверок:

1. STATIC — константы TS-слоя синхронизованы с python-ядром
   `tools/operator_dialog_core.py` (§1.7 prose-contract synchronization):
   tmpdir-каталог, regex response_id, соглашение temp+rename, durable-ключ
   `delivered`, имя лога. Правка ядра без правки TS (или наоборот) падает здесь.

2. BEHAVIOR — чистые экспортируемые хелперы TS (parseArtifact,
   isResponseArtifactFile, isValidResponseId, readPendingArtifacts,
   tryAcquireLock/releaseLock, baseDir) прогоняются в node-подпроцессе через
   стаб `@opencode/plugin` и сверяются с контрактом. node отсутствует —
   проверка помечается skipped (не fail), чтобы отсутствующий рантайм не
   валил регрессию.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TS_PATH = os.path.join(REPO, ".opencode", "plugins", "operator_dialog", "index.ts")
CORE_PATH = os.path.join(REPO, "tools", "operator_dialog_core.py")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class TestPluginStaticConventions(unittest.TestCase):
    """Константы TS не разошлись с python-ядром (архитектура D1 / §1.7)."""

    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(TS_PATH):
            raise unittest.SkipTest(f"плагин не найден: {TS_PATH}")
        cls.ts = _read(TS_PATH)
        cls.core = _read(CORE_PATH)

    def test_tmpdir_root_matches(self):
        # Python-ядро не фиксирует имя tmpdir-каталога (оно у обёртки), но
        # architecture.md требует tmpdir/opencode-operator-dialog.
        self.assertIn('"opencode-operator-dialog"', self.ts)
        self.assertIn("responses", self.ts)

    def test_response_id_regex_sync(self):
        # Python: ^[A-Za-z0-9._-]+$
        py = re.search(r"_RESPONSE_ID_RE\s*=\s*re\.compile\(([^)]+)\)", self.core)
        self.assertIsNotNone(py, "в ядре не найден _RESPONSE_ID_RE")
        py_src = py.group(1)
        ts = re.search(r"RESPONSE_ID_RE\s*=\s*/(.+)/", self.ts)
        self.assertIsNotNone(ts, "в TS не найден RESPONSE_ID_RE")
        # Нормализуем экранирования для сравнения наборов символов.
        py_body = re.search(r"\[\^?([^\]]+)\]", py_src).group(1)
        ts_body = re.search(r"\[\^?([^\]]+)\]", ts.group(1)).group(1)
        self.assertEqual(py_body.replace("\\", ""), ts_body.replace("\\", ""))

    def test_temp_naming_convention_sync(self):
        # Python пишет временный файл `<path>.tmp-<pid>`; TS-реplay обязан
        # отсекать именно `.tmp-`, иначе подхватит чужой temp.
        self.assertIn('.tmp-', self.core)
        self.assertIn('.tmp-', self.ts)

    def test_delivered_key_agreement(self):
        # Convention: необработанный артефакт = delivered != true.
        self.assertIn("delivered", self.ts)

    def test_logfile_name(self):
        self.assertIn('"plugin.log"', self.ts)

    def test_no_gate_predicate_duplication(self):
        # §1.7 единый владелец предикатов: TS-слой НЕ reimplement-ит проверки
        # гейта — он обязан вызывать подпроцесс (С4) / python-ядро.
        for marker in ("def run_checks", "checks_passed", "_build_composite_lines"):
            self.assertNotIn(marker, self.ts)

    def test_failopen_wrapping_present(self):
        # Fail-open (OP-3): setup обязан быть в try/catch, не выпрыгивать.
        self.assertIn("Plugin.define", self.ts)
        setup_block = self.ts[self.ts.index("async setup"):]
        self.assertIn("try", setup_block)
        self.assertIn("catch", setup_block)

    def test_uses_storage_state(self):
        # State на ctx.storage (прецедент W-D5).
        self.assertIn("ctx.storage.get", self.ts)
        self.assertIn("ctx.storage.set", self.ts)

    # ── С3: синхрон констант детектора с python-ядром (§1.7 prose-contract) ──
    def test_marker_constant_sync(self):
        # OPERATOR_REQUEST_MARKER обязан совпадать с python OPERATOR_REQUEST_MARKER.
        py = re.search(
            r'OPERATOR_REQUEST_MARKER\s*=\s*"([^"]+)"', self.core
        )
        self.assertIsNotNone(py, "в ядре не найден OPERATOR_REQUEST_MARKER")
        ts = re.search(
            r'OPERATOR_REQUEST_MARKER\s*=\s*"([^"]+)"', self.ts
        )
        self.assertIsNotNone(ts, "в TS не найден OPERATOR_REQUEST_MARKER")
        self.assertEqual(py.group(1), ts.group(1))

    def test_prefix_constant_sync(self):
        # Python parse_marker использует startswith("[OP-GATE]"); TS-зеркало —
        # тот же префикс.
        self.assertIn('startswith("[OP-GATE]")', self.core)
        self.assertIn('"[OP-GATE]"', self.ts)

    def test_execution_event_constant(self):
        # Детектор опирается на session.execution.succeeded (idle не испускается).
        self.assertIn("session.execution.succeeded", self.ts)
        self.assertNotIn(
            '"session.idle"',
            self.ts,
            "детектор не должен подписываться на session.idle (баг #55358)",
        )

    def test_no_gate_predicate_duplication_still_holds(self):
        # С3 добавляет зеркало parse_marker (константа-маркер) — но НЕ предикат
        # гейта. Проверяем, что проверки RU-блока не переехали в TS.
        for marker in ("def run_checks", "checks_passed", "_build_composite_lines"):
            self.assertNotIn(marker, self.ts)

    def test_agents_md_no_marker_directive(self):
        # Операторское решение 2026-12-09 (sess-v3-opplugin-secretary): директива
        # о маркере [OP-GATE] и запрет нативной формы УДАЛЕНЫ из AGENTS.md —
        # секретарь классифицирует остановку по финальному тексту, агент маркер
        # не ставит. AGENTS.md — exempt-файл (§1.9/§1.10), вне правила
        # единственного писателя. Харнес гарантирует, что маркерная норма НЕ
        # воскресла: AGENTS.md не требует обязательной маркерной строки.
        agents_path = os.path.join(REPO, "AGENTS.md")
        if not os.path.isfile(agents_path):
            self.skipTest("AGENTS.md не найден")
        with open(agents_path, encoding="utf-8") as fh:
            agents = fh.read()
        # Буквальный маркер-литерал не должен предписываться агенту как обязательный.
        self.assertNotIn(
            "[OP-GATE] требуется действие оператора",
            agents,
            "AGENTS.md снова предписывает обязательный маркер (удалён 2026-12-09)",
        )
        # Запрет нативной формы снят: AGENTS.md не должен запрещать question-инструмент.
        self.assertNotIn("MUST NOT route such a", agents)
        # Директива остаётся ссылкой-указателем на контракт плагина (не копирует доктрину).
        self.assertIn("operator_dialog", agents)
        self.assertIn("never-gating", agents)

    # ── С4: цикл формирования (architecture C4) ──────────────────────────────

    def test_formation_cap_constant(self):
        # cap 3 итерации (architecture C4).
        m = re.search(r"FORMATION_CAP\s*=\s*(\d+)", self.ts)
        self.assertIsNotNone(m, "FORMATION_CAP не найден")
        self.assertEqual(m.group(1), "3")

    def test_gate_invoked_as_subprocess_not_reimplemented(self):
        # Единый владелец предикатов (§1.7): TS обязан звать
        # tools/question_gate.py подпроцессом и НЕ реимплементировать проверки.
        self.assertIn("question_gate.py", self.ts)
        self.assertIn("spawnSync", self.ts)
        for forbidden in (
            "def run_checks",
            "_build_composite_lines",
            "_check_inline_gloss_first_mention",
            "_check_options_blank",
            "_check_recommend",
        ):
            self.assertNotIn(forbidden, self.ts)

    def test_gate_input_shape_matches_cli_contract(self):
        # CLI question_gate.py требует КЛЮЧИ question_text/options (exit 2 иначе).
        self.assertIn("question_text", self.ts)
        self.assertIn("options", self.ts)
        # --json флаг передачи stdin-режима.
        self.assertIn('"--json"', self.ts)

    def test_formation_gate_status_three_states(self):
        # Три состояния статуса всегда видны (D4): PASS / FAIL / НЕ ВЫПОЛЯЛСЯ.
        self.assertIn("Статус гейта: PASS", self.ts)
        self.assertIn("Статус гейта: FAIL", self.ts)
        self.assertIn("Статус гейта: НЕ ВЫПОЛЯЛСЯ", self.ts)

    def test_gate_status_sync_with_python(self):
        # Синхрон строки статуса с python gate_status_line (§1.7 prose-contract):
        # литералы трёх состояний обязаны совпадать в ядре и TS.
        for lit in ("Статус гейта: PASS", "Статус гейта: НЕ ВЫПОЛЯЛСЯ", "Статус гейта: FAIL"):
            self.assertIn(lit, self.core)
            self.assertIn(lit, self.ts)

    def test_fail_open_sboi_marker(self):
        # Fail-open (OP-3): внутренняя ошибка → видимый [ПЛАГИН] СБОЙ.
        self.assertIn("[ПЛАГИН] СБОЙ", self.ts)
        # Атрибуция (D4): метка плагина первой строкой в RU-текстах.
        self.assertIn("[ПЛАГИН]", self.ts)

    def test_side_session_archive_never_removed(self):
        # D4: side-сессия = архив — ВЫЗОВ session.remove( отсутствует
        # (упоминание правила в комментариях допустимо — проверяем вызов;
        # ctx.storage.remove — штатный API хранилища, не удаление сессии).
        self.assertNotIn(".session.remove(", self.ts)
        # Создаётся с title-префиксом и model (прецедент зонда (а)). parentID
        # НЕ передаётся в session.create (пилот С6: parentID → subagent →
        # авто-инжект <background-result> в основную сессию = утечка RU-текста
        # до ответа оператора). Боковой фильтр держится на title-префиксе.
        self.assertIn("SIDE_TITLE_PREFIX", self.ts)
        self.assertIn("CHEAP_MODEL", self.ts)
        # тело spawnSide: baseArgs = { title, location } БЕЗ parentID
        s0 = self.ts.index("async spawnSide(")
        s1 = self.ts.index("async askSide(", s0)
        side_body = self.ts[s0:s1]
        self.assertIn("const baseArgs = { title, location: { directory } }", side_body)
        # в create-аргументах parentID быть не должно (после строки сигнатуры)
        create_part = side_body[side_body.index("const baseArgs"):]
        self.assertNotIn("parentID", create_part, "parentID просочился в create side-сессии")

    def test_blanks_v1_present_in_prompts(self):
        # Бланк В1 (проверяется гейтом): Термины + «Что требуется от оператора».
        self.assertIn("Термины", self.ts)
        self.assertIn("Что требуется от оператора", self.ts)

    def test_model_resolve_hook_via_experts(self):
        # Судья через ctx.experimental.generate.decisions (architecture C4).
        self.assertIn("experimental", self.ts)
        self.assertIn("decisions", self.ts)

    # ── С5 (ревизия 2026-12-09): доставка в чат + изоляция контекста + durable ──

    def test_result_block_literal_sync(self):
        # §1.7 prose-contract: формат блока «Результат уточнения» принадлежит
        # python-ядру (build_result_block); TS-зеркало обязано нести те же
        # литералы секций. Расхождение ловится здесь (behavior-тест сверяет
        # байты полностью).
        for lit in (
            "[ПЛАГИН] Результат уточнения",
            "Вопрос: ",
            "Выяснено: ",
            "Решение: ",
            "Источник: ",
            "Ответ оператора (дословно):",
        ):
            self.assertIn(lit, self.core, f"литерал ядра потерян: {lit!r}")
            self.assertIn(lit, self.ts, f"TS-зеркало разошлось с ядром: {lit!r}")

    def test_form_channel_dead_chat_delivery_used(self):
        # РЕВИЗИЯ С5: form-канал мёртв для плагина (вне активного хода TUI не
        # рендерит pending-форму — pilot-report). Доставка — session.prompt в чат
        # (resume:false, metadata-тег) + session.synthetic для EN-возврата.
        # Вызовы form-API в TS-слое запрещены (ни create, ни reply, ни get).
        for forbidden in (
            "session.form.create(",
            "session.form.reply(",
            "session.form.get(",
            "session.form.list(",
            '"form.replied"',
            "FORM_POLL",
        ):
            self.assertNotIn(forbidden, self.ts, f"мёртвый form-канал вернулся: {forbidden!r}")
        self.assertIn("resume: false", self.ts, "RU-обращение обязано доставляться resume:false")
        self.assertIn("ctx.session.synthetic(", self.ts, "EN-возврат обязан идти session.synthetic")

    def test_context_hook_isolation_registered(self):
        # Изоляция контекста: prompt-hook (тегирование оператора) + context- и
        # compaction-хуки (вырезание RU, подмена директивой в wake race) —
        # зарегистрированы в setup.
        self.assertIn('session.hook("prompt"', self.ts)
        self.assertIn('session.hook("context"', self.ts)
        self.assertIn('session.hook("compaction"', self.ts)
        # Теги metadata — контракт фильтрации.
        self.assertIn('OPD_TAG_REQUEST = "request"', self.ts)
        self.assertIn('OPD_TAG_ANSWER = "answer"', self.ts)
        self.assertIn('OPD_TAG_ANSWER_EN = "answer_en"', self.ts)
        # EN-synthetic НЕ вырезается (иначе модель не увидит возврат):
        # isModelHiddenMessage перечисляет request/answer.
        start = self.ts.index("export function isModelHiddenMessage")
        end = self.ts.index("\n}\n", start)
        body = self.ts[start:end]
        self.assertIn("OPD_TAG_REQUEST", body)
        self.assertIn("OPD_TAG_ANSWER", body)
        self.assertNotIn("OPD_TAG_ANSWER_EN", body)

    def test_wake_race_directive_present(self):
        # Wake race: реплика оператора будит агента ДО EN-перевода; в активном
        # окне ответ подменяется директивой ожидания (не действует, не видит RU).
        self.assertIn("WAIT_DIRECTIVE", self.ts)
        self.assertIn("Результат уточнения", self.ts[self.ts.index("export const WAIT_DIRECTIVE"):self.ts.index("export const WAIT_DIRECTIVE") + 600])

    def test_durable_written_before_return(self):
        # C7 (§4): durable-артефакт с ответом пишется ДО возврата synthetic в
        # основную сессию. Статический порядок внутри runDeliveryCycle.
        start = self.ts.index("export async function runDeliveryCycle")
        end = self.ts.index("export function buildResultBlockWithTranslation", start)
        body = self.ts[start:end]
        i_write = body.index("deps.writeArtifact(artifactId, record)")
        i_prompt = body.index("deps.injectResult(mainId, block, key)")
        self.assertLess(i_write, i_prompt, "durable-запись обязана предшествовать возврату")

    # ── С8: широкий вход + диспетчер ветвей (синхрон констант с ядром) ────────

    def test_branch_literals_sync_with_python_core(self):
        # §1.7 prose-contract synchronization: литералы ветвей TS обязаны
        # совпадать с python-ядром classify_stop (BRANCH_*). Расхождение =
        # классификатор выберет ветвь, которой нет в ядре → неизвестная ветвь.
        for name in ("BRANCH_DIALOG", "BRANCH_AUTOCONTINUE", "BRANCH_COMPLETION"):
            py = re.search(rf"^{name}\s*=\s*[\"']([^\"']+)[\"']", self.core, re.MULTILINE)
            ts = re.search(rf"export const {name}\s*=\s*\"([^\"]+)\"", self.ts)
            self.assertIsNotNone(py, f"ядро потеряло {name}")
            self.assertIsNotNone(ts, f"TS потерял {name}")
            self.assertEqual(py.group(1), ts.group(1), f"{name} разошёлся: ядро={py.group(1)} TS={ts.group(1)}")

    def test_rule_fallback_constant_sync(self):
        # TS RULE_FALLBACK_C8 зеркалит python RULE_FALLBACK = 6.
        py = re.search(r"^RULE_FALLBACK\s*=\s*(\d+)", self.core, re.MULTILINE)
        ts = re.search(r"export const RULE_FALLBACK_C8\s*=\s*(\d+)", self.ts)
        self.assertIsNotNone(py, "ядро потеряло RULE_FALLBACK")
        self.assertIsNotNone(ts, "TS потерял RULE_FALLBACK_C8")
        self.assertEqual(int(py.group(1)), int(ts.group(1)))

    def test_judge_verdict_literals_sync(self):
        # Судейские вердикты TS (JUDGE_D/A/Z/S) должны совпадать с литералами,
        # которые ядро матчит в classify_stop (judge_verdict == "ДИАЛОГ" /
        # "ЗАВЕРШЕНИЕ"). Если судья вернёт строку, которую ядро не узнает, она
        # уйдёт в правило 6 ДИАЛОГ (безопасно), но мы фиксируем синхрон явно.
        for name in ("JUDGE_D", "JUDGE_A", "JUDGE_Z", "JUDGE_S"):
            m = re.search(rf"export const {name}\s*=\s*\"([^\"]+)\"", self.ts)
            self.assertIsNotNone(m, f"TS потерял {name}")
        # Ядро использует те же литералы в правилах 1 и 5.
        self.assertIn('"ДИАЛОГ"', self.core)
        self.assertIn('"ЗАВЕРШЕНИЕ"', self.core)

    def test_marker_not_required_for_entry(self):
        # Операторская поправка sess-v3-opplugin-secretary: маркер БОЛЬШЕ НЕ
        # обязателен для входа цикла. Проверка: в processEvent НЕТ условия
        # вида «if (!parseMarker(finalText)) return false» или аналогичного.
        # parseMarker может присутствовать как подсказка судье, но не как
        # блокирующий фильтр.
        start = self.ts.index("export async function processEvent")
        end = self.ts.index("\n}\n", start + 10)
        body = self.ts[start:end]
        # Прямой поиск блокирующего условия на маркере.
        self.assertNotIn("!parseMarker(", body, "маркер снова стал обязательным фильтром входа")
        self.assertNotIn("return !parseMarker", body)
        # Косвенно: parseMarker вызывается в buildClassifyFacts (подсказка), но не здесь.
        self.assertNotIn("if (parseMarker", body)

    def test_autocontinue_cap_default_is_zero_until_c9(self):
        # До С9 кап автопродолжения физически не ведётся; AUTOCONTINUE_CAP_DEFAULT_C8 = 0.
        # Это обеспечивает детерминированный проход правила 4 (cap exhausted) при
        # отсутствии живой работы — АВТОПРОДОЛЖЕНИЕ недостижимо без observable сигналов.
        m = re.search(r"export const AUTOCONTINUE_CAP_DEFAULT_C8\s*=\s*(\d+)", self.ts)
        self.assertIsNotNone(m, "константа AUTOCONTINUE_CAP_DEFAULT_C8 потеряна")
        self.assertEqual(int(m.group(1)), 0, "до С9 кап обязан быть 0 (иначе автопродолжение станет доступно раньше времени)")

    def test_classify_core_called_via_subprocess_not_reimplemented(self):
        # §1.7: python-ядро — единый владелец предикатов classify_stop; TS НЕ
        # реимплементирует таблицу правил. Вызов подпроцессом (spawnSync python3).
        self.assertIn("operator_dialog_core.py", self.ts)
        self.assertIn("classify_stop", self.ts)
        # В makeRealClassifierRunner должен быть spawnSync с python3.
        start = self.ts.index("export function makeRealClassifierRunner")
        end = self.ts.index("\n}\n", start + 10)
        body = self.ts[start:end]
        self.assertIn("spawnSync", body)
        self.assertIn("python3", body)

    def test_a2_claim_before_judge(self):
        # A2 (v2.1, находка 2): claim-дедуп ДО судьи — storage-запись
        # operator_dialog:cycle-claim:<key> обязана стоять в processEvent РАНЬШЕ
        # вызова judgeFn (прецедент ee312cf: claim до долгой работы). Иначе N
        # экземпляров обрабатывают одно событие N раз с двойной ценой судьи.
        start = self.ts.index("export async function processEvent")
        end = self.ts.index("\n}\n", start + 10)
        body = self.ts[start:end]
        i_claim = body.index("await claimFn(key)")
        i_judge = body.index("await judgeFn(sessionID, finalText)")
        self.assertLess(i_claim, i_judge, "claim обязан предшествовать судье (A2)")
        # Ключ claim — storage-зеркало (кросс-процессно, A1+ не ломает дедуп).
        self.assertIn("operator_dialog:cycle-claim:", self.ts)

    def test_a4_requeue_before_lock_and_drop_after(self):
        # A4 (v2.1, находка 3): в makeCycleHandler requeueCycle обязан стоять
        # РАНЬШЕ tryAcquireLock (durable-реестр пишется до долгой работы),
        # dropRequeue — ПОСЛЕ цикла (успех → реестр очищен). Иначе «lock занят»
        # остаётся молчаливой потерей.
        start = self.ts.index("export function makeCycleHandler")
        end = self.ts.index("\n}\n", start + 10)
        body = self.ts[start:end]
        i_requeue = body.index("requeueCycle(base, info)")
        i_lock = body.index("const lock = tryAcquireLock(base)")
        i_drop = body.index("dropRequeue(base, info.key)")
        self.assertLess(i_requeue, i_lock, "requeue обязан предшествовать lock (A4)")
        self.assertLess(i_lock, i_drop, "drop обязан идти после цикла (A4)")
        # Boot-sweep: runBootReconcile перечитывает реестр и перепланирует.
        self.assertIn("readPendingCycles(opts.base)", self.ts)
        self.assertIn("перепланирован", self.ts)
        # Находка live 2026-12-10: drop ТОЛЬКО после фактической доставки —
        # неудавшаяся доставка оставляет запись в реестре (boot-sweep повторит),
        # иначе «trigger есть, доставки нет» теряется молча.
        i_gate = body.index("if (delivered)")
        i_drop_gated = body.index("dropRequeue(base, info.key)", i_gate)
        self.assertGreater(i_drop_gated, i_gate, "drop обязан быть под if (delivered)")

    def test_a5_detector_does_not_block_on_process_event(self):
        # A5 (v2.1, live 2026-12-10): цикл подписки детектора не должен ждать
        # processEvent — цикл ДИАЛОГ держит окно ожидания оператора (до 1 ч), и
        # последовательный await блокирует детект следующих сессий. Проверяем
        # отсутствие `await processEvent(` в startDetector и наличие fail-open
        # обёртки.
        start = self.ts.index("export function startDetector")
        end = self.ts.index("\n}\n", start + 10)
        body = self.ts[start:end]
        self.assertNotIn("await processEvent(", body, "детектор обязан не блокироваться (A5)")
        self.assertIn("processEvent(ctx, ev, seen, log, dumpBudget, deps)", body)
        self.assertIn("processEvent упал (fail-open)", body)

    def test_delivery_text_carries_gate_status(self):
        # D4: статус гейта включён в реплику доставки; fail-open cap — виден.
        start = self.ts.index("export function buildDeliveryText")
        end = self.ts.index("export function extractRecommendation", start)
        body = self.ts[start:end]
        self.assertIn("gateStatusLine(gateVerdict)", body)
        self.assertIn("[ПЛАГИН] СБОЙ", body)

    def test_delivery_releases_window(self):
        # Окно ожидания обязано закрываться на любом выходе цикла доставки
        # (после инжекции EN-блока/ошибки/таймаута) — иначе директива
        # ожидания подменяла бы реплики оператора вечно.
        start = self.ts.index("export async function runDeliveryCycle")
        end = self.ts.index("export function buildResultBlockWithTranslation", start)
        body = self.ts[start:end]
        self.assertIn("deps.releaseWindow(mainId, key)", body)
        self.assertIn("} finally {", body, "releaseWindow обязан быть в finally")

    def test_awaiting_marker_storage_for_crash_reconcile(self):
        # Маркер активного окна в ctx.storage — основа boot-reconcile (прерванный
        # циклом крах: честная строка в чат + очистка маркера).
        self.assertIn('"operator_dialog:awaiting"', self.ts)
        self.assertIn("reconcileAwaitingMarker", self.ts)

    # ── С9 — зеркала бюджетных констант D4 + инварианты tagged-prompt ──────────

    def test_c9_d4_constants_values(self):
        # D4 — числа спека (не эвристики): кап 3, бюджет 15 мин, цепочек 2.
        # Расхождение с консенсусом sess-v3-opplugin-secretary = дефект доков/кода.
        cap = re.search(r"export const AUTOCONTINUE_CAP\s*=\s*(\d+)", self.ts)
        budget = re.search(r"export const AUTOCONTINUE_BUDGET_MS\s*=\s*(\d+)\s*\*\s*([\d_]+)", self.ts)
        chains = re.search(r"export const MAX_CONCURRENT_CHAINS\s*=\s*(\d+)", self.ts)
        self.assertIsNotNone(cap, "AUTOCONTINUE_CAP потерян")
        self.assertEqual(cap.group(1), "3", "кап обязан быть 3 (D4)")
        self.assertIsNotNone(budget, "AUTOCONTINUE_BUDGET_MS потерян")
        self.assertEqual(int(budget.group(1)) * int(budget.group(2).replace("_", "")), 15 * 60_000,
                         "бюджет обязан быть 15 минут (D4)")
        self.assertIsNotNone(chains, "MAX_CONCURRENT_CHAINS потерян")
        self.assertEqual(chains.group(1), "2", "цепочек обязано быть 2 (D4)")

    def test_c9_strict_cap_no_grace(self):
        # Строгий кап без grace-one: checkChainBudget отказывает при n > cap
        # (не count >= cap - 1 и не «ещё одна попытка»).
        start = self.ts.index("export function checkChainBudget")
        end = self.ts.index("export function chainForAttempt", start)
        body = self.ts[start:end]
        self.assertIn("if (n > cap) return", body,
                      "строгий кап (n > cap) потерян — grace-one недопустим (D4)")

    def test_c9_preincrement_before_prompt(self):
        # Pre-increment ДО prompt'а (D3): setStorage(autocontinueKey…) обязан
        # стоять раньше promptContinue в runAutocontinue — иначе рестарт
        # посреди prompt'а обходит кап.
        start = self.ts.index("export async function runAutocontinue")
        end = self.ts.index("export function makeAutocontinueDeps", start)
        body = self.ts[start:end]
        i_pre = body.index("await setStorage(autocontinueKey(key), st)")
        i_prompt = body.index("await promptContinue(")
        self.assertLess(i_pre, i_prompt,
                        "pre-increment обязан предшествовать promptContinue (D3)")
        # …и под lock (lock() до pre-increment, unlock после prompt).
        self.assertLess(body.index("const lk = lock()"), i_pre,
                        "pre-increment обязан идти под lock (D3)")

    def test_c9_lock_not_held_over_wait(self):
        # Lock — только вокруг bookkeeping+delivery, НЕ на всю цепочку (D3).
        # В makeAutocontinueDeps lock-пространство обязано быть отдельным
        # (ac-locks), а не boot-lock.
        start = self.ts.index("export function makeAutocontinueDeps")
        end = self.ts.index("export async function ensureState", start) if "export async function ensureState" in self.ts[start:] else len(self.ts)
        body = self.ts[start:end]
        self.assertIn("ac-locks", body, "отдельное lock-пространство ac-locks потеряно")

    def test_c9_tagged_prompt_metadata(self):
        # Tagged-prompt D3: promptContinue шлёт metadata {operator_dialog:
        # "continue", n}; оконная подсказка — synthetic resume:false.
        start = self.ts.index("export function makeAutocontinueDeps")
        body = self.ts[start : start + 2500]
        self.assertIn("metadata: { operator_dialog: OPD_TAG_CONTINUE, n }", body)
        self.assertIn('export const OPD_TAG_CONTINUE = "continue"', self.ts)
        self.assertIn("resume: false", body, "оконная подсказка обязана быть resume:false")

    def test_c9_decision_line_format(self):
        # Видимая строка решения ДО факта итерации (D3): формат
        # «[ПЛАГИН] Автопродолжение k/K: <сигнал>».
        self.assertIn("[ПЛАГИН] Автопродолжение ${n}/${AUTOCONTINUE_CAP}", self.ts)
        self.assertIn("[ПЛАГИН] Окно автопродолжения; ваша реплика прервёт серию", self.ts)

    def test_c9_dedupe_key_includes_iteration(self):
        # D3: buildDedupeKey принимает номер итерации (иначе дедуп проглотит
        # финал после tagged-продолжения).
        start = self.ts.index("export function buildDedupeKey")
        end = self.ts.index("export function shouldProcess", start)
        body = self.ts[start:end]
        self.assertIn("iteration", body)
        self.assertIn("n${iteration}", body)

    def test_c9_budget_refusals_route_to_completion(self):
        # Отказ по бюджету (кап/время/глобальный) в диспетчере маршрутируется в
        # терминальную семантику ЗАВЕРШЕНИЯ (правило 4); не молчит.
        self.assertIn("AC_BUDGET_REFUSALS", self.ts)
        start = self.ts.index("if (classified.branch === BRANCH_AUTOCONTINUE)")
        body = self.ts[start : start + 2200]
        self.assertIn("AC_BUDGET_REFUSALS.has(ac.refusal", body)
        self.assertIn("ЗАВЕРШЕНИЕ", body)

    # ── С10 — ветвь ЗАВЕРШЕНИЕ: soft completion + terminal-статусы (D5) ────────

    def test_c10_terminal_status_values(self):
        # Таблица terminal-статусов D5: три различимые формы, молчаливых нет.
        self.assertIn('export const STATUS_AGENT = "ЗАВЕРШЕНО АГЕНТОМ"', self.ts)
        self.assertIn('export const STATUS_SECRETARY = "ЗАВЕРШЕНО СЕКРЕТАРЁМ"', self.ts)
        self.assertIn("СБОЙ ПЛАГИНА", self.ts, "fail-open-статус потерян")

    def test_c10_top_screen_cap_constant(self):
        # Верхний экран отчёта жёстко ограничен (D5, HCD): ≤10 строк.
        m = re.search(r"export const COMPLETION_TOP_SCREEN_MAX_LINES\s*=\s*(\d+)", self.ts)
        self.assertIsNotNone(m, "константа верхнего экрана потеряна")
        self.assertEqual(int(m.group(1)), 10, "верхний экран обязан быть ≤10 строк (D5)")
        # render действительно режет по константе.
        start = self.ts.index("export function renderCompletionReport")
        body = self.ts[start : start + 600]
        self.assertIn("COMPLETION_TOP_SCREEN_MAX_LINES", body)
        self.assertIn(".slice(0, COMPLETION_TOP_SCREEN_MAX_LINES)", body)

    def test_c10_completion_synthetic_resume_false(self):
        # Soft completion (D5): отчёт идёт synthetic resume:false (модель не
        # будится) с тегом completion; убийства процесса нет (нет ctx.session.delete/kill).
        start = self.ts.index("export function makeCompletionDeps")
        body = self.ts[start : start + 1200]
        self.assertIn("resume: false", body, "отчёт обязан быть resume:false")
        self.assertIn("OPD_TAG_COMPLETION", body)
        self.assertIn('export const OPD_TAG_COMPLETION = "completion"', self.ts)
        self.assertNotIn("session.delete", body)
        self.assertNotIn("session.abort", body)

    def test_c10_completion_sections_present(self):
        # Секции отчёта D5: сделано / почему решил что готово / файлы /
        # открытые вопросы / Бюджет.
        start = self.ts.index("export function buildCompletionReport")
        body = self.ts[start : start + 1800]
        for sec in ("сделано", "почему я решил, что готово", "файлы", "открытые вопросы", "Бюджет"):
            self.assertIn(sec, body, f"секция «{sec}» потеряна (D5)")

    def test_c10_completion_always_writes_trace(self):
        # Молчаливых исходов нет: runCompletion пишет terminal-статус в trace
        # и на успехе, и на fail-open. Пилот С12: дедуп-маркер добавлен ДО —
        # окно расширено до 5200 символов.
        start = self.ts.index("export async function runCompletion")
        body = self.ts[start : start + 5200]
        self.assertGreaterEqual(
            body.count("writeDecisionTrace"), 2,
            "trace обязан писаться и на успехе, и на fail-open",
        )
        self.assertIn("kind: \"completion\"", body)

    def test_c10_completion_never_throws(self):
        # OP-3: runCompletion перехватывает любой сбой в видимый СБОЙ ПЛАГИНА.
        # Пилот С12: окно расширено до 5200 (дедуп-код в начале).
        start = self.ts.index("export async function runCompletion")
        body = self.ts[start : start + 5200]
        self.assertIn("catch (e)", body)
        self.assertIn("СБОЙ ПЛАГИНА", body)
        self.assertIn("completion FATAL", body)

    # ── С11 — consent-out, стоп-слово, boot-reconcile реестра, ротация лога ────

    def test_c11_stop_word_exact_prefix(self):
        # Стоп-слово — точное совпадение в начале реплики (тот же класс
        # предиката, что [OP-GATE]); текст модели стоп-слово не активирует.
        self.assertIn('export const STOP_WORD = "стоп секретарь"', self.ts)
        body = self.ts[self.ts.index("export function isStopWordCommand") :][:700]
        self.assertIn("STOP_WORD", body)
        self.assertIn("trim", body)
        self.assertIn("toLowerCase", body)

    def test_c11_optout_durable_file(self):
        # D6: opt-out — durable-файл `.opd-optout/<sessionKey>` + зеркало storage.
        self.assertIn(".opd-optout", self.ts)
        for fn in ("optOutDirFor", "optOutPathFor", "optOutStorageKey", "writeOptOut",
                   "removeOptOut", "isOptOut", "loadOptOutFlags"):
            self.assertIn("function " + fn, self.ts)
        self.assertIn("operator_dialog:opt-out:", self.ts)

    def test_c11_stopword_tag_hidden_from_model(self):
        # Реплика-стоп-слово НЕ уходит модели: тег stop_word входит в фильтр
        # isModelHiddenMessage (вырезается из draft вместе с request/answer).
        start = self.ts.index("export function isModelHiddenMessage")
        body = self.ts[start : start + 400]
        self.assertIn("OPD_TAG_STOPWORD", body)
        self.assertIn('export const OPD_TAG_STOPWORD = "stop_word"', self.ts)

    def test_c11_consent_once_per_session(self):
        # Раскрытие per-session (D6/HCD): первая ветвящаяся итерация сессии;
        # per-session переживает boot через durable-реестр consented/.
        start = self.ts.index("export function consumeConsentDisclosed")
        body = self.ts[start : start + 900]
        self.assertIn("consentDisclosed", body)
        self.assertIn("consentedDirFor", body)
        self.assertIn("export function loadConsentedFlags", self.ts)
        self.assertIn("[ПЛАГИН] Секретарь активен", self.ts)
        self.assertIn("стоп секретарь", self.ts)

    def test_c11_log_rotation_constants(self):
        # Ротация plugin.log >1МБ temp+rename на boot (D8/F5).
        m = re.search(r"export const LOG_MAX_BYTES\s*=\s*([\d_]+)", self.ts)
        self.assertIsNotNone(m, "константа порога ротации потеряна")
        self.assertEqual(int(m.group(1).replace("_", "")), 1_000_000)
        start = self.ts.index("export function rotateLogIfNeeded")
        body = self.ts[start : start + 900]
        self.assertIn("renameSync", body)
        self.assertIn("statSync", body)
        self.assertIn(".1", body)

    def test_c11_boot_registry_stage_literals(self):
        # D7: типизированный реестр — стадии detect→classify→branch-decision→
        # deliver/report; reconcile именованной строкой в synthetic resume:false.
        start = self.ts.index("export const CHAIN_STAGES")
        body = self.ts[start : start + 300]
        for stage in ("detect", "classify", "branch-decision", "deliver/report"):
            self.assertIn(stage, body)
        start = self.ts.index("export async function runBootReconcile")
        body = self.ts[start : start + 2800]
        self.assertIn("resume: false", body)
        self.assertIn("[ПЛАГИН] RECONCILE", self.ts)

    def test_c11_setup_wires_boot_reconcile_rotation_consent(self):
        # Boot: ротация до log('boot'); reconcile реестра в lock-секции;
        # consent/flag-сброс + восстановление на boot; prompt-hook передаёт
        # {base,ctx} в admission-guard (stop-word wired через opts).
        start = self.ts.index("export default Plugin.define")
        body = self.ts[start:]
        self.assertIn("rotateLogIfNeeded(", body)
        self.assertIn("runBootReconcile(", body)
        self.assertIn("resetConsentDisclosed()", body)
        self.assertIn("loadConsentedFlags(", body)
        self.assertIn("loadOptOutFlags(", body)
        self.assertIn("resetChainTracking()", body)
        self.assertIn("handlePromptAdmission(event, log, { base, ctx })", body)
        i_rot = body.index("rotateLogIfNeeded(")
        i_log = body.index('log("boot"')
        self.assertLess(i_rot, i_log, "ротация обязана предшествовать записи boot-лога")

    def test_c11_runbook_line(self):
        # D8: runbook-строка апгрейда (рестарт + проверка reconcile-строк в
        # plugin.log, владелец — оператор) — в заголовке файла.
        self.assertIn("RUNBOOK", self.ts[:6000])
        self.assertIn("opencode service restart", self.ts[:6000])
        self.assertIn("[ПЛАГИН] RECONCILE", self.ts[:6000])

    def test_a3_boot_lock_not_gate_detector(self):
        # A3 (v2.1): boot-lock НЕ должен гейтить детектор/cycle-handler.
        # setCycleHandler + startDetector обязаны идти ДО первой точки
        # раннего возврата по «lock занят» (находка 4 live 2026-12-10:
        # при занятом lock-е плагин молчиво мёртв до рестарта).
        start = self.ts.index("export default Plugin.define")
        body = self.ts[start:]
        i_handler = body.index("setCycleHandler(makeCycleHandler(")
        i_detector = body.index("startDetector(ctx, log)")
        i_busy = body.index("boot — lock занят")
        self.assertLess(i_handler, i_busy, "cycle-handler обязан регистрироваться до раннего возврата по lock-занятости")
        self.assertLess(i_detector, i_busy, "детектор обязан стартовать до раннего возврата по lock-занятости")
        # Retry-секция: после «lock занят» идёт цикл retry (3×2с) и только
        # затем второй ранний возврат (после retry) — повторного lock-гейта нет.
        self.assertIn("boot — lock занят, retry", body)


class TestPluginBehavior(unittest.TestCase):
    """Чистые хелперы TS прогоняются в node и ведут себя по контракту."""

    @classmethod
    def setUpClass(cls):
        cls.node = shutil.which("node")
        if not cls.node:
            raise unittest.SkipTest("node недоступен")
        if not os.path.isfile(TS_PATH):
            raise unittest.SkipTest(f"плагин не найден: {TS_PATH}")

    def _run(self, body, env=None):
        """Прогонит `body` (JS-код) с импортированными хелперами, вернёт stdout.

        index.ts импортирует `@opencode/plugin` (резоолвится только в рантайме
        opencode) — подменяем импорт локальным стабом, как в прогонах-зондах.
        env: доп. переменные окружения для node-процесса (напр. TMPDIR —
        изоляция baseDir() в песочницу).
        """
        run_env = None
        if env:
            run_env = {**os.environ, **env}
        with tempfile.TemporaryDirectory() as d:
            src = _read(TS_PATH).replace(
                'from "@opencode/plugin"', 'from "./stub_plugin.ts"'
            )
            # `export default Plugin.define({...})` остаётся — стаб возвращает
            # объект как есть; сами хелперы от этого не зависят.
            with open(os.path.join(d, "plugin.ts"), "w", encoding="utf-8") as fh:
                fh.write(src)
            with open(os.path.join(d, "stub_plugin.ts"), "w", encoding="utf-8") as fh:
                fh.write("export const Plugin = { define: (p) => p }\n")
            with open(os.path.join(d, "harness.ts"), "w", encoding="utf-8") as fh:
                fh.write('import * as M from "./plugin.ts"\n' + body + "\n")
            proc = subprocess.run(
                [self.node, os.path.join(d, "harness.ts")],
                capture_output=True,
                text=True,
                timeout=60,
                env=run_env,
            )
            if proc.returncode != 0:
                self.fail(
                    f"node harness упал (rc={proc.returncode}):\n"
                    f"STDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"
                )
            return proc.stdout

    def _expect(self, body, env=None):
        out = self._run(body, env=env)
        try:
            return json.loads(out.strip().splitlines()[-1])
        except Exception:
            self.fail(f"последняя строка не JSON: {out!r}")

    def test_base_dir_per_folder_scoping(self):
        # v2.1 A1+: baseDir() теперь per-folder — tmpdir/opencode-operator-dialog/<hash>.
        # Два opencode в разных папках не делят lock/responses/decisions (находка 5).
        # ctx.location.directory → хэш sha256(dir)[:16]; без ctx → process.cwd().
        with tempfile.TemporaryDirectory() as sandbox:
            # С ctx.location.directory
            body_ctx = (
                "const ctx={location:{directory:'/repo/test'}};"
                "console.log(JSON.stringify(M.baseDir(ctx)))"
            )
            r = self._expect(body_ctx, env={"TMPDIR": sandbox})
            self.assertTrue(r.startswith(sandbox + os.sep + "opencode-operator-dialog"), f"base не в песочнице: {r}")
            expected_hash = hashlib.sha256(b"/repo/test").hexdigest()[:16]
            self.assertTrue(r.endswith(os.sep + expected_hash), f"hash не по ctx.location: {r}")

            # Без ctx → process.cwd()
            body_no_ctx = "console.log(JSON.stringify(M.baseDir()))"
            cwd_hash = hashlib.sha256(os.getcwd().encode()).hexdigest()[:16]
            r2 = self._expect(body_no_ctx, env={"TMPDIR": sandbox})
            self.assertTrue(r2.endswith(cwd_hash), f"hash не по cwd: {r2}")

            # Разные папки → разные hash (не делят base)
            body_a = "const c={location:{directory:'/a'}};console.log(JSON.stringify(M.baseDir(c)))"
            body_b = "const c={location:{directory:'/b'}};console.log(JSON.stringify(M.baseDir(c)))"
            ra = self._expect(body_a, env={"TMPDIR": sandbox})
            rb = self._expect(body_b, env={"TMPDIR": sandbox})
            self.assertNotEqual(ra, rb, "разные папки дают один base — A1+ не работает")

    def test_is_valid_response_id(self):
        r = self._expect(
            "const f=M.isValidResponseId;"
            "console.log(JSON.stringify([f('abc123'),f('a.b-c_1'),f('a/b'),f(''),f('a b'),f('../x')]))"
        )
        self.assertEqual(r, [True, True, False, False, False, False])

    def test_is_response_artifact_file(self):
        r = self._expect(
            "const f=M.isResponseArtifactFile;"
            "console.log(JSON.stringify([f('r1.json'),f('r1.json.tmp-9'),f('x.txt'),f('.json')]))"
        )
        # '.json' (пустой id) технически endsWith .json и без .tmp- → True;
        # но readPendingArtifacts даёт id='' и core отклонит его — проверяем
        # только фильтр имён, не валидацию id.
        self.assertEqual(r, [True, False, False, True])

    def test_parse_artifact_object(self):
        r = self._expect(
            "console.log(JSON.stringify(M.parseArtifact('{\\\"a\\\":1}')))"
        )
        self.assertEqual(r, {"ok": True, "obj": {"a": 1}})

    def test_parse_artifact_bad_json(self):
        r = self._expect(
            "const p=M.parseArtifact('{oops');"
            "console.log(JSON.stringify([p.ok, typeof p.error==='string' && p.error.startsWith('JSONDecodeError')]))"
        )
        self.assertEqual(r, [False, True])

    def test_parse_artifact_array_root(self):
        r = self._expect(
            "const p=M.parseArtifact('[1,2]');"
            "console.log(JSON.stringify([p.ok, p.error.includes('not an object')]))"
        )
        self.assertEqual(r, [False, True])

    def test_is_pending_artifact(self):
        r = self._expect(
            "console.log(JSON.stringify([M.isPendingArtifact({}),M.isPendingArtifact({delivered:false}),M.isPendingArtifact({delivered:true})]))"
        )
        self.assertEqual(r, [True, True, False])

    def test_read_pending_artifacts_filters(self):
        with tempfile.TemporaryDirectory() as base:
            resp = os.path.join(base, "responses")
            os.makedirs(resp)
            # pending
            with open(os.path.join(resp, "good.json"), "w", encoding="utf-8") as fh:
                fh.write('{"текст":"кириллица"}')
            # delivered — не pending
            with open(os.path.join(resp, "done.json"), "w", encoding="utf-8") as fh:
                fh.write('{"delivered":true}')
            # битый JSON — вернётся с error
            with open(os.path.join(resp, "bad.json"), "w", encoding="utf-8") as fh:
                fh.write("{oops")
            # temp-остаток — игнор
            with open(os.path.join(resp, "t.json.tmp-1"), "w", encoding="utf-8") as fh:
                fh.write('{"x":1}')
            # не-json — игнор
            with open(os.path.join(resp, "note.txt"), "w", encoding="utf-8") as fh:
                fh.write("hi")
            body = (
                f"const r=M.readPendingArtifacts({json.dumps(base)});"
                "console.log(JSON.stringify(r.map(x=>({id:x.id,err:x.error!==undefined,tekst:x.obj&&x.obj['текст']}))))"
            )
            # base должен существовать в node-песочнице — это реальный путь, ок.
            r = self._expect(body)
        ids = {x["id"] for x in r}
        self.assertEqual(ids, {"good", "bad"}, f"неожиданный набор: {r}")
        good = next(x for x in r if x["id"] == "good")
        self.assertFalse(good["err"])
        self.assertEqual(good["tekst"], "кириллица")
        bad = next(x for x in r if x["id"] == "bad")
        self.assertTrue(bad["err"])

    def test_read_pending_missing_dir(self):
        with tempfile.TemporaryDirectory() as base:
            r = self._expect(
                f"console.log(JSON.stringify(M.readPendingArtifacts({json.dumps(base)})))"
            )
        self.assertEqual(r, [])

    def test_lock_acquire_release_exclusive(self):
        with tempfile.TemporaryDirectory() as base:
            body = (
                f"const b={json.dumps(base)};"
                "const a1=M.tryAcquireLock(b);"
                "const a2=M.tryAcquireLock(b);"
                "M.releaseLock(b);"
                "const a3=M.tryAcquireLock(b);"
                "M.releaseLock(b);"
                "console.log(JSON.stringify([a1.acquired,a2.acquired,a3.acquired]))"
            )
            r = self._expect(body)
            self.assertEqual(r, [True, False, True])

    def test_lock_stale_reclaim(self):
        # Зависший lock (heartbeat в прошлом дальше STALE) перехватывается.
        with tempfile.TemporaryDirectory() as base:
            body = (
                f"const b={json.dumps(base)};"
                "const {writeFileSync}=await import('node:fs');"
                "const {join}=await import('node:path');"
                "const a1=M.tryAcquireLock(b);"
                "writeFileSync(join(M.lockPathFor(b),'started'),String(Date.now()-999999));"
                "const a2=M.tryAcquireLock(b);"
                "M.releaseLock(b);"
                "console.log(JSON.stringify([a1.acquired,a2.acquired]))"
            )
            r = self._expect(body)
            self.assertEqual(r, [True, True], f"зависший lock не перехвачен: {r}")

    def test_boot_setup_creates_artifacts_failopen(self):
        """setup() с фейковым ctx: создаёт responses-каталог и лог, ставит
        storage-маркеры, снимает lock, НЕ выпрыгивает при падении storage.
        TMPDIR изолирует baseDir() — реальный tmpdir плагина не трогается."""
        with tempfile.TemporaryDirectory() as sandbox:
            body = (
                # v2.1 A1+: baseDir() перешёл на per-folder (ctx.location.directory → hash).
                # Тест передаёт ctx с directory '/x' — baseDir(ctx) даст тот же путь,
                # что и setup(ctx) внутри плагина.
                "const M2=M;"
                "const real=M2.baseDir({location:{directory:'/x'}});"
                "const {mkdirSync,existsSync,readFileSync}=await import('node:fs');"
                "const {join}=await import('node:path');"
                "const {rmSync}=await import('node:fs');"
                "try{rmSync(real,{recursive:true,force:true})}catch{}"
                "let storage={};"
                "const ctx={location:{directory:'/x'},"
                "event:{subscribe(){throw new Error('probe-noop')}},"
                "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
                "const plug=M2.default;"
                "await plug.setup(ctx);"
                # после boot: responses есть, лог есть, lock снят, storage-маркеры стоят
                "const res=existsSync(join(real,'responses'));"
                "const lg=existsSync(join(real,'plugin.log'));"
                "const lk=!existsSync(join(real,'lock'));"
                "const boot=storage['operator_dialog:booted']!==undefined;"
                "const cyc=storage['operator_dialog:cycle']===0;"
                # повторный setup (второй boot) — идемпотентно, маркер не перетёрт
                "const bootAt=storage['operator_dialog:booted']&&storage['operator_dialog:booted'].at;"
                "await plug.setup(ctx);"
                "const same=storage['operator_dialog:booted']&&storage['operator_dialog:booted'].at===bootAt;"
                "console.log(JSON.stringify([res,lg,lk,boot,cyc,same]))"
            )
            r = self._expect(body, env={"TMPDIR": sandbox})
            self.assertEqual(
                r, [True, True, True, True, True, True],
                f"boot-артефакты некорректны: {r}",
            )

    def test_boot_setup_failopen_on_storage_throw(self):
        """storage бросает исключение → setup НЕ выпрыгивает (fail-open, OP-3).
        TMPDIR изолирует baseDir() — реальный tmpdir плагина не трогается."""
        with tempfile.TemporaryDirectory() as sandbox:
            body = (
                "const ctx={location:{directory:'/x'},"
                "event:{subscribe(){throw new Error('probe-noop')}},"
                "storage:{get:async()=>{throw new Error('boom')},set:async()=>{throw new Error('boom')}}};"
                "let threw=false;"
                "try{await M.default.setup(ctx)}catch(e){threw=true}"
                "console.log(JSON.stringify([threw]))"
            )
            r = self._expect(body, env={"TMPDIR": sandbox})
            self.assertEqual(r, [False], "setup выпрыгнул при ошибке storage — нарушен fail-open")

    def test_a3_boot_lock_held_detector_alive(self):
        """A3 (v2.1): boot при занятом lock-е — детектор стартует (а не молчит).

        Занятый boot-lock (другой экземпляр) больше НЕ гейтит детектор/цикл —
        плагин не молчиво мёртв до рестарта. Проверяем поведение: реальный
        boot-lock удерживается, setup вызывается, детектор стартовал (в лог
        попала строка «boot — детектор запущен» и подписка открыта — фейковый
        ctx.event.subscribe бросает, что фиксирует старт read-loop).
        TMPDIR подменяет baseDir() на песочницу — реальный tmpdir не трогается.
        """
        with tempfile.TemporaryDirectory() as sandbox:
            body = (
                "const M2=M;"
                # v2.1 A1+: baseDir() перешёл на per-folder (ctx.location.directory → hash).
                # Тест передаёт ctx с directory '/x' — baseDir(ctx) даст тот же путь,
                # что и setup(ctx) внутри плагина.
                "const real=M2.baseDir({location:{directory:'/x'}});"
                "const {rmSync,mkdirSync,writeFileSync,existsSync,readFileSync}=await import('node:fs');"
                "const {join}=await import('node:path');"
                "try{rmSync(real,{recursive:true,force:true})}catch{}"
                # занимаем boot-lock (как чужой boot-экземпляр): started=now.
                "const lockDir=join(real,'lock');"
                "mkdirSync(lockDir,{recursive:true});"
                "writeFileSync(join(lockDir,'started'),String(Date.now()));"
                "let storage={};"
                # ctx.event.subscribe бросает синхронно — детектор стартовал
                # (startDetector вернул controller/seen), read-loop упал на
                # подписке → строка «detect — подписка закрыта/ошибка» в логе.
                "const ctx={location:{directory:'/x'},"
                "event:{subscribe(){throw new Error('probe-subscribe-opened')}},"
                "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
                "await M2.default.setup(ctx);"
                "const lg=existsSync(join(real,'plugin.log'));"
                "const txt=lg?readFileSync(join(real,'plugin.log'),'utf8'):'';"
                "console.log(JSON.stringify(["
                "txt.includes('boot — детектор запущен'),"
                "txt.includes('detect — подписка закрыта/ошибка'),"
                "txt.includes('boot — lock занят, retry'),"
                "existsSync(join(real,'responses'))]))"
            )
            r = self._expect(body, env={"TMPDIR": sandbox})
            self.assertEqual(
                r, [True, True, True, True],
                f"boot при занятом lock-е не зарегистрировал цикл/детектор — нарушен A3: {r}",
            )

    # ── С3: behavior детектора processEvent ──────────────────────────────────

    def test_process_event_non_matching_type_noop(self):
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "const log=()=>{};const seen=new Set();"
            "const r=await M.processEvent({}, {type:'session.idle',data:{sessionID:'s'}}, seen, log);"
            "console.log(JSON.stringify([r,called]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, False])

    def test_process_event_full_detect_triggers_handler(self):
        body = (
            "const calls=[];"
            "M.setCycleHandler(async(info)=>{calls.push(info.sessionID+':'+(info.finalText.length>0))});"
            "const storage={};const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'итог работы\\n[OP-GATE] требуется действие оператора'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const seen=new Set();const log=()=>{};"
            # С8: стабы судьи/классификатора инжектятся (без них processEvent создал бы
            # реальную side-сессию судьи — недоступно в node-harness).
            "const deps={judgeFn:async()=>'ДИАЛОГ',"
            "classifyFn:async()=>({branch:'ДИАЛОГ',rule:6,signals:{}})};"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_1'}},seen,log,{left:20},deps);"
            "console.log(JSON.stringify([r,calls,storage['operator_dialog:cycle']]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True, "детект не подтверждён")
        self.assertEqual(r[1], ["ses_1:true"], "handler не вызван с финальным текстом")
        self.assertEqual(r[2], 1, "счётчик циклов не инкрементирован")

    def test_process_event_no_marker_still_classifies(self):
        # ПОПРАВКА С8: маркер БОЛЬШЕ НЕ обязательный вход. Любой финал хода
        # классифицируется тотальной таблицей; здесь classify_stub ведёт в
        # ЗАВЕРШЕНИЕ → ветвь В (С10): completionFn вызван, handler НЕ вызван,
        # processEvent false (завершение не открывает диалоговый цикл).
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "let compCalled=false;"
            "const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'обычный ответ без маркера'}],finish:'stop'}]},"
            "storage:{get:async()=>0,set:async()=>{}}};"
            "const seen=new Set();const log=()=>{};"
            "const deps={judgeFn:async()=>'СОМНЕНИЕ',"
            "classifyFn:async()=>({branch:'ЗАВЕРШЕНИЕ',rule:5,signals:{}}),"
            "completionFn:async()=>{compCalled=true;return {delivered:true,status:M.STATUS_SECRETARY}}};"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_1'}},seen,log,{left:20},deps);"
            "console.log(JSON.stringify([r,called,compCalled]))"
        )
        r = self._expect(body)
        # ЗАВЕРШЕНИЕ (С10): цикл не открывается (false), handler не вызван,
        # отчёт секретаря собран (completionFn вызван).
        self.assertEqual(r, [False, False, True])

    def test_process_event_side_session_filtered(self):
        # Сессия с parentID → side → не обслуживается, handler не вызван.
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "const ctx={"
            "session:{get:async()=>({title:'operator_dialog: x',parentID:'p'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'[OP-GATE] да'}],finish:'stop'}]},"
            "storage:{get:async()=>0,set:async()=>{}}};"
            "const seen=new Set();const log=()=>{};"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_side'}},seen,log);"
            "console.log(JSON.stringify([r,called]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, False], "side-сессия не отфильтрована")

    def test_process_event_dedupe_same_key(self):
        # Повторное событие с тем же sessionID+turn+текстом → второй раз noop.
        body = (
            "let calls=0;M.setCycleHandler(async()=>{calls++});"
            "const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'[OP-GATE] раз'}],finish:'stop'}]},"
            "storage:{get:async()=>0,set:async()=>{}}};"
            "const seen=new Set();const log=()=>{};"
            # С8: стабы судьи/классификатора (иначе processEvent попытался бы создать реальную side-сессию).
            "const deps={judgeFn:async()=>'ДИАЛОГ',"
            "classifyFn:async()=>({branch:'ДИАЛОГ',rule:6,signals:{}})};"
            "const ev=()=>({type:'session.execution.succeeded',data:{sessionID:'s',turnID:'t1'}});"
            "const a=await M.processEvent(ctx,ev(),seen,log,{left:20},deps);"
            "const b=await M.processEvent(ctx,ev(),seen,log,{left:20},deps);"
            "console.log(JSON.stringify([a,b,calls]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, False, 1], f"дедуп не сработал: {r}")

    def test_a2_claim_dedup_cross_instance(self):
        # A2 (v2.1, находка 2): claim-дедуп ДО судьи кросс-экземплярно.
        # Два независимых processEvent-вызова (как два boot-экземпляра на
        # общую storage) с ОДНИМ и тем же событием: второй обязан пропустить
        # (без двойной цены судьи — judgeFn не вызван повторно).
        body = (
            "let judgeCalls=0;let handled=0;M.setCycleHandler(async()=>{handled++});"
            "const storage={};const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'обычный ответ'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const seen1=new Set();const seen2=new Set();const log=()=>{};"
            "const deps={judgeFn:async()=>{judgeCalls++;return 'ДИАЛОГ'},"
            "classifyFn:async()=>({branch:'ДИАЛОГ',rule:6,signals:{}})};"
            "const ev=()=>({type:'session.execution.succeeded',data:{sessionID:'s',turnID:'t1'}});"
            "const a=await M.processEvent(ctx,ev(),seen1,log,{left:20},deps);"
            "const b=await M.processEvent(ctx,ev(),seen2,log,{left:20},deps);"
            "console.log(JSON.stringify([a,b,judgeCalls,handled]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, False, 1, 1], f"claim-дедуп не сработал: {r}")

    def test_a2_claim_failopen_on_storage_error(self):
        # A2 fail-open: storage.get/set бросают → claim не блокирует цикл
        # (лучше повтор, чем молчаливая потеря — never-gating).
        body = (
            "let handled=0;M.setCycleHandler(async()=>{handled++});"
            "const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'обычный ответ'}],finish:'stop'}]},"
            "storage:{get:async()=>{throw new Error('storage down')},"
            "set:async()=>{throw new Error('storage down')}}};"
            "const seen=new Set();const log=()=>{};"
            "const deps={judgeFn:async()=>'ДИАЛОГ',"
            "classifyFn:async()=>({branch:'ДИАЛОГ',rule:6,signals:{}})};"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'s',turnID:'t1'}},"
            "seen,log,{left:20},deps);"
            "console.log(JSON.stringify([r,handled]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, 1], f"claim не fail-open: {r}")

    def test_claim_cycle_helper_contract(self):
        # claimCycle: чистый хелпер. get→object (claim есть) → false;
        # get→undefined → true + set вызван; get бросает → true (fail-open).
        body = (
            "const s={};const setKeys=[];"
            "const deps={get:async k=>s[k],set:async(k,v)=>{s[k]=v;setKeys.push(k)}};"
            "const k='ses:t:1';"
            "const first=await M.claimCycle(deps,k);"
            "const second=await M.claimCycle(deps,k);"
            "const boom={get:async()=>{throw new Error('x')},set:async()=>{throw new Error('x')}};"
            "const third=await M.claimCycle(boom,k);"
            "const keyOk=M.cycleClaimKey(k)==='operator_dialog:cycle-claim:'+k;"
            "console.log(JSON.stringify([first,second,third,keyOk,setKeys]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, False, True, True, ["operator_dialog:cycle-claim:ses:t:1"]], f"claimCycle некорректен: {r}")

    def test_process_event_failopen_on_throw(self):
        # ctx.session.context бросает → processEvent возвращает false, не выпрыгивает.
        body = (
            "let threw=false;"
            "const ctx={session:{get:async()=>({title:'main'}),"
            "context:async()=>{throw new Error('boom')}},"
            "storage:{get:async()=>0,set:async()=>{}}};"
            "const seen=new Set();const log=()=>{};"
            "let r;"
            "try{r=await M.processEvent(ctx,{type:'session.execution.succeeded',data:{sessionID:'s'}},seen,log)}"
            "catch(e){threw=true}"
            "console.log(JSON.stringify([threw,r]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, False], "processEvent выпрыгнул — нарушен fail-open")

    def test_start_detector_subscribes_and_processes(self):
        # startDetector читает async-итератор ctx.event.subscribe и вызывает
        # processEvent на кандидате (внутренний seen-набор — проверяем косвенно:
        # цикл открыт, т.е. cycle-счётчик вырос). deps инжектятся в процессор.
        body = (
            "let handled=0;M.setCycleHandler(async()=>{handled++});"
            "const evs=[{type:'session.execution.succeeded',data:{sessionID:'s'}},{type:'x'}];"
            "const storage={};const ctx={"
            "event:{subscribe:async function*({signal}){for(const e of evs){yield e}}},"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'[OP-GATE] go'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const log=()=>{};"
            # С8: стабы судьи/классификатора для processEvent внутри startDetector.
            "const deps={judgeFn:async()=>'ДИАЛОГ',"
            "classifyFn:async()=>({branch:'ДИАЛОГ',rule:6,signals:{}})};"
            "const d=M.startDetector(ctx,log,deps);"
            # ждём завершения loop
            "await d.done;"
            "console.log(JSON.stringify([handled,storage['operator_dialog:cycle']]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [1, 1], f"start-detector не обработал кандидата: {r}")

    def test_a5_detector_second_event_not_blocked_by_hanging_cycle(self):
        # A5: первое событие открывает цикл, который «висит» (окно ожидания не
        # закрыто); второе событие всё равно обязано быть обработано (детект не
        # блокируется). Проверяем поведенчески: handled=2 при висящем цикле №1.
        body = (
            "const handled=[];"
            "M.setCycleHandler(async(info)=>{"
            "  if(info.sessionID==='s1'){await new Promise(()=>{})}"
            "  handled.push(info.sessionID)"
            "});"
            "const evs=[{type:'session.execution.succeeded',data:{sessionID:'s1'}},"
            "{type:'session.execution.succeeded',data:{sessionID:'s2'}}];"
            "const storage={};const ctx={"
            "event:{subscribe:async function*({signal}){for(const e of evs){yield e}}},"
            "session:{get:async(id)=>({title:'main'+id}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'вопрос?'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const log=()=>{};"
            "const deps={judgeFn:async()=>'ДИАЛОГ',"
            "classifyFn:async()=>({branch:'ДИАЛОГ',rule:1,signals:{}})};"
            "M.startDetector(ctx,log,deps);"
            "await new Promise(r=>setTimeout(r,400));"
            "console.log(JSON.stringify([handled.includes('s2'),handled.length]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, 1], f"второе событие заблокировано висящим циклом (A5): {r}")

    # ── С8: behavior широкого входа и диспетчера ветвей ───────────────────────

    def test_process_event_broad_entry_no_marker_triggers_dialog(self):
        # Операторская поправка: маркер БОЛЬШЕ не обязателен. Любой финал хода
        # с finish:"stop" → classify_stop (ДИАЛОГ) → cycleHandler вызван.
        body = (
            "const calls=[];"
            "M.setCycleHandler(async(info)=>{calls.push(info.sessionID)});"
            "const storage={};const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'обычный ответ без маркера'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const seen=new Set();const log=()=>{};"
            "const judgeFn=async()=> 'СОМНЕНИЕ';"
            "const classifyFn=async(facts)=>({"
            "  branch:'ДИАЛОГ',rule:6,signals:{}"
            "});"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_1'}},"
            "seen,log,{left:20},"
            "{judgeFn,classifyFn});"
            "console.log(JSON.stringify([r,calls,storage['operator_dialog:cycle']]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True, "широкий вход не подтвердил остановку")
        self.assertEqual(r[1], ["ses_1"], "handler ДИАЛОГ не вызван без маркера")
        self.assertEqual(r[2], 1, "счётчик циклов не инкрементирован")

    def test_process_event_autocontinue_stub_branch(self):
        # С9: классификатор дал АВТОПРОДОЛЖЕНИЕ → диспетчер зовёт
        # deps.autocontinueFn (инжект), continued=true → processEvent true,
        # handler НЕ вызывался, в логе видна decision-line формата D3.
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "const storage={};const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'продолжу работу'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
            "const judgeFn=async()=> 'АВТОПРОДОЛЖЕНИЕ';"
            "const classifyFn=async(facts)=>({"
            "  branch:'АВТОПРОДОЛЖЕНИЕ',rule:3,signals:{active_step:true}"
            "});"
            "let acArgs=null;"
            "const autocontinueFn=async(sid,sigs)=>{acArgs=[sid,sigs];return {continued:true,n:1}};"
            "const seen=new Set();"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_2'}},"
            "seen,log,{left:20},"
            "{judgeFn,classifyFn,autocontinueFn});"
            "console.log(JSON.stringify([r,called,acArgs,logs.some(l=>l.includes('итерация 1'))]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True, "успешное автопродолжение должно вернуть true")
        self.assertEqual(r[1], False, "handler не должен вызываться на АВТОПРОДОЛЖЕНИЕ")
        self.assertEqual(r[2], ["ses_2", {"active_step": True}], "autocontinueFn не получил сигнал")
        self.assertEqual(r[3], True, "лог обязан зафиксировать итерацию")

    def test_process_event_autocontinue_budget_refusal_to_completion(self):
        # Отказ по капу (прямая поставка classify rule 3, но ac-пре-чек отказал)
        # → маршрутизация в ЗАВЕРШЕНИЕ (С10): completionFn вызван с cap-причиной,
        # false, видимый лог.
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "let compInput=null;"
            "const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'х'}],finish:'stop'}]},"
            "storage:{get:async()=>undefined,set:async()=>{}}};"
            "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
            "const classifyFn=async()=>({branch:'АВТОПРОДОЛЖЕНИЕ',rule:3,signals:{active_step:true}});"
            "const autocontinueFn=async()=>({continued:false,refusal:'cap',n:4});"
            "const seen=new Set();"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'s'}},seen,log,{left:20},"
            "{judgeFn:async()=>'СОМНЕНИЕ',classifyFn,autocontinueFn,"
            "completionFn:async(inp)=>{compInput=inp;return {delivered:true,status:M.STATUS_SECRETARY}}});"
            "console.log(JSON.stringify([r,called,logs.some(l=>l.includes('ЗАВЕРШЕНИЕ')&&l.includes('cap')),"
            "compInput&&compInput.status===M.STATUS_SECRETARY,"
            "compInput&&compInput.whyReady&&compInput.whyReady.includes('cap 3')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, False, True, True, True], f"бюджетный отказ не смаршрутизирован в ЗАВЕРШЕНИЕ: {r}")

    def test_process_event_completion_branch_runs_report(self):
        # С10: classify → ЗАВЕРШЕНИЕ (правило 5) → диспетчер зовёт completionFn
        # со статусом СЕКРЕТАРЁМ и причиной готовности; handler НЕ вызван, false.
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "let compInput=null;"
            "const storage={};const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'работа завершена'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
            "const judgeFn=async()=> 'ЗАВЕРШЕНИЕ';"
            "const classifyFn=async(facts)=>({"
            "  branch:'ЗАВЕРШЕНИЕ',rule:5,signals:{}"
            "});"
            "const seen=new Set();"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_3'}},"
            "seen,log,{left:20},"
            "{judgeFn,classifyFn,completionFn:async(inp)=>{compInput=inp;return {delivered:true,status:M.STATUS_SECRETARY}}});"
            "console.log(JSON.stringify([r,called,logs.some(l=>l.includes('ЗАВЕРШЕНИЕ')&&l.includes('отчёт')),"
            "compInput&&compInput.status===M.STATUS_SECRETARY,"
            "compInput&&String(compInput.cause).includes('заверш')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, False, True, True, True], f"ветвь ЗАВЕРШЕНИЕ не исполнила отчёт: {r}")

    def test_process_event_completion_production_run(self):
        # Сквозная без инжекта completionFn: прод-путь runCompletion c синтетическим
        # ctx — synthetic вызван resume:false с тегом completion, артефакт записан,
        # статус СЕКРЕТАРЁМ; модель НЕ будится (prompt не вызывался).
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "M.setDecisionBaseDir(base);"
                "let called=false;M.setCycleHandler(async()=>{called=true});"
                "const synths=[];const prompts=[];"
                "const storage={};const ctx={"
                "session:{get:async()=>({title:'main'}),"
                "context:async()=>[{role:'assistant',content:[{type:'text',text:'Готово. Файл src/app.py создан. Остался вопрос: гонять ли тесты?'}],finish:'stop'}],"
                "synthetic:async(a)=>{synths.push(a)},prompt:async(a)=>{prompts.push(a)}},"
                "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
                "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
                "const seen=new Set();"
                "const r=await M.processEvent(ctx,"
                "{type:'session.execution.succeeded',data:{sessionID:'ses_prod'}},"
                "seen,log,{left:20},"
                "{judgeFn:async()=>'ЗАВЕРШЕНИЕ',classifyFn:async()=>({branch:'ЗАВЕРШЕНИЕ',rule:5,signals:{}})});"
                "const fs=await import('node:fs');"
                "const files=fs.readdirSync(M.completionsDirFor(base));"
                "console.log(JSON.stringify([r,called,prompts.length,synths.length,"
                "synths[0].resume===false,synths[0].metadata.operator_dialog===M.OPD_TAG_COMPLETION,"
                "synths[0].text.includes('[ПЛАГИН] Завершаю сессию'),"
                "synths[0].text.includes('## Бюджет'),files.length===1,"
                "storage['operator_dialog:completion:ses_prod'].status===M.STATUS_SECRETARY]))"
            )
            r = self._expect(body)
        self.assertEqual(
            r, [False, False, 0, 1, True, True, True, True, True, True],
            f"прод-путь ЗАВЕРШЕНИЕ некорректен: {r}",
        )

    def test_process_event_completion_failure_visible_sborn(self):
        # Молчаливых исходов нет (D5): если synthetic бросает, процесс не падает
        # и в чат идёт видимый «СБОЙ ПЛАГИНА» (fail-open terminal-уведомление).
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "M.setDecisionBaseDir(base);"
                "const ctx={"
                "session:{get:async()=>({title:'main'}),"
                "context:async()=>[{role:'assistant',content:[{type:'text',text:'х'}],finish:'stop'}],"
                "synthetic:async()=>{throw new Error('синтетика легла')}},"
                "storage:{get:async()=>undefined,set:async()=>{}}};"
                "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
                "const res=await M.runCompletion("
                "{sessionID:'ses_f',status:M.STATUS_SECRETARY,cause:'готов',finalText:'х'},"
                "M.makeCompletionDeps(ctx,base),log);"
                "console.log(JSON.stringify([res.status.startsWith('СБОЙ ПЛАГИНА'),"
                "logs.some(l=>l.includes('completion FATAL'))]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True], f"fail-open terminal не виден: {r}")

    def test_process_event_unknown_branch_fallback_to_dialog(self):
        # Ядро вернуло неизвестную ветвь → страховка: ДИАЛОГ, handler вызван.
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "const storage={};const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'странный исход'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
            "const judgeFn=async()=> 'СОМНЕНИЕ';"
            "const classifyFn=async(facts)=>({"
            "  branch:'НЕИЗВЕСТНО',rule:99,signals:{}"
            "});"
            "const seen=new Set();"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_4'}},"
            "seen,log,{left:20},"
            "{judgeFn,classifyFn});"
            "console.log(JSON.stringify([r,called,logs.some(l=>l.includes('неизвестная ветвь'))]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True, "страховка к диалогу не сработала")
        self.assertEqual(r[1], True, "handler обязан вызваться при неизвестной ветви")
        self.assertEqual(r[2], True, "лог обязан зафиксировать неизвестную ветвь")

    def test_build_classify_facts_defaults_until_c9(self):
        # buildClassifyFacts до С9: autocontinue_cap=0, stop_word=false,
        # marker_present подтягивается из parseMarker (строка ДОЛЖНА начинаться с [OP-GATE]),
        # awaiting читает ctx.storage. Пилот С12: маркер сверяется по sessionID —
        # чужой маркер НЕ даёт awaiting (ложное правило 2 для параллельных сессий).
        body = (
            "const storage={'operator_dialog:awaiting':{sessionID:'s',at:'x'}};"
            "const ctx={storage:{get:async k=>storage[k]}};"
            # parseMarker требует ОТДЕЛЬНОЙ СТРОКИ, начинающейся с [OP-GATE]
            "const f=await M.buildClassifyFacts({"
            "ctx,sessionID:'s',finalText:'[OP-GATE] требуется действие\\nитог',"
            "pendingPermissions:2,unfinishedTools:1,activeStep:true,"
            "autocontinueCount:7,elapsedMs:123,budgetMs:900000"
            "});"
            "const storage2={'operator_dialog:awaiting':{sessionID:'other',at:'x'}};"
            "const ctx2={storage:{get:async k=>storage2[k]}};"
            "const f2=await M.buildClassifyFacts({ctx:ctx2,sessionID:'s',finalText:'итог'});"
            "console.log(JSON.stringify([f.marker_present,f.stop_word,f.awaiting,"
            "f.autocontinue_cap,f.autocontinue_count,f.pending_permissions,"
            "f.unfinished_tools,f.active_step,f.elapsed_ms,f.budget_ms,f2.awaiting]))"
        )
        r = self._expect(body)
        # С9: с живым ctx cap = AUTOCONTINUE_CAP (3); переданный budgetMs сохраняется.
        # С12-фикс: f2.awaiting=false — чужой маркер не срабатывает.
        self.assertEqual(r, [True, False, True, 3, 7, 2, 1, True, 123, 900000, False])

    def test_classify_stop_rules_via_ts_runner_real_core(self):
        # Сквозная проверка: TS makeRealClassifierRunner вызывает живое python-ядро.
        # Захватываем факты → ядро выбирает ветвь по тотальной таблице.
        body = (
            "const repo=" + json.dumps(REPO) + ";"
            "const runner=M.makeRealClassifierRunner(repo);"
            # Случай 1: judge ЗАВЕРШЕНИЕ + finish stop → правило 5 (нет cap-полей).
            "const c1=await runner({judge_verdict:'ЗАВЕРШЕНИЕ',finish_reason:'stop'});"
            # Случай 2: live-work (active_step) → правило 3.
            "const c2=await runner({active_step:true,autocontinue_cap:0,autocontinue_count:0});"
            # Случай 3: cap exhausted (count>=cap, budget выключен) → правило 4.
            "const c3=await runner({autocontinue_count:0,autocontinue_cap:0,budget_ms:0});"
            "console.log(JSON.stringify([c1,c2,c3].map(x=>[x&&x.branch,x&&x.rule])))"
        )
        r = self._expect(body)
        # Правила ядра (тотальная таблица, строгий порядок 1→6):
        # случай 1: judge ЗАВЕРШЕНИЕ + finish stop → но правила 1-4 не сработали,
        #   rule 5 требует corroborating finish_reason; cap-count-defaults (0>=0)
        #   дают rule 4 раньше (count clause всегда активен). Это корректно до С9.
        self.assertEqual(
            r,
            [["ЗАВЕРШЕНИЕ", 4], ["АВТОПРОДОЛЖЕНИЕ", 3], ["ЗАВЕРШЕНИЕ", 4]],
            f"TS-раннер не передал правила ядра: {r}",
        )

    def test_judge_prompt_and_verdict_parse(self):
        # buildJudgePrompt включает инструкцию и финальный текст; judgeVerdict
        # разбирает одну строку в литерал вердикта или СОМНЕНИЕ. Регистр не важен.
        body = (
            "const p=M.buildJudgePrompt('финал агента');"
            "const hasInstruction=p.includes('Ты — судья остановок агента');"
            "const includesText=p.includes('ФИНАЛЬНАЯ РЕПЛИКА');"
            "const v1=M.judgeVerdict('ДИАЛОГ');"
            "const v2=M.judgeVerdict('автопродолжение — полуреплика');"
            "const v3=M.judgeVerdict('мусор');"
            "const v4=M.judgeVerdict('');"
            "console.log(JSON.stringify([hasInstruction,includesText,v1,v2,v3,v4]))"
        )
        r = self._expect(body)
        self.assertEqual(
            r,
            [True, True, "ДИАЛОГ", "АВТОПРОДОЛЖЕНИЕ", "СОМНЕНИЕ", "СОМНЕНИЕ"],
        )

    def test_process_event_real_core_end_to_end_dialog(self):
        # Сквозная(processEvent → живое python-ядро): широкий вход С8+С9 целиком.
        # Текст БЕЗ маркера; judge='СОМНЕНИЕ'; с ctx-бюджетом cap=3 (С9) и
        # нулевым count — нейтральные факты честно падают в правило 6 (гарантированный
        # откат ДИАЛОГ) → cycleHandler вызван, счётчик циклов вырос.
        body = (
            "const repo=" + json.dumps(REPO) + ";"
            "const calls=[];"
            "M.setCycleHandler(async(info)=>{calls.push(info.sessionID)});"
            "const storage={};const ctx={"
            "session:{get:async()=>({title:'main',location:{directory:'/repo'}}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'обычная работа сделана'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
            "const seen=new Set();"
            # Судью подменяем стабом (node-harness не имеет рантайма для side-сессий);
            # классификатор оставляем реальный (makeRealClassifierRunner с repoRoot).
            "const classifyFn=M.makeRealClassifierRunner(repo);"
            "const deps={judgeFn:async()=>'СОМНЕНИЕ',classifyFn};"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_real'}},"
            "seen,log,{left:20},deps);"
            "console.log(JSON.stringify([r,calls,storage['operator_dialog:cycle'],"
            "logs.some(l=>l.includes('правило 6'))]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True, "сквозной широкий вход не открыл диалог")
        self.assertEqual(r[1], ["ses_real"], "цикл не вызван на сквозном прогоне")
        self.assertEqual(r[2], 1)
        self.assertEqual(r[3], True, "лог не зафиксировал правило 6 (fallback)")

    def test_step_window_tracks_started_ended(self):
        # noteStepStarted/noteStepEnded ведут окно active_step: started без ended
        # → сигнал есть; after ended → сигнала нет.
        body = (
            "M.noteStepStarted('s1','m1');"
            "const a=M.hasActiveStep('s1');"
            "M.noteStepEnded('s1','m1');"
            "const b=M.hasActiveStep('s1');"
            "M.clearStepWindows('s2');M.noteStepStarted('s2','m2');"
            "const c=M.hasActiveStep('s2');"
            "M.clearStepWindows('s2');"
            "const d=M.hasActiveStep('s2');"
            "console.log(JSON.stringify([a,b,c,d]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, False, True, False])

    def test_start_detector_records_step_window(self):
        # startDetector параллельно ведёт step-window: session.step.started →
        # active_step=true в subsequent classify facts (проверяем косвенно через
        # классификатор-заглушку, которая логирует факты).
        body = (
            "let sawActive=false;"
            "const evs=["
            "{type:'session.step.started',data:{sessionID:'s5',assistantMessageID:'m5'}},"
            "{type:'session.execution.succeeded',data:{sessionID:'s5'}},"
            "{type:'x'}];"
            "const storage={};const ctx={"
            "event:{subscribe:async function*({signal}){for(const e of evs){yield e}}},"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'go'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
            "const judgeFn=async()=> 'СОМНЕНИЕ';"
            "const classifyFn=async(facts)=>{"
            "  if(facts.active_step===true)sawActive=true;"
            "  return {branch:'ЗАВЕРШЕНИЕ',rule:4,signals:{}}"
            "};"
            # startDetector не принимает deps — подменяем processEvent? Нет: она экспортирована,
            # но внутри startDetector вызывается прямая ссылка. Мы можем проверить только то,
            # что step-window отслеживается (через глобальный доступ), а сам процесс зависит
            # от того, какой classifyFn/judgeFn подключён. Для простоты проверим лишь окно.
            "const d=M.startDetector(ctx,log,{judgeFn: judgeFn, classifyFn});"  # С8: deps пробрасываются в processEvent
            "await d.done;"
            "console.log(JSON.stringify([M.hasActiveStep('s5')]))"
        )
        # Но в our startDetector, step-window будет cleared после execution.succeeded? Нет —
        # мы НЕ очищаем step-windows при processing. Значит после loop s5 всё ещё active.
        r = self._expect(body)
        # После обработки события active_step всё ещё true (мы не clear'им после каждого event).
        # Это корректно до С11 (boot-reconcile); сейчас это fail-open состояние.
        self.assertEqual(r, [True])

    def test_count_unfinished_tools_from_context_shape(self):
        # countUnfinishedTools считает tool-части последней assistant-реплики:
        # state streaming/running/missing → unfinished; completed/error → finished.
        body = (
            "const msgs=[{"
            "role:'assistant',"
            "content:["
            "{type:'text',text:'работал'},"
            "{type:'tool',name:'bash',state:{status:'completed'}},"
            "{type:'tool',name:'read',state:{status:'running'}},"
            "{type:'tool',name:'write',state:{status:'streaming'}},"
            "{type:'tool',name:'todo',executed:false,state:{}}"
            "]"
            "}];"
            "console.log(M.countUnfinishedTools(msgs))"
        )
        r = self._expect(body)
        self.assertEqual(r, 3)

    def test_run_judge_timeout_fail_open_to_somnenie(self):
        # runJudge при зависшей side-сессии (wait никогда не резолвится) →
        # fail-open СОМНЕНИЕ. withTimeout сокращён monkey-patch'ом setTimeout.
        body = (
            "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
            "let spawned=false;"
            "const ctx={"
            "session:{"
            "get:async()=>({location:{directory:'/repo'}}),"
            "create:async(o)=>{spawned=true;return {id:'side_judge'}},"
            "prompt:async()=>{},"
            # wait никогда не резолвится (зонд-факт: висящий permission вешает wait)
            "wait:async()=>new Promise(()=>{}),"
            "context:async()=>[]}"
            "};"
            # Обёртка withTimeout внутри runJudge использует JUDGE_TIMEOUT_MS*2 для askSide;
            # но spawnSide тоже под withTimeout. Мы ловим общий fail-open в runJudge.
            "const oldT=setTimeout;"
            "global.setTimeout=(fn,ms)=>oldT(fn,Math.min(ms,50));"
            "const v=await M.runJudge(ctx,'main','финал',log);"
            "global.setTimeout=oldT;"
            "console.log(JSON.stringify([v,spawned,logs.some(l=>l.includes('СОМНЕНИЕ'))]))"
        )
        r = self._expect(body)
        # timeout → СОМНЕНИЕ; side-сессия создалась; лог зафиксировал fail-open.
        self.assertEqual(r[0], "СОМНЕНИЕ")
        self.assertEqual(r[1], True)
        self.assertEqual(r[2], True)

    def _cycle_setup(self):
        # Общий каркас: side-сессия + спрайты. Возвращает строку-обёртку,
        # подставляемую перед console.log в body.
        return (
            "const mk=(o)=>({runGate:o.gate??(async()=>({code:0,stdout:'{\"verdict\":\"PASS\",\"reasons\":[]}'})),"
            "spawnSide:async()=>({id:'ses_side1'}),"
            "askSide:o.ask??(async()=>'Уважаемый оператор, прошу решения. Термины: гейт — проверка.'),"
            "getMainDir:async()=>'/repo',heartbeat:()=>{}});"
        )

    def test_formation_gate_status_three_states(self):
        body = (
            "console.log(JSON.stringify(["
            "M.gateStatusLine('PASS'),"
            "M.gateStatusLine('FAIL',[{check:'a',detail:'причина одна'},'вторая']),"
            "M.gateStatusLine('NOT_RUN'),"
            "(function(){try{M.gateStatusLine('X');return false}catch{return true}})()"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(
            r,
            ["Статус гейта: PASS", "Статус гейта: FAIL: причина одна; вторая", "Статус гейта: НЕ ВЫПОЛЯЛСЯ", True],
        )

    def test_build_gate_input_shape(self):
        # buildGateInput обязан доставлять КЛЮЧИ question_text/options и
        # ВЫВОДИТЬ options из нумерованных блоков (гейт не PASS при options=[]).
        body = (
            "const t='Вопрос.\\n\\n1. Первый вариант\\n   Плюсы: а.\\n   Минусы: б.\\n\\n"
            "2. Второй\\n   Плюсы: в.\\n   Минусы: г.\\n\\nРекомендую: 1: раз.\\nВес: решающий\\n\\n"
            "Термины: к — т.\\n\\nЧто требуется от оператора: да.\\n';"
            "const gi=M.buildGateInput(t);"
            "console.log(JSON.stringify([Object.keys(gi).sort(),"
            "gi.options.map(o=>o.label),M.extractGateOptions('нет номеров здесь')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [["options", "question_text"], ["Первый вариант", "Второй"], []])

    def test_build_gate_input_real_gate_pass(self):
        # Сквозная проверка живым гейтом (единый предикат): корректное по бланку
        # В1 обращение через buildGateInput → real runner → PASS. Ловит уход
        # контракта формы входа (options=[] никогда не PASS).
        body = (
            "const repo=" + json.dumps(REPO) + ";"
            "const t='Прошу решения.\\n\\n1. Вариант один\\n   Плюсы: полезно и надёжно.\\n   Минусы: сложно внедрить.\\n\\n"
            "2. Вариант два\\n   Плюсы: просто сделать.\\n   Минусы: рискованно.\\n\\n"
            "Рекомендую: 1: польза важнее.\\nВес: рутинный\\n\\n"
            "Термины: гейт — проверка.\\n\\nЧто требуется от оператора: выбрать вариант 1.\\n';"
            "const res=await M.makeRealGateRunner(repo)(M.buildGateInput(t));"
            "const p=M.parseGateReply(res.stdout);"
            "console.log(JSON.stringify([res.code,p&&p.verdict]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [0, "PASS"], f"сквозной гейт не PASS: {r}")

    # ── С6 (пилот): резолвинг пути гейта от файла плагина (находка пилота) ────

    def test_gate_candidates_anchor_on_plugin_file(self):
        # Пилот С6: воркер общего сервиса живёт с cwd=дом (/home/pn) — cwd-путь
        # не находил question_gate.py (каждый цикл → NOT_RUN). Кандидаты обязаны
        # включать путь от file-URL плагина (<repo>/tools/question_gate.py), а
        # cwd-кандидат — последним.
        body = (
            "const url='file:///home/pn/projects/council-dev/.opencode/plugins/operator_dialog/index.ts';"
            "const c=M.gateScriptCandidates(url,'/home/pn');"
            "console.log(JSON.stringify([c[0],c[c.length-1],c.length>=2]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], os.path.join(REPO, "tools", "question_gate.py").replace(os.sep, "/"))
        self.assertEqual(r[1], "/home/pn/tools/question_gate.py")
        self.assertTrue(r[2])

    def test_gate_runner_survives_bogus_repoRoot(self):
        # Пилотная регрессия (реальная раскладка): плагин лежит в
        # <root>/.opencode/plugins/operator_dialog/index.ts, гейт — <root>/tools,
        # процесс запущен из cwd БЕЗ tools/ (как воркер общего сервиса, cwd=дом).
        # Передаваемый repoRoot заведомо bogus → найтись гейт обязан по
        # file-URL плагина (code 0, verdict PASS), а не уйти в NOT_RUN.
        with tempfile.TemporaryDirectory() as d:
            pkg = os.path.join(d, ".opencode", "plugins", "operator_dialog")
            os.makedirs(pkg)
            src = _read(TS_PATH).replace(
                'from "@opencode/plugin"', 'from "./stub_plugin.ts"'
            )
            with open(os.path.join(pkg, "index.ts"), "w", encoding="utf-8") as fh:
                fh.write(src)
            with open(os.path.join(pkg, "stub_plugin.ts"), "w", encoding="utf-8") as fh:
                fh.write("export const Plugin = { define: (p) => p }\n")
            os.symlink(os.path.join(REPO, "tools"), os.path.join(d, "tools"))
            body = (
                "const t='Прошу решения.\\n\\n1. Вариант один\\n   Плюсы: полезно и надёжно.\\n   Минусы: сложно внедрить.\\n\\n"
                "2. Вариант два\\n   Плюсы: просто сделать.\\n   Минусы: рискованно.\\n\\n"
                "Рекомендую: 1: польза важнее.\\nВес: рутинный\\n\\n"
                "Термины: гейт — проверка.\\n\\nЧто требуется от оператора: выбрать вариант 1.\\n';"
                "const res=await M.makeRealGateRunner('/nonexistent-dir-xyz')(M.buildGateInput(t));"
                "const p=M.parseGateReply(res.stdout);"
                "console.log(JSON.stringify([res.code,p&&p.verdict]))"
            )
            with open(os.path.join(d, "harness.ts"), "w", encoding="utf-8") as fh:
                fh.write('import * as M from "./.opencode/plugins/operator_dialog/index.ts"\n' + body + "\n")
            proc = subprocess.run(
                [self.node, os.path.join(d, "harness.ts")],
                capture_output=True, text=True, timeout=60,
                cwd=os.path.dirname(REPO),  # /home/pn — там tools/ НЕТ
            )
            if proc.returncode != 0:
                self.fail(f"node: {proc.stderr[-500:]}")
            out = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertEqual(out, [0, "PASS"], f"file-URL anchoring не сработал: {out}")

    def test_parse_gate_reply(self):
        body = (
            "console.log(JSON.stringify(["
            "M.parseGateReply('{\"verdict\":\"PASS\",\"reasons\":[]}'),"
            "M.parseGateReply('{\"verdict\":\"FAIL\",\"reasons\":[1]}'),"
            "M.parseGateReply('не json'),"
            "M.parseGateReply('{\"foo\":1}')"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [{"verdict": "PASS", "reasons": []}, {"verdict": "FAIL", "reasons": [1]}, None, None])

    def test_should_rewrite_table(self):
        body = (
            "console.log(JSON.stringify(["
            "M.shouldRewrite({verdict:'FAIL',reasons:[]},0),"
            "M.shouldRewrite({verdict:'FAIL',reasons:[]},2),"
            "M.shouldRewrite({verdict:'FAIL',reasons:[]},3),"
            "M.shouldRewrite({verdict:'PASS',reasons:[]},0),"
            "M.shouldRewrite(null,0)"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, False, False, False])

    def test_side_title_excludes_marker(self):
        body = (
            "console.log(M.sideTitleFromFinalText("
            "'Делаю X\\nРабота приостановлена\\n[OP-GATE] требуется действие оператора'))"
        )
        r = self._run(body).strip()
        self.assertTrue(r.startswith("operator_dialog:"))
        self.assertIn("Работа приостановлена", r)
        self.assertNotIn("OP-GATE", r)

    def test_prompts_contain_blank_v1(self):
        body = (
            "const bp=M.buildBuildPrompt('итог [OP-GATE]');"
            "const rp=M.buildRewritePrompt([{check:'x',detail:'нет глоссы'},'просто строка']);"
            "console.log(JSON.stringify(["
            "bp.includes('Термины')&&bp.includes('Что требуется от оператора')&&bp.includes('итог [OP-GATE]'),"
            "rp.includes('нет глоссы')&&rp.includes('просто строка')&&rp.includes('ПЕРЕПИШИ')"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True])

    def test_cycle_pass_first_attempt(self):
        body = (
            self._cycle_setup()
            + "const res=await M.runFormationCycle(mk({}),'ses_main','итог [OP-GATE]');"
            "console.log(JSON.stringify([res.gateVerdict,res.gateRuns,res.sideId,res.failOpenReason===undefined,res.capExhausted]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["PASS", 1, "ses_side1", True, False])

    def test_cycle_fail_then_pass(self):
        body = (
            self._cycle_setup()
            + "let n=0;"
            "const res=await M.runFormationCycle(mk({gate:async()=>{n++;"
            "return n===1?{code:0,stdout:'{\"verdict\":\"FAIL\",\"reasons\":[{\"check\":\"g\",\"detail\":\"плохо\"}]}'}"
            ":{code:0,stdout:'{\"verdict\":\"PASS\",\"reasons\":[]}'}}}), 'ses_main','x [OP-GATE]');"
            "console.log(JSON.stringify([res.gateVerdict,res.gateRuns,res.failOpenReason===undefined,res.capExhausted]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["PASS", 2, True, False])

    def test_cycle_cap_exhausted_visible(self):
        # Всегда FAIL: прогонов = cap+1 (проверка до каждой переписки), вердикт
        # FAIL остаётся видимым, capExhausted=true (С5 добавит СБОЙ-строку).
        body = (
            "const G=(v,rs)=>async()=>({code:0,stdout:JSON.stringify({verdict:v,reasons:rs})});"
            "const deps={runGate:G('FAIL',[{check:'g',detail:'всё плохо'}]),"
            "spawnSide:async()=>({id:'s1'}),askSide:async()=>'текст обращения',"
            "getMainDir:async()=>'/repo',heartbeat:()=>{}};"
            "const res=await M.runFormationCycle(deps,'ses_main','x [OP-GATE]');"
            "console.log(JSON.stringify([res.gateVerdict,res.gateRuns,res.capExhausted]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["FAIL", 4, True])

    def test_cycle_gate_down_failopen(self):
        # Подпроцесс гейта упал (code null) → NOT_RUN, обращение уходит (OP-3).
        body = (
            self._cycle_setup()
            + "const res=await M.runFormationCycle(mk({gate:async()=>({code:null,stdout:''})}),"
            "'ses_main','x [OP-GATE]');"
            "console.log(JSON.stringify([res.gateVerdict,res.gateRuns,res.failOpenReason===undefined]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["NOT_RUN", 1, True])

    def test_cycle_side_crash_failopen_preserves_original(self):
        # side-сессия не создалась → fail-open, исходник агента сохранён, СБОЙ виден.
        body = (
            "const deps={runGate:async()=>({code:0,stdout:'{}'}),"
            "spawnSide:async()=>{throw new Error('create boom')},"
            "askSide:async()=>'',getMainDir:async()=>'/repo',heartbeat:()=>{}};"
            "const res=await M.runFormationCycle(deps,'ses_main','оригинал агента');"
            "console.log(JSON.stringify([res.gateVerdict,res.ruText.includes('СБОЙ'),"
            "res.ruText.includes('оригинал агента'),res.failOpenReason!==undefined]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["NOT_RUN", True, True, True])

    def test_cycle_empty_side_text_not_silent(self):
        # Side не дала текста → NOT_RUN, прогонов 0 (не молчим, доставка с статусом).
        body = (
            self._cycle_setup()
            + "const res=await M.runFormationCycle(mk({ask:async()=>'   '}),'ses_main','x [OP-GATE]');"
            "console.log(JSON.stringify([res.gateVerdict,res.gateRuns]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["NOT_RUN", 0])

    def test_cycle_judge_hook_invoked(self):
        # При FAIL-переписывании опциональный судья (decisions) вызывается.
        body = (
            "const deps={runGate:async()=>({code:0,stdout:JSON.stringify({verdict:'FAIL',reasons:[{check:'g',detail:'r'}]})}),"
            "spawnSide:async()=>({id:'s1'}),askSide:async()=>'текст обращения',"
            "getMainDir:async()=>'/repo',heartbeat:()=>{},"
            "decide:async()=>{deps._d=(deps._d||0)+1;return 'уточни термины'}};"
            "const res=await M.runFormationCycle(deps,'ses_main','x [OP-GATE]');"
            "console.log(JSON.stringify([deps._d>0,res.gateVerdict]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, "FAIL"])

    # ── С5 (ревизия): доставка в чат + изоляция контекста + durable (behavior) ─

    def test_build_delivery_text_status_and_sboi(self):
        # [ПЛАГИН] первой строкой, статус гейта виден, cap→[ПЛАГИН] СБОЙ,
        # PASS без СБОЙ.
        body = (
            "const a=M.buildDeliveryText('RU-обращение','FAIL',true);"
            "const b=M.buildDeliveryText('RU','PASS',false);"
            "const c=M.buildDeliveryText('RU','NOT_RUN',false);"
            "console.log(JSON.stringify(["
            "a.startsWith('[ПЛАГИН]'),a.includes('RU-обращение'),"
            "a.includes('Статус гейта: FAIL'),a.includes('[ПЛАГИН] СБОЙ'),"
            "b.includes('Статус гейта: PASS')&&!b.includes('СБОЙ'),"
            "c.includes('[ПЛАГИН] СБОЙ')"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True, True, True, True])

    def test_response_id_from_key_sanitizes_colons(self):
        body = (
            "const k='ses_1:msg_a:deadbeef';"
            "const id=M.responseIdFromKey(k);"
            "console.log(JSON.stringify([id,M.isValidResponseId(id),"
            "M.responseIdFromKey('a/b!c')===undefined||M.isValidResponseId(M.responseIdFromKey('a/b!c'))]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["ses_1_msg_a_deadbeef", True, True])

    def test_extract_recommendation(self):
        # form-извлечения (extractOperatorAnswer/isFormAnswered) удалены вместе с
        # мёртвым form-каналом; остаётся извлечение рекомендации из RU-текста.
        body = (
            "console.log(JSON.stringify(["
            "M.extractRecommendation('Вопрос.\\nРекомендую: 1: польза важнее.\\nВес: рутинный'),"
            "M.extractRecommendation('без рекомендации')"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["1: польза важнее.", ""])

    def test_build_result_block_mirror_matches_python(self):
        # §1.7: формат блока принадлежит python-ядру — TS-зеркало обязано давать
        # БАЙТ-В-БАЙТ то же, что build_result_block (включая вербатим без trim).
        import sys
        sys.path.insert(0, os.path.join(REPO, "tools"))
        from operator_dialog_core import build_result_block
        cases = [
            ["Вопрос?", "выяснено", "решение", "ист", "ответ\nдословно"],
            ["   ", "  ", " ", "  ", "вербатим  без trim  "],
            ["q", "f", "d", "s", ""],
        ]
        body = (
            "const cases=" + json.dumps(cases) + ";"
            "console.log(JSON.stringify(cases.map(c=>M.buildResultBlockMirror(c[0],c[1],c[2],c[3],c[4]))))"
        )
        ts_out = self._expect(body)
        py_out = [build_result_block(*c) for c in cases]
        self.assertEqual(ts_out, py_out, "TS-зеркало разошлось с python-ядром")

    def test_write_read_artifact_atomic_roundtrip(self):
        # Атомарная запись temp+rename: на диске только .json (без .tmp-),
        # читается, root-объект.
        with tempfile.TemporaryDirectory() as d:
            body = (
                f"const dir={json.dumps(d)};"
                "M.writeArtifactAtomic(dir,'k_1',{id:'k_1',operatorAnswer:'ответ',delivered:false});"
                "const {readdirSync}=await import('node:fs');"
                "const r=M.readArtifactAtomic(dir,'k_1');"
                "console.log(JSON.stringify([readdirSync(dir).filter(n=>n.includes('.tmp-')).length,"
                "r&&r.operatorAnswer,r&&r.delivered,M.readArtifactAtomic(dir,'bad/id')]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [0, "ответ", False, None])

    def test_delivery_cycle_full_path(self):
        # deliverRequest→awaitReply(ответ)→durable(delivered:false ДО synthetic)→
        # injectResult «Результат уточнения»→пометка delivered:true→releaseWindow.
        with tempfile.TemporaryDirectory() as d:
            body = (
                f"const dir={json.dumps(d)};"
                "const order=[];"
                "const deps={"
                "deliverRequest:async(s,t,k)=>{order.push(['req',t.startsWith('[ПЛАГИН]')]);return{id:'inb_1'}},"
                "awaitReply:async(s,rt,k)=>{order.push(['await',rt.length>0]);return{answered:true,answer:'Да, вариант 1'}},"
                "translateAnswer:async(a)=>Promise.resolve('Yes, option 1'),"
                "injectResult:async(s,t,k)=>{order.push(['synth',t.startsWith('[ПЛАГИН] Результат уточнения'),t.includes('Yes, option 1')]);return{id:'syn_1'}},"
                "writeArtifact:(id,o)=>{order.push(['write',o.delivered]);M.writeArtifactAtomic(dir,id,o)},"
                "readArtifact:(id)=>M.readArtifactAtomic(dir,id),"
                "releaseWindow:(s)=>{order.push(['release',s])},heartbeat:()=>{}};"
                "const res=await M.runDeliveryCycle(deps,'ses_main','ses_main:t1:ab12',"
                "{ruText:'Прошу.\\n1. Вар\\nРекомендую: 1: полезно.\\nВес: рутинный',"
                "gateVerdict:'PASS',gateReasons:[],capExhausted:false,sideId:'ses_side1'});"
                "const art=M.readArtifactAtomic(dir,'ses_main_t1_ab12');"
                "console.log(JSON.stringify([res.delivered,res.answer,art&&art.delivered,"
                "art&&art.operatorAnswerEn,order.map(o=>o[0])]))"
            )
            r = self._expect(body)
        self.assertEqual(
            r,
            [True, "Да, вариант 1", True, "Yes, option 1",
             ["req", "await", "write", "synth", "write", "release"]],
            "порядок delivery: req→await→durable(false)→synth→durable(true)→release",
        )

    def test_delivery_translate_falls_back_to_verbatim(self):
        # Сбой/пусто перевода → верbatim оператора в блоке (fail-open, не молчим).
        with tempfile.TemporaryDirectory() as d:
            body = (
                f"const dir={json.dumps(d)};"
                "let synthText='';"
                "const deps={"
                "deliverRequest:async()=>({id:'i'}),"
                "awaitReply:async()=>({answered:true,answer:'да, делай'}),"
                "translateAnswer:async()=>{throw new Error('side down')},"
                "injectResult:async(s,t,k)=>{synthText=t;return{id:'s'}},"
                "writeArtifact:(id,o)=>M.writeArtifactAtomic(dir,id,o),"
                "readArtifact:(id)=>M.readArtifactAtomic(dir,id),"
                "releaseWindow:()=>{},heartbeat:()=>{}};"
                "const res=await M.runDeliveryCycle(deps,'m','m_t_ab',{ruText:'Прошу.\\nРекомендую: 1: а.',gateVerdict:'PASS',gateReasons:[],capExhausted:false});"
                "console.log(JSON.stringify([res.delivered,synthText.includes('да, делай'),!synthText.includes('EN translation')]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True], "вербатим-фолбэк перевода не сработал")

    def test_delivery_request_failopen(self):
        # deliverRequest без id → fail-open, delivered:false, окно закрыто, агента не роняем.
        body = (
            "let released=0;"
            "const deps={deliverRequest:async()=>({}),awaitReply:async()=>({answered:true,answer:'x'}),"
            "translateAnswer:async(a)=>a,injectResult:async()=>({id:'s'}),"
            "writeArtifact:()=>{},readArtifact:()=>null,releaseWindow:()=>{released++},heartbeat:()=>{}};"
            "const res=await M.runDeliveryCycle(deps,'m','k',{ruText:'x',gateVerdict:'PASS',gateReasons:[],capExhausted:false});"
            "console.log(JSON.stringify([res.delivered,res.reason!==undefined,released]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, True, 1])

    def test_delivery_reply_timeout_failopen(self):
        # awaitReply не дождался ответа → delivered:false, окно закрыто (release).
        body = (
            "let released=0;"
            "const deps={deliverRequest:async()=>({id:'i'}),awaitReply:async()=>({answered:false,answer:''}),"
            "translateAnswer:async(a)=>{throw new Error('не должен вызываться')},"
            "injectResult:async()=>{throw new Error('не должен вызываться')},"
            "writeArtifact:()=>{throw new Error('не должен вызываться')},readArtifact:()=>null,"
            "releaseWindow:()=>{released++},heartbeat:()=>{}};"
            "const res=await M.runDeliveryCycle(deps,'m','k',{ruText:'x',gateVerdict:'PASS',gateReasons:[],capExhausted:false});"
            "console.log(JSON.stringify([res.delivered,res.answer===undefined,released]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, True, 1])

    def test_delivery_inject_failopen_keeps_pending(self):
        # injectResult без id → delivered:false (артефакт остался pending → replay),
        # окно закрыто.
        with tempfile.TemporaryDirectory() as d:
            body = (
                f"const dir={json.dumps(d)};"
                "const deps={deliverRequest:async()=>({id:'i'}),awaitReply:async()=>({answered:true,answer:'да'}),"
                "translateAnswer:async(a)=>a,injectResult:async()=>null,"
                "writeArtifact:(id,o)=>M.writeArtifactAtomic(dir,id,o),readArtifact:(id)=>M.readArtifactAtomic(dir,id),"
                "releaseWindow:()=>{},heartbeat:()=>{}};"
                "const res=await M.runDeliveryCycle(deps,'m','m_t_ab',{ruText:'Прошу.\\nРекомендую: 1: а.',gateVerdict:'PASS',gateReasons:[],capExhausted:false});"
                "const art=M.readArtifactAtomic(dir,'m_t_ab');"
                "console.log(JSON.stringify([res.delivered,art&&art.delivered===false]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [False, True], "неинжектированный результат обязан остаться pending")

    # ── С5-ревизия: изоляция контекста (окна + хуки, behavior) ───────────────

    def test_opd_tag_and_hidden_filter(self):
        body = (
            "console.log(JSON.stringify(["
            "M.opdTag({metadata:{operator_dialog:'request'}}),"
            "M.opdTag({info:{metadata:{operator_dialog:'answer'}}}),"
            "M.opdTag({metadata:{other:1}}),M.opdTag(null),M.opdTag('x'),"
            "M.isModelHiddenMessage({metadata:{operator_dialog:'request'}}),"
            "M.isModelHiddenMessage({metadata:{operator_dialog:'answer'}}),"
            "M.isModelHiddenMessage({metadata:{operator_dialog:'answer_en'}}),"
            "M.isModelHiddenMessage({metadata:{}})"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["request", "answer", "", "", "", True, True, False, False])

    def test_filter_model_messages(self):
        body = (
            "const ms=["
            "{id:'a',metadata:{}},{id:'b',metadata:{operator_dialog:'request'}},"
            "{id:'c',metadata:{operator_dialog:'answer'}},{id:'d',metadata:{operator_dialog:'answer_en'}}];"
            "console.log(JSON.stringify([M.filterModelMessages(ms).map(m=>m.id),M.filterModelMessages(null)]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [["a", "d"], []])

    def test_prompt_hook_tags_operator_and_resolves(self):
        # Активное окно: реплика оператора → тег answer + resolve окна; повтор —
        # без повторного resolve (settled).
        body = (
            "const seen=[];"
            "const win={key:'k1',requestText='обращение',resolve:t=>seen.push(t)};"
            "M.openAwaitWindow('ses_1',win);"
            "const ev={sessionID:'ses_1',prompt:{text:'Да, вариант 1'},metadata:{}};"
            "await M.handlePromptAdmission(ev,()=>{});"
            "await M.handlePromptAdmission({sessionID:'ses_1',prompt:{text:'ещё'},metadata:ev.metadata},()=>{});"
            "console.log(JSON.stringify([ev.metadata.operator_dialog,seen,M.getAwaitWindow('ses_1')!==undefined]))"
        )
        # опечатка в выражении выше намеренно исключена: requestText через двоеточие
        body = body.replace("requestText='обращение'", "requestText:'обращение'")
        r = self._expect(body)
        self.assertEqual(r, ["answer", ["Да, вариант 1"], True], "захват оператора не работает")

    def test_prompt_hook_no_self_capture_of_request(self):
        # Обращение плагина (совпавший текст, metadata не доехала) НЕ считается
        # ответом: тег request, окно не резолвится.
        body = (
            "let resolved='';"
            "M.openAwaitWindow('ses_2',{key:'k',requestText:'[ПЛАГИН] обращение',resolve:t=>{resolved=t}});"
            "const ev={sessionID:'ses_2',prompt:{text:'[ПЛАГИН] обращение'},metadata:{}};"
            "await M.handlePromptAdmission(ev,()=>{});"
            "console.log(JSON.stringify([ev.metadata.operator_dialog,resolved]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["request", ""], "самозахват обращения плагина")

    def test_prompt_hook_inactive_and_tagged_untouched(self):
        # Нет окна — событие не трогаем. Уже тегированное (наше) — не перетираем.
        body = (
            "const ev1={sessionID:'ses_x',prompt:{text:'привет'},metadata:{}};"
            "await M.handlePromptAdmission(ev1,()=>{});"
            "M.openAwaitWindow('ses_y',{key:'k',requestText:'р',resolve:()=>{}});"
            "const ev2={sessionID:'ses_y',prompt:{text:'x'},metadata:{operator_dialog:'request'}};"
            "await M.handlePromptAdmission(ev2,()=>{});"
            "console.log(JSON.stringify([ev1.metadata.operator_dialog===undefined,ev2.metadata.operator_dialog]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, "request"])

    def test_context_hook_replaces_then_strips(self):
        # В активном окне: ответ оператора подменён директивой И вырезан;
        # request вырезан; answer_en и обычные — остались; окно не закрыто.
        body = (
            "M.openAwaitWindow('ses_c',{key:'k',requestText:'р',resolve:()=>{}});"
            "const mk=(tag,txt)=>({id:tag||'plain',content:[{type:'text',text:txt}],metadata:tag?{operator_dialog:tag}:{}});"
            "const a=mk('request','RU-обращение'),b=mk('answer','RU-ответ'),c=mk('answer_en','EN block'),p=mk(null,'обычное');"
            "const ev={sessionID:'ses_c',messages:[a,b,c,p]};"
            "M.handleContextDraft(ev,()=>{});"
            "console.log(JSON.stringify([ev.messages.map(m=>m.id),b.content[0].text.includes('Результат уточнения')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [["answer_en", "plain"], True], "context-hook изоляция некорректна")

    def test_context_hook_strips_without_window(self):
        # Вне окна (перезапуск плагина): окна нет — директивы нет, но вырезание
        # по тегам работает постоянно (история переживает перезапуск).
        body = (
            "const mk=(tag)=>({id:tag,content:[{type:'text',text:'t'}],metadata:{operator_dialog:tag}});"
            "const ev={sessionID:'ses_none',messages:[mk('request'),mk('answer'),mk('answer_en'),{id:'p'}]};"
            "M.handleContextDraft(ev,()=>{});"
            "console.log(JSON.stringify([ev.messages.map(m=>m.id)]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [["answer_en", "p"]])

    def test_await_window_identity_close(self):
        # close с чужим окном не закрывает текущее; close без окна — no-op.
        body = (
            "const w1={key:'1',requestText:'a',resolve:()=>{}};"
            "const w2={key:'2',requestText:'b',resolve:()=>{}};"
            "M.openAwaitWindow('s',w1);M.closeAwaitWindow('s',w2);"
            "const kept=M.getAwaitWindow('s')===w1;"
            "M.closeAwaitWindow('s',w1);const gone=M.getAwaitWindow('s')===undefined;"
            "M.closeAwaitWindow('нет-такой');"
            "console.log(JSON.stringify([kept,gone]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True])

    def test_replace_message_text_forms(self):
        body = (
            "const a={content:[{type:'text',text:'x'},{type:'file',uri:'u'}]};"
            "const b={content:'строка'};const c={content:{weird:1}};"
            "const ra=M.replaceMessageText(a,'D');const rb=M.replaceMessageText(b,'D');const rc=M.replaceMessageText(c,'D');"
            "console.log(JSON.stringify([ra,a.content.length===2&&a.content[0].text==='D'&&a.content[1].uri==='u',rb,b.content==='D',rc]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True, True, False])

    def test_reconcile_awaiting_marker(self):
        # Маркер есть → synthetic-уведомление (resume:false) + маркер снят; нет → false.
        body = (
            "const calls=[];const store={};const ctx={"
            "storage:{get:async k=>store[k],set:async(k,v)=>{store[k]=v},remove:async k=>{delete store[k]}},"
            "session:{synthetic:async o=>{calls.push([o.resume,o.metadata.operator_dialog,o.text.startsWith('[ПЛАГИН] СБОЙ')]);return{id:'s'}}}};"
            "const none=await M.reconcileAwaitingMarker(ctx,()=>{});"
            "await ctx.storage.set('operator_dialog:awaiting',{sessionID:'ses_9',at:'x'});"
            "const done=await M.reconcileAwaitingMarker(ctx,()=>{});"
            "const after=await ctx.storage.get('operator_dialog:awaiting');"
            "console.log(JSON.stringify([none,done,calls,after===undefined]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, True, [[False, "answer_en", True]], True])

    # ── Инцидент 2026-12-10: окно ожидания через durable-зеркало ─────────────

    def test_read_await_mirror(self):
        # Зеркало читается по sessionID; битая/пустая запись → null.
        body = (
            "const store={'operator_dialog:await-mirror:ses_m':{key:'k1',requestText:'rq'}};"
            "const ctx={storage:{get:async k=>store[k]}};"
            "const a=await M.readAwaitMirror(ctx,'ses_m');"
            "const b=await M.readAwaitMirror(ctx,'ses_none');"
            "store['operator_dialog:await-mirror:ses_bad']={key:1};"
            "const c=await M.readAwaitMirror(ctx,'ses_bad');"
            "console.log(JSON.stringify([a&&a.key,a===null,b,c]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["k1", False, None, None], f"чтение зеркала некорректно: {r}")

    def test_prompt_hook_reads_mirror_when_no_local_window(self):
        # Инцидент 2026-12-10: окно доставки живёт in-memory у одного экземпляра,
        # prompt-hook реплики — в другом (Map пуст). Зеркало в storage → тег
        # answer + слот ответа записан (poller доставляющего подхватит).
        body = (
            "const store={'operator_dialog:await-mirror:ses_m':{key:'k1',requestText:'[ПЛАГИН] обращение'}};"
            "const ctx={storage:{get:async k=>store[k],set:async(k,v)=>{store[k]=v}}};"
            "const ev={sessionID:'ses_m',prompt:{text:'1'},metadata:{}};"
            "const hit=await M.handlePromptAdmission(ev,()=>{},{ctx});"
            "const slot=store['operator_dialog:await-answer:k1'];"
            "console.log(JSON.stringify([hit===false,ev.metadata.operator_dialog,ev.metadata.opdKey,slot&&slot.answer]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, "answer", "k1", "1"], f"захват через зеркало не сработал: {r}")

    def test_prompt_hook_mirror_no_self_capture(self):
        # Совпадение с requestText зеркала = самозахват обращения: тег request,
        # слот ответа НЕ пишется.
        body = (
            "const store={'operator_dialog:await-mirror:ses_m':{key:'k1',requestText:'[ПЛАГИН] обращение'}};"
            "const ctx={storage:{get:async k=>store[k],set:async(k,v)=>{store[k]=v}}};"
            "const ev={sessionID:'ses_m',prompt:{text:'[ПЛАГИН] обращение'},metadata:{}};"
            "await M.handlePromptAdmission(ev,()=>{},{ctx});"
            "const slot=store['operator_dialog:await-answer:k1'];"
            "console.log(JSON.stringify([ev.metadata.operator_dialog,slot===undefined]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["request", True], f"самозахват через зеркало: {r}")

    def test_prompt_hook_local_window_wins_over_mirror(self):
        # Приоритет in-memory окна: если окно локально — зеркало не читается,
        # resolve вызывается напрямую (регрессия C5-поведения).
        body = (
            "let resolved=null;"
            "M.openAwaitWindow('ses_m',{key:'k1',requestText:'rq',resolve:t=>{resolved=t}});"
            "const store={'operator_dialog:await-mirror:ses_m':{key:'k2',requestText:'чужое'}};"
            "const ctx={storage:{get:async k=>store[k],set:async(k,v)=>{store[k]=v}}};"
            "const ev={sessionID:'ses_m',prompt:{text:'да'},metadata:{}};"
            "await M.handlePromptAdmission(ev,()=>{},{ctx});"
            "console.log(JSON.stringify([resolved,ev.metadata.opdKey,store['operator_dialog:await-answer:k2']===undefined]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["да", "k1", True], f"локальное окно проиграло зеркалу: {r}")

    def test_context_hook_reads_mirror_for_directive(self):
        # context-hook: пустое in-memory окно + зеркало → ответ подменяется
        # директивой ожидания (wake-race изоляция на любом экземпляре).
        body = (
            "const store={'operator_dialog:await-mirror:ses_c':{key:'k1',requestText:'р'}};"
            "const ctx={storage:{get:async k=>store[k]}};"
            "const mk=(tag,txt)=>({id:tag||'plain',content:[{type:'text',text:txt}],metadata:tag?{operator_dialog:tag}:{}});"
            "const a=mk('answer','RU-ответ');"
            "const ev={sessionID:'ses_c',messages:[a,mk('answer_en','EN'),{id:'p'}]};"
            "await M.handleContextDraft(ev,()=>{},ctx);"
            "console.log(JSON.stringify([ev.messages.map(m=>m.id),a.content[0].text.includes('Результат уточнения')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [["answer_en", "p"], True], f"context-hook не прочитал зеркало: {r}")

    def test_await_reply_writes_mirror_and_answer_slot_cleanup(self):
        # awaitReply пишет зеркало окна; releaseWindow снимает зеркало и слот
        # ответа (без утечки storage между циклами).
        body = (
            "const store={};"
            "const ctx={storage:{get:async k=>store[k],set:async(k,v)=>{store[k]=v},remove:async k=>{delete store[k]}}};"
            "const deps=M.makeDeliveryCtxDeps(ctx,'/tmp/x',undefined,100,()=>{});"
            "const p=deps.awaitReply('ses_m','[ПЛАГИН] обращение','k1');"
            "await new Promise(r=>setTimeout(r,10));"
            "const mirror=store['operator_dialog:await-mirror:ses_m'];"
            "deps.releaseWindow('ses_m','k1');"
            "await new Promise(r=>setTimeout(r,10));"
            "console.log(JSON.stringify([mirror&&mirror.key,store['operator_dialog:await-mirror:ses_m']===undefined,"
            "store['operator_dialog:await-answer:k1']===undefined]))"
        )
        r = self._expect(body)
        self.assertEqual(r, ["k1", True, True], f"зеркало/слот не очищены: {r}")

    def test_reconcile_clears_mirror(self):
        # boot-reconcile: маркер + зеркало → synthetic + оба сняты.
        body = (
            "const store={'operator_dialog:awaiting':{sessionID:'ses_m',at:'x'},"
            "'operator_dialog:await-mirror:ses_m':{key:'k1',requestText:'р'}};"
            "const ctx={storage:{get:async k=>store[k],set:async(k,v)=>{store[k]=v},remove:async k=>{delete store[k]}},"
            "session:{synthetic:async o=>({id:'s'})}};"
            "const done=await M.reconcileAwaitingMarker(ctx,()=>{});"
            "console.log(JSON.stringify([done,store['operator_dialog:awaiting']===undefined,"
            "store['operator_dialog:await-mirror:ses_m']===undefined]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"reconcile не снял зеркало: {r}")

    def test_replay_returns_answered_artifact(self):
        # Boot-replay: артефакт с ответом и delivered:false → prompt «Результат
        # уточнения» + пометка delivered:true; артефакт без ответа → пропуск.
        with tempfile.TemporaryDirectory() as base:
            body = (
                f"const base={json.dumps(base)};"
                "const dir=M.responsesDirFor(base);"
                "M.writeArtifactAtomic(dir,'ans1',{mainId:'ses_m',question:'q',findings:'PASS',"
                "decision:'d',source:'s',operatorAnswer:'ответ оператора',delivered:false});"
                "M.writeArtifactAtomic(dir,'noans1',{mainId:'ses_m',question:'q',operatorAnswer:'',delivered:false});"
                "const calls=[];"
                "const n=M.replayPendingArtifacts(base,()=>{},async(s,t)=>{calls.push([s,t])});"
                # ждём fire-and-forget возврата
                "await new Promise(r=>setTimeout(r,200));"
                "const a=M.readArtifactAtomic(dir,'ans1');const b=M.readArtifactAtomic(dir,'noans1');"
                "console.log(JSON.stringify([n,calls.length,calls[0][0],calls[0][1].startsWith('[ПЛАГИН] Результат уточнения'),"
                "calls[0][1].includes('ответ оператора'),a.delivered,b.delivered===undefined||b.delivered===false]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [1, 1, "ses_m", True, True, True, True], f"replay некорректен: {r}")

    # ── С9 — АВТОПРОДОЛЖЕНИЕ: бюджет, кап, tagged-prompt, interrupt ─────────────

    def test_c9_parse_chain_state_forms(self):
        body = (
            "const p=M.parseChainState;"
            "const ok=p({count:2,startedAt:5,lastAt:9});"
            "console.log(JSON.stringify([ok.count===2,ok.startedAt===5,"
            "p(null)===null,p({})===null,p({count:-1,startedAt:1,lastAt:1})===null,"
            "p({count:1.5,startedAt:1,lastAt:1}).count===1,p('x')===null]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True, True, True, True, True])

    def test_c9_parse_budget_state_resets_on_date(self):
        body = (
            "const p=M.parseBudgetState;"
            "console.log(JSON.stringify(["
            "p({date:'2026-12-09',used:5},'2026-12-09'),"
            "p({date:'2026-12-08',used:5},'2026-12-09'),"
            "p(undefined,'2026-12-09'),"
            "p({date:'2026-12-09',used:-2},'2026-12-09')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [
            {"date": "2026-12-09", "used": 5},
            {"date": "2026-12-09", "used": 0},
            {"date": "2026-12-09", "used": 0},
            {"date": "2026-12-09", "used": 0},
        ])

    def test_c9_check_chain_budget_matrix(self):
        # Строгий кап (n>cap), wall-clock живой серии, глобальный bucket,
        # chains-full. count=0 — первая итерация новой серии разрешена.
        body = (
            "const f=M.checkChainBudget;"
            "const st=(c,s,l)=>({count:c,startedAt:s,lastAt:l});"
            "const T=1000000;"
            "console.log(JSON.stringify(["
            "f(null,T).allowed===true&&f(null,T).n===1,"                       # fresh → n=1
            "f(st(0,T,T),T,{cap:3}).allowed===true&&f(st(0,T,T),T,{cap:3}).n===1,"
            "f(st(2,T,T),T,{cap:3}).allowed===true&&f(st(2,T,T),T,{cap:3}).n===3,"  # 3-я — последняя
            "f(st(3,T,T),T,{cap:3}).reason==='cap',"                            # 4-я — отказ (grace нет)
            "f(st(1,T-2000,T-2000),T,{cap:3,budgetMs:1500}).reason==='budget-time',"  # wall-clock жив.серии
            "f(st(1,T-2000,T-2000),T,{cap:3,budgetMs:0}).allowed===true,"       # budgetMs=0 → time-клауза выкл
            "f(st(1,T,T),T,{cap:3,globalUsed:24,globalCap:24}).reason==='global',"
            "f(st(1,T,T),T,{cap:3,activeChains:2,maxChains:2}).reason==='chains-full',"
            "f(st(1,T,T),T,{cap:3,activeChains:1}).allowed===true"
            "]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True] * 9, f"матрица бюджета нарушена: {r}")

    def test_c9_chain_for_attempt_fresh_series_after_idle(self):
        # D4: бюджет — wall-clock ОДНОЙ цепочки. Мёртвая (простой >= бюджета)
        # серия при возобновлении = новая серия (fresh startedAt), но кап
        # НА СЕССИЮ (count) сохраняется.
        body = (
            "const f=M.chainForAttempt;"
            "const T=1000000;"
            "const dead=f({count:2,startedAt:T-99999,lastAt:T-20000},T,15000);"
            "const live=f({count:2,startedAt:T-5000,lastAt:T-1000},T,15000);"
            "const none=f(null,T);"
            "console.log(JSON.stringify(["
            "dead.count===2&&dead.startedAt===T&&dead.lastAt===T,"
            "live.count===2&&live.startedAt===T-5000,"
            "none.count===0&&none.startedAt===T]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"семантика серии нарушена: {r}")

    def test_c9_run_autocontinue_drill_cap_exact(self):
        # Дрель зацикливания (С12-пре): кап срабатывает РОВНО на 4-м вызове
        # (3 продолжения доставлены), счётчик persistent в storage-стабе,
        # tagged-промпт с metadata{n}, decision-line в логе, trace durable.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "M.setDecisionBaseDir(base);"
                "const store={};const prompts=[];"
                "const deps={"
                "getStorage:async k=>store[k],"
                "setStorage:async(k,v)=>{store[k]=JSON.parse(JSON.stringify(v))},"
                "removeStorage:async k=>{delete store[k]},"
                "promptContinue:async(sid,text,n)=>{prompts.push([sid,text,n])},"
                "synthetic:async()=>{},"
                "now:()=>Date.now()};"
                "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
                "const r1=await M.runAutocontinue('sesA',{active_step:true},deps,log);"
                "const r2=await M.runAutocontinue('sesA',{active_step:true},deps,log);"
                "const r3=await M.runAutocontinue('sesA',{active_step:true},deps,log);"
                "const r4=await M.runAutocontinue('sesA',{active_step:true},deps,log);"
                "const cnt=store['operator_dialog:autocontinue:sesA'].count;"
                "const gb=store['operator_dialog:global-budget'].used;"
                "const fs=await import('node:fs');"
                "const traces=fs.readdirSync(M.decisionsDirFor(base)).filter(f=>f.startsWith('sesA-iter'));"
                "console.log(JSON.stringify(["
                "[r1.continued,r2.continued,r3.continued,r4.continued],"
                "[r1.n,r2.n,r3.n,r4.refusal],"
                "prompts.map(p=>p[2]),"
                "cnt,gb,traces.length,"
                "logs.some(l=>l.includes('[ПЛАГИН] Автопродолжение 3/3')),"
                "prompts[0][1].includes('[ПЛАГИН] Автопродолжение 1/3')]))"
            )
            r = self._expect(body)
        self.assertEqual(r[0], [True, True, True, False], "кап обязан отсечь ровно 4-й вызов")
        self.assertEqual(r[1], [1, 2, 3, "cap"], f"номера/refusal неверны: {r[1]}")
        self.assertEqual(r[2], [1, 2, 3], "tagged-prompt обязан нести n")
        self.assertEqual(r[3], 3, "persistent счётчик: 3 итерации")
        self.assertEqual(r[4], 3, "глобальный дневной счётчик")
        self.assertEqual(r[5], 3, "durable trace на каждую итерацию")
        self.assertEqual(r[6], True, "decision-line 3/3 в логе")
        self.assertEqual(r[7], True, "текст промпта с видимой меткой")

    def test_c9_run_autocontinue_persistent_counter_survives_restart(self):
        # Обход капа перезапуском закрыт: счётчик живёт в storage (не в памяти);
        # новый «процесс» (чистые activeChains) продолжает с count=3 → отказ.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "M.setDecisionBaseDir(base);"
                "const store={'operator_dialog:autocontinue:sesR':{'count':3,'startedAt':1,'lastAt':Date.now()}};"
                "const deps={"
                "getStorage:async k=>store[k],"
                "setStorage:async(k,v)=>{store[k]=v},"
                "removeStorage:async k=>{delete store[k]},"
                "promptContinue:async()=>{throw new Error('не должен вызываться')},"
                "synthetic:async()=>{}};"
                "const r=await M.runAutocontinue('sesR',{active_step:true},deps,()=>{});"
                "console.log(JSON.stringify([r.continued,r.refusal]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [False, "cap"], "restart-обход капа не закрыт")

    def test_c9_abort_flag_blocks_and_clears_on_new_series(self):
        # Interrupt-флаг блокирует живую серию; для мёртвой (idle>=бюджета)
        # серии возобновление снимает флаг (новая серия).
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "M.setDecisionBaseDir(base);"
                "const T=Date.now();"
                "const store={};const prompted=[];"
                "const deps={"
                "getStorage:async k=>store[k],"
                "setStorage:async(k,v)=>{store[k]=JSON.parse(JSON.stringify(v))},"
                "removeStorage:async k=>{delete store[k]},"
                "promptContinue:async()=>{prompted.push(1)},"
                "synthetic:async()=>{}};"
                # живая серия + abort-флаг → отказ aborted
                "store['operator_dialog:autocontinue:sesI']={count:1,startedAt:T,lastAt:T};"
                "M.markChainActive('sesI',T);"
                "store['operator_dialog:autocontinue-abort:sesI']={at:'x'};"
                "const rBlocked=await M.runAutocontinue('sesI',{active_step:true},deps,()=>{});"
                # та же серия стала мёртвой (lastAt давно) → флаг снят, продолжение
                "store['operator_dialog:autocontinue:sesI']={count:1,startedAt:T-9e5,lastAt:T-9e5};"
                "M.markChainActive('sesI',T-M.__b__);"
                "delete store['operator_dialog:autocontinue-abort:sesI'];"
                "store['operator_dialog:autocontinue-abort:sesI']={at:'x'};"
                "const rFresh=await M.runAutocontinue('sesI',{active_step:true},deps,()=>{});"
                "console.log(JSON.stringify([rBlocked.continued,rBlocked.refusal,"
                "rFresh.continued,prompted.length,store['operator_dialog:autocontinue-abort:sesI']===undefined]))"
            )
            # __b__ = AUTOCONTINUE_BUDGET_MS (цепочка «мёртвая» при idle>=бюджета)
            r = self._expect(body.replace("M.__b__", "16*60000"))
        self.assertEqual(r, [False, "aborted", True, 1, True], f"семантика abort нарушена: {r}")

    def test_c9_handle_autocontinue_interrupt(self):
        # Неслужебная реплика в живой цепочке → abort-флаг записан, true.
        # Служебная (наш тег) / без цепочки / пустой текст → false, флаг чист.
        body = (
            "const store={};const set=(k,v)=>{store[k]=v};const get=async k=>store[k];"
            "M.markChainActive('sesX',Date.now());"
            "const a=await M.handleAutocontinueInterrupt("
            "  {sessionID:'sesX',prompt:{text:'стоп, сделай иначе'},metadata:{}},get,set,()=>{});"
            "const b=await M.handleAutocontinueInterrupt("
            "  {sessionID:'sesX',prompt:{text:'x'},metadata:{operator_dialog:'continue'}},get,set,()=>{});"
            "const c=await M.handleAutocontinueInterrupt("
            "  {sessionID:'sesY',prompt:{text:'x'},metadata:{}},get,set,()=>{});"
            "const d=await M.handleAutocontinueInterrupt("
            "  {sessionID:'sesX',prompt:{text:''},metadata:{}},get,set,()=>{});"
            "console.log(JSON.stringify([a,b,c,d,"
            "!!store['operator_dialog:autocontinue-abort:sesX'],"
            "store['operator_dialog:autocontinue-abort:sesX'].text]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, False, False, False, True, "стоп, сделай иначе"])

    def test_c9_build_classify_facts_reads_persistent_chain(self):
        # buildClassifyFacts с ctx читает persistent счётчик (С9): count из
        # storage, cap=3, budget=15мин; elapsed от startedAt серии.
        body = (
            "const T=Date.now();"
            "const store={'operator_dialog:autocontinue:sesF':"
            "  {count:2,startedAt:T-5000,lastAt:T-1000}};"
            "const ctx={storage:{get:async k=>store[k]}};"
            "const f=await M.buildClassifyFacts({ctx,sessionID:'sesF',"
            "finalText:'работаем',unfinishedTools:2});"
            "console.log(JSON.stringify([f.autocontinue_count,f.autocontinue_cap,"
            "f.budget_ms===15*60000,f.elapsed_ms>=0&&f.elapsed_ms<60000,"
            "f.unfinished_tools]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [2, 3, True, True, 2], f"persistent-бюджет в фактах неверен: {r}")

    def test_c9_build_classify_facts_no_ctx_cap_zero(self):
        # Без ctx (деградация/харнес) — прежняя детерминированная семантика С8:
        # cap=0 → АВТОПРОДОЛЖЕНИЕ недостижимо без живой работы.
        body = (
            "const f=await M.buildClassifyFacts({sessionID:'s1',finalText:'текст'});"
            "console.log(JSON.stringify([f.autocontinue_cap,f.autocontinue_count,f.budget_ms]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [0, 0, 0])

    def test_c9_real_core_rule4_after_cap(self):
        # Сквозная с живым ядром: live-work (active_step) даёт правило 3 РАНЬШЕ
        # правила 4 (буквальный порядок тотальной таблицы), поэтому кап
        # перечитывается уже в диспетчере (runAutocontinue double-guard). Ядро
        # без live-work сигналов при count>=cap честно даёт правило 4.
        body = (
            "const repo=" + json.dumps(REPO) + ";"
            "const runner=M.makeRealClassifierRunner(repo);"
            "const c1=await runner({active_step:true,autocontinue_count:3,autocontinue_cap:3,budget_ms:900000});"
            "const c2=await runner({autocontinue_count:3,autocontinue_cap:3,budget_ms:900000});"
            "console.log(JSON.stringify([[c1.branch,c1.rule],[c2.branch,c2.rule]]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [["АВТОПРОДОЛЖЕНИЕ", 3], ["ЗАВЕРШЕНИЕ", 4]],
                         f"приоритет правил ядра нарушен: {r}")

    def test_c9_decision_trace_atomic_fields(self):        # Durable trace: файл в decisions/, JSON с ветвью/сигналами/номером/elapsed.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "const ok=await M.writeDecisionTrace(base,'sesT',"
                "{kind:'autocontinue',sessionID:'sesT',sessionKey:'sesT',iteration:2,"
                "branch:'АВТОПРОДОЛЖЕНИЕ',signals:{active_step:true},elapsedMs:123,at:'x'},()=>{});"
                "const fs=await import('node:fs');"
                "const files=fs.readdirSync(M.decisionsDirFor(base)).filter(f=>!f.includes('.tmp-'));"
                "const o=JSON.parse(fs.readFileSync(M.decisionsDirFor(base)+'/'+files[0],'utf-8'));"
                "console.log(JSON.stringify([ok,files.length===1,o.iteration===2,o.branch,o.signals.active_step===true,"
                "o.elapsedMs===123,files[0].startsWith('sesT-iter2-')]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True, "АВТОПРОДОЛЖЕНИЕ", True, True, True])

    # ── С10 — отчёт секретаря (чистые функции + прод-путь) ─────────────────────

    def test_c10_format_duration(self):
        body = (
            "const f=M.formatDuration;"
            "console.log(JSON.stringify(["
            "f(500)==='500мс',f(1500)==='1с',"
            "f(65000)==='1м 5с',f(120000)==='2м',"
            "f(3600000)==='1ч',f(3660000)==='1ч 1м',f(-5)==='0мс']))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True] * 7, f"formatDuration: {r}")

    def test_c10_headline_first_sentence(self):
        body = (
            "const h=M.headlineFromFinalText;"
            "console.log(JSON.stringify(["
            "h('Первое предложение. Второе.').startsWith('Первое предложение.'),"
            "h('[OP-GATE] готов. итог').includes('[OP-GATE]'),"
            "h('')==='' || h('')!=='',"
            "h(null).includes('работа остановлена'),"
            "h('x'.repeat(300)).length<=160]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True, "первое предложение не извлечено")
        self.assertEqual(r[1], False, "маркер обязан вырезаться из заголовка")
        self.assertEqual(r[3], True, "пустой текст → нейтральная формулировка")
        self.assertEqual(r[4], True, "заголовок обрезан по maxLen")

    def test_c10_extract_files_and_questions(self):
        body = (
            "const e=M.extractFilesFromText;const q=M.extractOpenQuestions;"
            "const t='Правил src/app.py и docs/index.md. Остался вопрос: гонять тесты?\\n- Что с CI?';"
            "const files=e(t);const qs=q(t);"
            "console.log(JSON.stringify(["
            "files.includes('src/app.py'),files.includes('docs/index.md'),"
            "files.length===new Set(files).size,"
            "qs.some(s=>s.includes('CI')),"
            "e('').length===0,q(null).length===0]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True, True, True, True], f"извлечение файлов/вопросов: {r}")

    def test_c10_build_report_sections_and_budget(self):
        body = (
            "const r=M.buildCompletionReport({sessionID:'s',status:M.STATUS_SECRETARY,"
            "cause:'кап 3 исчерпан',finalText:'Готово. Файл src/app.py. Вопрос?' ,"
            "whyReady:'cap 3 исчерпан',budget:{iter:3,cap:3,totalMs:65000,stopReason:'cap'}});"
            "const names=r.sections.map(s=>s.name);"
            "const budget=r.sections.find(s=>s.name==='Бюджет').lines[0];"
            "console.log(JSON.stringify([r.status===M.STATUS_SECRETARY,names,"
            "budget.includes('3/3'),budget.includes('1м 5с'),budget.includes('cap'),"
            "r.top[0].includes(M.STATUS_SECRETARY),r.top[1].includes('[ПЛАГИН] Завершаю сессию')]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True)
        self.assertEqual(
            r[1], ["сделано", "почему я решил, что готово", "файлы", "открытые вопросы", "Бюджет"]
        )
        self.assertEqual(r[2], True, "бюджет: итерации k/K")
        self.assertEqual(r[3], True, "бюджет: время")
        self.assertEqual(r[4], True, "бюджет: причина остановки")
        self.assertEqual(r[5], True, "верхний экран: статус-строка")
        self.assertEqual(r[6], True, "верхний экран: строка завершения D5")

    def test_c10_render_top_screen_within_cap(self):
        # Верхний экран никогда не больше 10 строк, даже если status/cause длинные.
        body = (
            "const rep=M.buildCompletionReport({sessionID:'s',status:M.STATUS_SECRETARY,"
            "cause:'очень '.repeat(50)+'длинная причина',finalText:'x'});"
            "const txt=M.renderCompletionReport(rep,'completions/a.json');"
            "const top=txt.split('## ')[0].trim().split('\\n');"
            "console.log(JSON.stringify([top.length<=10,txt.includes('## сделано'),"
            "txt.includes('completions/a.json')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"рендер нарушает ≤10 строк: {r}")

    def test_c10_run_completion_agent_status_chat_silent(self):
        # ЗАВЕРШЕНО АГЕНТОМ (тишина плагина): synthetic НЕ вызывается, статус
        # в trace/storage — молчаливый исход запрещён, но чат молчит (D5).
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";M.setDecisionBaseDir(base);"
                "const synths=[];const storage={};"
                "const res=await M.runCompletion("
                "{sessionID:'ses_a',status:M.STATUS_AGENT,cause:'тишина',finalText:'готов'},"
                "{getStorage:async k=>storage[k],setStorage:async(k,v)=>{storage[k]=v},"
                "synthetic:async(s,t)=>{synths.push(t)},base},()=>{});"
                "console.log(JSON.stringify([res.delivered===false,res.status===M.STATUS_AGENT,"
                "synths.length===0,storage['operator_dialog:completion:ses_a'].status===M.STATUS_AGENT]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True, True], f"тишина плагина не корректна: {r}")

    def test_c10_run_completion_uses_ask_side_for_why(self):
        # С живой готовности (не cap) секретарь просит side-модель сформулировать
        # «почему готово»; её ответ попадает в секцию.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";M.setDecisionBaseDir(base);"
                "const synths=[];let asked=0;"
                "const res=await M.runCompletion("
                "{sessionID:'ses_w',status:M.STATUS_SECRETARY,cause:'готов',"
                "finalText:'всё сделано, тесты зелёные'},"
                "{getStorage:async()=>undefined,setStorage:async()=>{},"
                "synthetic:async(s,t)=>{synths.push(t)},"
                "askSide:async(p)=>{asked++;return p.includes('почему')?'Все проверки пройдены':''},"
                "base},()=>{});"
                "console.log(JSON.stringify([asked===1,res.delivered===true,"
                "synths[0].includes('Все проверки пройдены')]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"why-ready через side не подключён: {r}")

    # ── С11 — поведение: стоп-слово, opt-out, consent, reconcile, ротация ──────

    def test_c11_is_stop_word(self):
        body = (
            "const f=M.isStopWordCommand;"
            "console.log(JSON.stringify(["
            "f('стоп секретарь'),f('  Стоп Секретарь  '),f('стоп секретарь, пожалуйста'),"
            "f('стоп секретар'),f('секретарь стоп'),f('стоп'),f(''),"
            "f('надо стоп секретарь'),f(null),f(5)]))"
        )
        r = self._expect(body)
        self.assertEqual(
            r, [True, True, True, False, False, False, False, False, False, False],
            f"стоп-слово: точное совпадение в начале (case/whitespace-insensitive): {r}",
        )

    def test_c11_optout_write_read_remove(self):
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "const storage={};const dir=M.optOutDirFor(base);"
                "const w=await M.writeOptOut(base,'ses_a',"
                "{at:'2026-12-09T00:00:00Z',text:'стоп секретарь'},"
                "(k,v)=>{storage[k]=v});"
                "const fs=await import('node:fs');"
                "const file=M.optOutPathFor(base,'ses_a');"
                "const obj=JSON.parse(fs.readFileSync(file,'utf-8'));"
                "const on=await M.isOptOut('ses_a',async k=>storage[k]);"
                "const miss=await M.isOptOut('ses_z',async k=>storage[k]);"
                "const syncSet=M.isOptOutSync('ses_a');"
                "await M.removeOptOut(base,'ses_a',async k=>{delete storage[k]});"
                "console.log(JSON.stringify([w===file,file.startsWith(dir),"
                "obj.text==='стоп секретарь',on,miss===false,syncSet,"
                "fs.existsSync(file)===false,storage[M.optOutStorageKey('ses_a')]===undefined,"
                "M.isOptOutSync('ses_a')===false]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True] * 9, f"opt-out durable: {r}")

    def test_c11_prompt_guard_stopword_captures_reply(self):
        # Держатель окна отсутствует (win undefined) → guard обязан сработать ДО
        # раннего возврата handlePromptAdmission: durable-файл + зеркало + тег
        # (реплика не уходит модели как обычный ввод) + видимое подтверждение
        # оператору (prompt resume:false — канал C5 «видно оператору») + abort
        # живой серии.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";M.setDecisionBaseDir(base);"
                "M.markChainActive('ses_sw',Date.now());"
                "const storage={};const prompts=[];"
                "const ctx={storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}},"
                "session:{prompt:async a=>{prompts.push(a)}}};"
                "const logs=[];const log=(...p)=>logs.push(p.map(String).join(' '));"
                "const ev={sessionID:'ses_sw',prompt:{text:'стоп секретарь'},metadata:{}};"
                "const hit=await M.handlePromptAdmission(ev,log,{base,ctx});"
                "const fs=await import('node:fs');"
                "console.log(JSON.stringify([hit===true,"
                "ev.metadata.operator_dialog===M.OPD_TAG_STOPWORD,"
                "fs.existsSync(M.optOutPathFor(base,'ses_sw')),"
                "storage[M.optOutStorageKey('ses_sw')].text==='стоп секретарь',"
                "storage['operator_dialog:autocontinue-abort:ses_sw']!==undefined,"
                "prompts.length===1&&prompts[0].text.includes('Секретарь отключён для этой сессии'),"
                "prompts[0].text.includes('не передана модели'),"
                "prompts[0].resume===false,"
                "prompts[0].metadata.operator_dialog===M.OPD_TAG_CONSENT]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True] * 9, f"стоп-слово не перехвачено guard'ом: {r}")

    def test_c11_prompt_guard_otherwise_untouched(self):
        # Обычная реплика при живом окне: guard не трогает metadata, окно
        # резолвится (регрессия C5-поведения); без окна — ничего не происходит.
        body = (
            "let resolved=null;"
            "M.openAwaitWindow('ses_ok',{key:'k1',requestText:'rq',"
            "resolve:(t)=>{resolved=t}});"
            "const storage={};const logs=[];"
            "const ev={sessionID:'ses_ok',prompt:{text:'да, делай'},metadata:{}};"
            "const hit=await M.handlePromptAdmission(ev,()=>{},{base:'/nope',ctx:"
            "{storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}},"
            "session:{synthetic:async()=>{}}}});"
            "const ev2={sessionID:'ses_ok2',prompt:{text:'стоп секретар!'},metadata:{}};"
            "const hit2=await M.handlePromptAdmission(ev2,()=>{},{base:'/nope',ctx:"
            "{storage:{get:async()=>undefined,set:async()=>{}},session:{synthetic:async()=>{}}}});"
            "console.log(JSON.stringify([hit===false,resolved==='да, делай',"
            "ev.metadata.operator_dialog===M.OPD_TAG_ANSWER,"
            "hit2===false,ev2.metadata.operator_dialog===undefined,"
            "Object.keys(storage).length===0]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True, True, True, True], f"guard изменил чужую реплику: {r}")

    def test_c11_consent_once_per_session(self):
        body = (
            "M.resetConsentDisclosed();"
            "const a=M.consumeConsentDisclosed('s1');"
            "const b=M.consumeConsentDisclosed('s1');"
            "const c=M.consumeConsentDisclosed('s2');"
            "M.resetConsentDisclosed();"
            "console.log(JSON.stringify([a,b,c,M.consumeConsentDisclosed('s1')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, False, True, True], f"consent per-session: {r}")

    def test_c11_consent_visible_channel_prompt_resume_false(self):
        # Раскрытие D6 видно оператору: канал — prompt resume:false (тот же
        # проверенный канал C5), тег consent вырезается из model draft.
        body = (
            "let prompts=[];"
            "const ctx={session:{prompt:async a=>{prompts.push(a)}}};"
            "M.resetConsentDisclosed();"
            "await M.maybeDiscloseConsent(ctx,'s1',()=>{});"
            "await M.maybeDiscloseConsent(ctx,'s1',()=>{});"
            "await M.maybeDiscloseConsent(ctx,'s2',()=>{});"
            "const hidden=M.isModelHiddenMessage("
            "{metadata:{operator_dialog:M.OPD_TAG_CONSENT}});"
            "console.log(JSON.stringify([prompts.length===2,"
            "prompts[0].text.includes('[ПЛАГИН] Секретарь активен'),"
            "prompts[0].text.includes('стоп секретарь'),"
            "prompts[0].resume===false,"
            "prompts[0].metadata.operator_dialog===M.OPD_TAG_CONSENT,hidden]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True] * 6, f"consent-out раскрытие: {r}")

    def test_c11_consent_dispatched_on_branch(self):
        # Диспетчер: перед АВТОПРОДОЛЖЕНИЕМ раскрывается consent (даже когда
        # stub-автопродолжение отказало) — ровно одно раскрытие на сессию.
        body = (
            "let prompts=[];"
            "const ctx={session:{prompt:async a=>{prompts.push(a)},"
            "get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'х'}],finish:'stop'}]},"
            "storage:{get:async()=>undefined,set:async()=>{}}};"
            "M.resetConsentDisclosed();"
            "const seen=new Set();const logs=[];"
            "for(let i=0;i<2;i++){"
            "await M.processEvent(ctx,{type:'session.execution.succeeded',"
            "data:{sessionID:'s'+i}},seen,(...p)=>logs.push(p.map(String).join(' ')),{left:20},"
            "{judgeFn:async()=>'АВТОПРОДОЛЖЕНИЕ',"
            "classifyFn:async()=>({branch:'АВТОПРОДОЛЖЕНИЕ',rule:3,signals:{active_step:true}}),"
            "autocontinueFn:async()=>({continued:false,refusal:'chains-full'})});}"
            "console.log(JSON.stringify([prompts.length===2,"
            "prompts[0].text.includes('Секретарь активен')]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True], f"consent не раскрыт на ветвящейся итерации: {r}")

    def test_c11_log_rotation(self):
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "const fs=await import('node:fs');"
                "const path=M.logPathFor(base);"
                "fs.writeFileSync(path,'x'.repeat(100));"
                "const r1=M.rotateLogIfNeeded(base,()=>{},1000);"
                "const before=fs.readFileSync(path,'utf-8').length;"
                "const r2=M.rotateLogIfNeeded(base,()=>{},50);"
                "console.log(JSON.stringify([r1===false,before===100,"
                "r2===true,fs.existsSync(path)===false,"
                "fs.readFileSync(path+'.1','utf-8').length===100]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True, True, True], f"ротация лога: {r}")

    def test_c11_log_rotation_overflow_renames_old(self):
        # .1 уже занят (повторный boot до разбора оператором) — старый уводится
        # с суффиксом времени, новый бэкап не теряет данных молча.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const fs=await import('node:fs');"
                "const base=" + json.dumps(base) + ";"
                "const path=M.logPathFor(base);"
                "fs.writeFileSync(path,'new');"
                "fs.writeFileSync(path+'.1','old');"
                "const r=M.rotateLogIfNeeded(base,()=>{},1);"
                "const extras=fs.readdirSync(base).filter(f=>f.startsWith('plugin.log.2'));"
                "console.log(JSON.stringify([r===true,fs.readFileSync(path+'.1','utf-8')==='new',"
                "extras.length===1&&fs.readFileSync(base+'/'+extras[0],'utf-8')==='old']))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"переполнение .1 теряет старый лог: {r}")

    def test_c11_boot_reconcile_reports_named_stages(self):
        # Реестр: unfinished decision-trace → именованная reconcile-строка в
        # synthetic (resume:false); finished-записи не репортятся; опционально
        # снимается awaiting-маркер.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";M.setDecisionBaseDir(base);"
                "const fs=await import('node:fs');"
                "const dir=M.decisionsDirFor(base);fs.mkdirSync(dir,{recursive:true});"
                "fs.writeFileSync(dir+'/ses_live_turn.json',JSON.stringify("
                "{kind:'autocontinue',sessionID:'ses_live',sessionKey:'ses_live',"
                "sessionKind:'main',branch:'АВТОПРОДОЛЖЕНИЕ',stage:'branch-decision',finished:false,at:'t'}));"
                "fs.writeFileSync(dir+'/ses_done_turn.json',JSON.stringify("
                "{kind:'autocontinue',sessionID:'ses_done',sessionKey:'ses_done',"
                "sessionKind:'main',stage:'deliver/report',finished:true,at:'t'}));"
                "const synths=[];const storage={};const logs=[];"
                "const res=await M.runBootReconcile("
                "{storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v},remove:async k=>{delete storage[k]}},"
                "session:{synthetic:async a=>synths.push(a)}},"
                "(...p)=>logs.push(p.map(String).join(' ')),{base,"
                "clearAwaiting:async()=>{storage['cleared']=true}});"
                "console.log(JSON.stringify([res.found===1,res.handled===1,"
                "synths.length===1,synths[0].text.includes('[ПЛАГИН] RECONCILE'),"
                "synths[0].text.includes('branch-decision'),synths[0].text.includes('АВТОПРОДОЛЖЕНИЕ'),"
                "synths[0].text.includes('ses_live'),synths[0].resume===false,"
                "storage['cleared']===true]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True] * 9, f"boot-reconcile реестра: {r}")

    def test_c11_boot_reconcile_optout_midchain(self):
        # Opt-out mid-chain: в reconcile-строке — указание, что серия НЕ
        # возобновляется (D7).
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";M.setDecisionBaseDir(base);"
                "await M.writeOptOut(base,'ses_o',{at:'t',text:'стоп секретарь'},async()=>{});"
                "const fs=await import('node:fs');"
                "const dir=M.decisionsDirFor(base);fs.mkdirSync(dir,{recursive:true});"
                "fs.writeFileSync(dir+'/ses_o_turn.json',JSON.stringify("
                "{kind:'autocontinue',sessionID:'ses_o',sessionKey:'ses_o',sessionKind:'main',"
                "branch:'АВТОПРОДОЛЖЕНИЕ',stage:'deliver/report',finished:false,at:'t'}));"
                "const synths=[];"
                "const res=await M.runBootReconcile("
                "{storage:{get:async()=>undefined,set:async()=>{},remove:async()=>{}},"
                "session:{synthetic:async a=>synths.push(a)}},()=>{},{base});"
                "console.log(JSON.stringify([res.found===1,synths.length===1,"
                "synths[0].text.includes('opt-out'),synths[0].text.includes('не возобновляется')]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True, True], f"opt-out mid-chain в reconcile потерян: {r}")

    def test_a4_requeue_helpers(self):
        # A4 (v2.1): хелперы реестра pending-cycles — запись/чтение/удаление.
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "const fs=await import('node:fs');"
                "const ok=M.requeueCycle(base,{sessionID:'ses_r',key:'ses_r:t:1',finalText:'текст'});"
                "const cycles=M.readPendingCycles(base);"
                "const obj=cycles.length===1?cycles[0].obj:null;"
                "const drop=M.dropRequeue(base,'ses_r:t:1');"
                "const after=M.readPendingCycles(base);"
                "console.log(JSON.stringify([ok,cycles.length,"
                "obj&&obj.mainId==='ses_r'&&obj.key==='ses_r:t:1'&&obj.finalText==='текст',"
                "obj&&obj.status==='pending',drop,after.length]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, 1, True, True, True, 0], f"хелперы pending-cycles некорректны: {r}")

    def test_a4_requeue_cycle_handler_writes_registry(self):
        # A4: cycleHandler на занятом lock-е оставляет цикл в реестре
        # (не молчаливая потеря); на свободном lock-е цикл проходит и реестр
        # очищается. Проверяем занятый lock (детерминированно).
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";"
                "const fs=await import('node:fs');"
                "const {join}=await import('node:path');"
                # занимаем boot-lock (как чужой boot-экземпляр)
                "const lockDir=join(base,'lock');fs.mkdirSync(lockDir,{recursive:true});"
                "fs.writeFileSync(join(lockDir,'started'),String(Date.now()));"
                "let handled=0;M.setCycleHandler(async()=>{handled++});"
                "const log=()=>{};"
                "const h=M.makeCycleHandler({storage:{get:async()=>undefined,set:async()=>{},remove:async()=>{}}},base,log);"
                "await h({sessionID:'ses_r',key:'ses_r:t:1',finalText:'текст'});"
                "const cycles=M.readPendingCycles(base);"
                "console.log(JSON.stringify([handled===0,cycles.length===1,"
                "cycles[0].obj&&cycles[0].obj.mainId==='ses_r']))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"занятой lock не сохранил цикл в реестре: {r}")

    def test_a4_boot_sweep_replans_pending_cycles(self):
        # A4: boot-sweep в runBootReconcile перечитывает реестр pending-cycles
        # и перепланирует каждый цикл через cycleHandler (детектор жив).
        with tempfile.TemporaryDirectory() as base:
            body = (
                "const base=" + json.dumps(base) + ";M.setDecisionBaseDir(base);"
                "const fs=await import('node:fs');"
                "M.requeueCycle(base,{sessionID:'ses_s',key:'ses_s:t:1',finalText:'текст'});"
                "const replanned=[];M.setCycleHandler(async(info)=>{replanned.push(info.sessionID)});"
                "const storage={};"
                "const res=await M.runBootReconcile("
                "{storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v},remove:async k=>{delete storage[k]}},"
                "session:{synthetic:async()=>{}}},()=>{},{base});"
                "const left=M.readPendingCycles(base);"
                "console.log(JSON.stringify([replanned.length===1,replanned[0]==='ses_s',left.length===0]))"
            )
            r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"boot-sweep не перепланировал цикл: {r}")

    def test_c11_build_classify_facts_stop_word(self):
        # facts.stop_word читает isOptOutSync (prompt-admission guard выставил
        # флаг на стоп-слово) → ядро даст ДИАЛОГ (правило 2).
        body = (
            "M.setOptOutSyncFlag('ses_f',true);"
            "const f=await M.buildClassifyFacts({sessionID:'ses_f',finalText:'х'});"
            "M.setOptOutSyncFlag('ses_f',false);"
            "const g=await M.buildClassifyFacts({sessionID:'ses_f',finalText:'х'});"
            "console.log(JSON.stringify([f.stop_word===true,g.stop_word===false]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True], f"facts.stop_word не читает opt-out-флаг: {r}")

    def test_c11_build_classify_facts_stop_word_storage_mirror(self):
        # Пилот С12 live-находка 4: два экземпляра плагина = два независимых
        # in-memory Set. Один захватил стоп-слово (writeOptOut → storage-зеркало),
        # второй читает facts.stop_word. Без ctx (in-memory) — false.
        # С ctx (storage-зеркало) — true, даже если Set пуст.
        body = (
            "M.setOptOutSyncFlag('ses_g',false);"
            "const fakeStorage={'operator_dialog:opt-out:ses_g':{at:'2026-01-01',text:'стоп секретарь'}};"
            "const ctx_g={storage:{get:async k=>fakeStorage[k]}};"
            "const f=await M.buildClassifyFacts({ctx:ctx_g,sessionID:'ses_g',finalText:'х'});"
            "const g=await M.buildClassifyFacts({sessionID:'ses_g',finalText:'х'});"
            "console.log(JSON.stringify([f.stop_word===true,g.stop_word===false]))"
        )
        r = self._expect(body)
        # f.stop_word===true → opt-out через storage-зеркало (ctx).
        # g.stop_word===false → opt-out НЕ через in-memory Set (без ctx).
        self.assertEqual(r, [True, True],
            f"facts.stop_word не читает storage-зеркало при пустом Set: {r}")

    def test_c11_reconcile_clears_step_windows(self):
        # Типизированный реестр закрывает хвост С9: in-memory step-окна/цепочки
        # сбрасываются до чтения реестра (иначе hasChainActive врёт после boot).
        body = (
            "M.noteStepStarted('s1','m1');M.markChainActive('s1',Date.now());"
            "M.resetChainTracking();"
            "console.log(JSON.stringify([M.hasActiveStep('s1')===false,"
            "M.hasChainActive('s1')===false,M.activeChainCount()===0]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, True, True], f"step-окна не сбрасываются на boot: {r}")


if __name__ == "__main__":
    unittest.main()
