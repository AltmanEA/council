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

    def test_agents_md_directive_sync(self):
        # Двусторонний контракт (architecture C2): AGENTS.md директива обязана
        # содержать буквальный маркер, совпадающий с python OPERATOR_REQUEST_MARKER.
        # AGENTS.md — exempt-файл (§1.9/§1.10), вне правила единственного писателя.
        agents_path = os.path.join(REPO, "AGENTS.md")
        if not os.path.isfile(agents_path):
            self.skipTest("AGENTS.md не найден")
        with open(agents_path, encoding="utf-8") as fh:
            agents = fh.read()
        py = re.search(r'OPERATOR_REQUEST_MARKER\s*=\s*"([^"]+)"', self.core)
        self.assertIsNotNone(py)
        literal = py.group(1)
        self.assertIn(literal, agents, "AGENTS.md директива не содержит буквальный маркер")
        # Директива обязана ссылаться на плагин и называть событие-кандидат.
        self.assertIn("operator_dialog", agents)
        self.assertIn("session.execution.succeeded", agents)


class TestPluginBehavior(unittest.TestCase):
    """Чистые хелперы TS прогоняются в node и ведут себя по контракту."""

    @classmethod
    def setUpClass(cls):
        cls.node = shutil.which("node")
        if not cls.node:
            raise unittest.SkipTest("node недоступен")
        if not os.path.isfile(TS_PATH):
            raise unittest.SkipTest(f"плагин не найден: {TS_PATH}")

    def _run(self, body):
        """Прогонит `body` (JS-код) с импортированными хелперами, вернёт stdout.

        index.ts импортирует `@opencode/plugin` (резоолвится только в рантайме
        opencode) — подменяем импорт локальным стабом, как в прогонах-зондах.
        """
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
            )
            if proc.returncode != 0:
                self.fail(
                    f"node harness упал (rc={proc.returncode}):\n"
                    f"STDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"
                )
            return proc.stdout

    def _expect(self, body):
        out = self._run(body)
        try:
            return json.loads(out.strip().splitlines()[-1])
        except Exception:
            self.fail(f"последняя строка не JSON: {out!r}")

    def test_base_dir_uses_opencode_opname(self):
        r = self._expect('console.log(JSON.stringify(M.baseDir()))')
        self.assertTrue(r.endswith(os.sep + "opencode-operator-dialog"))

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
        storage-маркеры, снимает lock, НЕ выпрыгивает при падении storage."""
        with tempfile.TemporaryDirectory() as base:
            body = (
                f"const b={json.dumps(base)};"
                # перехватываем baseDir() -> base, чтобы артефакты попали в песочницу
                "const {mkdirSync,existsSync,readFileSync}=await import('node:fs');"
                "const {join}=await import('node:path');"
                # патчим os.tmpdir через подмену baseDir невозможно (export const fn);
                # вместо этого проверяем реальный base и очищаем его заранее.
                "const M2=M;"
                "const real=M2.baseDir();"
                "const {rmSync}=await import('node:fs');"
                "try{rmSync(real,{recursive:true,force:true})}catch{}"
                "let storage={};const ctx={location:{directory:'/x'},"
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
            r = self._expect(body)
            self.assertEqual(
                r, [True, True, True, True, True, True],
                f"boot-артефакты некорректны: {r}",
            )

    def test_boot_setup_failopen_on_storage_throw(self):
        """storage бросает исключение → setup НЕ выпрыгивает (fail-open, OP-3)."""
        body = (
            "const ctx={location:{directory:'/x'},"
            "storage:{get:async()=>{throw new Error('boom')},set:async()=>{throw new Error('boom')}}};"
            "let threw=false;"
            "try{await M.default.setup(ctx)}catch(e){threw=true}"
            "console.log(JSON.stringify([threw]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False], "setup выпрыгнул при ошибке storage — нарушен fail-open")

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
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_1'}},seen,log);"
            "console.log(JSON.stringify([r,calls,storage['operator_dialog:cycle']]))"
        )
        r = self._expect(body)
        self.assertEqual(r[0], True, "детект не подтверждён")
        self.assertEqual(r[1], ["ses_1:true"], "handler не вызван с финальным текстом")
        self.assertEqual(r[2], 1, "счётчик циклов не инкрементирован")

    def test_process_event_no_marker_no_trigger(self):
        body = (
            "let called=false;M.setCycleHandler(async()=>{called=true});"
            "const ctx={"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'обычный ответ без маркера'}],finish:'stop'}]},"
            "storage:{get:async()=>0,set:async()=>{}}};"
            "const seen=new Set();const log=()=>{};"
            "const r=await M.processEvent(ctx,"
            "{type:'session.execution.succeeded',data:{sessionID:'ses_1'}},seen,log);"
            "console.log(JSON.stringify([r,called]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [False, False])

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
            "const ev=()=>({type:'session.execution.succeeded',data:{sessionID:'s',turnID:'t1'}});"
            "const a=await M.processEvent(ctx,ev(),seen,log);"
            "const b=await M.processEvent(ctx,ev(),seen,log);"
            "console.log(JSON.stringify([a,b,calls]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [True, False, 1], f"дедуп не сработал: {r}")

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
        # цикл открыт, т.е. cycle-счётчик вырос).
        body = (
            "let handled=0;M.setCycleHandler(async()=>{handled++});"
            "const evs=[{type:'session.execution.succeeded',data:{sessionID:'s'}},{type:'x'}];"
            "const storage={};const ctx={"
            "event:{subscribe:async function*({signal}){for(const e of evs){yield e}}},"
            "session:{get:async()=>({title:'main'}),"
            "context:async()=>[{role:'assistant',content:[{type:'text',text:'[OP-GATE] go'}],finish:'stop'}]},"
            "storage:{get:async k=>storage[k],set:async(k,v)=>{storage[k]=v}}};"
            "const log=()=>{};"
            "const d=M.startDetector(ctx,log);"
            # ждём завершения loop
            "await d.done;"
            "console.log(JSON.stringify([handled,storage['operator_dialog:cycle']]))"
        )
        r = self._expect(body)
        self.assertEqual(r, [1, 1], f"start-detector не обработал кандидата: {r}")


if __name__ == "__main__":
    unittest.main()
