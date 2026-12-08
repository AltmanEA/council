import { Plugin } from "@opencode/plugin"
import { appendFileSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync, existsSync, statSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

// operator_dialog — плагин операторского диалога (В2, архитектура
// sessions/sess-v3-opplugin-council/architecture.md, консенсус
// sess-v3-opplugin-council D1–D4). С2 = TS-КАРКАС: загрузка, tmpdir-лог,
// state на ctx.storage, lock-файл и replay необработанных durable-артефактов
// на boot. Детектор (С3), цикл формирования (С4) и доставка form (С5)
// наращиваются поверх этого каркаса отдельными ступенями.
//
// Границы (D1): служебный файл вне правила единственного писателя; предикаты
// гейта НЕ дублируются — они в tools/question_gate.py (вызов подпроцессом в
// С4). Ядро контракта (разбор маркера, сборка блока результата, атомарная
// запись/чтение durable-артефакта) — tools/operator_dialog_core.py; TS-слой
// тонкий и переиспользует ЕГО соглашение об артефактах (имя response_id,
// атомарная запись temp+replace, корень-объект JSON) — константы синхронизованы
// и закреплены tests/test_operator_dialog_plugin_conventions.py (§1.7
// prose-contract sync).
//
// Fail-open (OP-3, never-gating): любая внутренняя ошибка плагина логируется и
// НЕ выпрыгивает за setup — плагин никогда не блокирует агента.

// ── Согласованные с tools/operator_dialog_core.py константы (не менять врозь) ──
const TMP_ROOT_NAME = "opencode-operator-dialog" // tmpdir/opencode-operator-dialog
const RESPONSES_SUBDIR = "responses"
const LOG_FILE = "plugin.log"
const LOCK_DIR = "lock"
const LOCK_HEARTBEAT = "started"
// Идентичен Python _RESPONSE_ID_RE = ^[A-Za-z0-9._-]+$
const RESPONSE_ID_RE = /^[A-Za-z0-9._-]+$/
// Lock старше этого возраста считается зависшим и перехватывается (единицы — мс).
const STALE_LOCK_MS = 120_000

// ── Чистые хелперы (экспортированы для оркестраторских контракт-проверок) ─────

export function baseDir(): string {
  return join(tmpdir(), TMP_ROOT_NAME)
}

export function responsesDirFor(base: string): string {
  return join(base, RESPONSES_SUBDIR)
}

export function logPathFor(base: string): string {
  return join(base, LOG_FILE)
}

export function lockPathFor(base: string): string {
  return join(base, LOCK_DIR)
}

// Файл durable-артефакта ответа: `<id>.json`, НЕ временный temp Python-записи
// (`<id>.json.tmp-<pid>` отсекается — он не оканчивается на .json, но фильтр
// по `.tmp-` держим явно на случай иных промежуточных имён).
export function isResponseArtifactFile(name: string): boolean {
  return name.endsWith(".json") && !name.includes(".tmp-")
}

// Валидация response_id — зеркало Python durable_response_path.
export function isValidResponseId(id: string): boolean {
  return typeof id === "string" && RESPONSE_ID_RE.test(id)
}

export type ParseResult =
  | { ok: true; obj: Record<string, unknown> }
  | { ok: false; error: string }

// Парсит текст артефакта, требуя корень-объект — зеркало read_durable_response
// (FileNotFoundError/JSONDecodeError/не-объект → ok:false с причиной).
export function parseArtifact(text: string): ParseResult {
  let data: unknown
  try {
    data = JSON.parse(text)
  } catch (e) {
    return { ok: false, error: `JSONDecodeError: ${String(e)}` }
  }
  if (data === null || typeof data !== "object" || Array.isArray(data)) {
    return { ok: false, error: `JSON root is not an object: ${Array.isArray(data) ? "array" : typeof data}` }
  }
  return { ok: true, obj: data as Record<string, unknown> }
}

// Артефакт ждёт доставки в основную сессию, пока явно не помечен доставленным.
// Convention (С5 пишет delivered:true после успешного возврата).
export function isPendingArtifact(obj: Record<string, unknown>): boolean {
  return obj["delivered"] !== true
}

// Сканирует responses-каталог base и возвращает необработанные артефакты
// (файл + id + разобранный объект). Повреждённые файлы пропускаются с причиной
// в поле error (не роняют replay). Ничего не создаёт.
export type PendingArtifact = { file: string; id: string; obj?: Record<string, unknown>; error?: string }

export function readPendingArtifacts(base: string): PendingArtifact[] {
  const dir = responsesDirFor(base)
  if (!existsSync(dir)) return []
  const out: PendingArtifact[] = []
  let names: string[]
  try {
    names = readdirSync(dir)
  } catch {
    return []
  }
  for (const name of names) {
    if (!isResponseArtifactFile(name)) continue
    const id = name.slice(0, -".json".length)
    const full = join(dir, name)
    let text: string
    try {
      text = readFileSync(full, "utf-8")
    } catch (e) {
      out.push({ file: full, id, error: `read: ${String(e)}` })
      continue
    }
    const parsed = parseArtifact(text)
    if (!parsed.ok) {
      out.push({ file: full, id, error: parsed.error })
      continue
    }
    if (!isPendingArtifact(parsed.obj)) continue
    out.push({ file: full, id, obj: parsed.obj })
  }
  return out
}

// ── Lock-файл: serialize гонок обращения (D4). Атомарность через mkdir. ───────

export type LockToken = { acquired: boolean; path: string; reason?: string }

// Пытается взять lock. Занят свежим владельцем → acquired:false. Зависший
// (heartbeat старше STALE_LOCK_MS) → перехват. mkdir атомарен (EEXIST).
export function tryAcquireLock(base: string): LockToken {
  const path = lockPathFor(base)
  const attempt = (): LockToken => {
    try {
      mkdirSync(path, { recursive: false })
      const hb = join(path, LOCK_HEARTBEAT)
      writeFileSync(hb, String(Date.now()), "utf-8")
      return { acquired: true, path }
    } catch (e) {
      return { acquired: false, path, reason: String(e) }
    }
  }
  let r = attempt()
  if (r.acquired) return r
  // Перехват зависшего lock.
  const hb = join(path, LOCK_HEARTBEAT)
  try {
    if (existsSync(hb)) {
      const age = Date.now() - Number(readFileSync(hb, "utf-8"))
      if (Number.isFinite(age) && age > STALE_LOCK_MS) {
        rmSync(path, { recursive: true, force: true })
        r = attempt()
      }
    }
  } catch {
    /* fail-open: не смогли оценить возраст — оставляем как занято */
  }
  return r
}

export function releaseLock(base: string): void {
  try {
    rmSync(lockPathFor(base), { recursive: true, force: true })
  } catch {
    /* fail-open */
  }
}

// ── Лог (console.log плагина не достигает opencode.log — факт зондов) ─────────

function makeLogger(base: string) {
  let ready = false
  const line = (...parts: unknown[]): void => {
    const text = `${new Date().toISOString()} ${parts
      .map((p) => (typeof p === "string" ? p : safeJson(p)))
      .join(" ")}`
    console.log("[operator_dialog]", text)
    try {
      if (!ready) {
        mkdirSync(base, { recursive: true })
        ready = true
      }
      appendFileSync(logPathFor(base), `[operator_dialog] ${text}\n`)
    } catch {
      /* fail-open: лог не должен ронять плагин */
    }
  }
  return line
}

function safeJson(v: unknown): string {
  try {
    return JSON.stringify(v)
  } catch {
    return String(v)
  }
}

// ── Boot-replay: необработанные durable-артефакты (крах между «оператор
//    ответил» и доставкой в основную сессию). С5 подключит фактическую доставку;
//    С2 фиксирует находку и помечает обработанные. ─────────────────────────────

export function replayPendingArtifacts(base: string, log: (...p: unknown[]) => void): number {
  const pending = readPendingArtifacts(base)
  for (const p of pending) {
    if (p.error) {
      log("replay-skip", p.id, p.error)
      continue
    }
    // TODO(С5): доставить p.obj в основную сессию (prompt «Результат уточнения»),
    // затем поставить delivered:true через Python-ядро. С2 только находит.
    log("replay-pending", p.id, safeJson(p.obj))
  }
  return pending.length
}

// ── Инициализация state на ctx.storage (idempotent, прецедент W-D5) ───────────

export async function ensureState(ctx: any, log: (...p: unknown[]) => void): Promise<void> {
  // Ключ-маркер загрузки плагина + счётчик циклов обращения (ведёт С4).
  try {
    const marker = await ctx.storage.get("operator_dialog:booted")
    if (!marker) {
      await ctx.storage.set("operator_dialog:booted", { at: new Date().toISOString() })
      log("state — маркер загрузки создан")
    } else {
      log("state — маркер загрузки уже есть:", safeJson(marker))
    }
  } catch (e) {
    log("state-ошибка (fail-open):", String(e))
  }
  try {
    const counter = await ctx.storage.get("operator_dialog:cycle")
    if (counter === undefined || counter === null) {
      await ctx.storage.set("operator_dialog:cycle", 0)
    }
  } catch (e) {
    log("state-cycle-ошибка (fail-open):", String(e))
  }
}

// ── Точка входа плагина ───────────────────────────────────────────────────────

export default Plugin.define({
  id: "operator-dialog",
  async setup(ctx: any) {
    const base = baseDir()
    const log = makeLogger(base)
    try {
      mkdirSync(responsesDirFor(base), { recursive: true })
      log("boot", "pid=", process.pid, "base=", base)

      const lock = tryAcquireLock(base)
      if (!lock.acquired) {
        // Другой экземпляр держит lock — replay пропускаем (он его же сделает).
        log("boot — lock занят, пропускаю replay:", lock.reason)
        return
      }
      try {
        await ensureState(ctx, log)
        const n = replayPendingArtifacts(base, log)
        log("boot — replay завершён, необработанных артефактов:", n)
      } finally {
        releaseLock(base)
      }
    } catch (e) {
      // Fail-open: никогда не блокируем загрузку/агента.
      log("boot FATAL (fail-open):", String((e as any)?.stack ?? e))
    }
  },
})
