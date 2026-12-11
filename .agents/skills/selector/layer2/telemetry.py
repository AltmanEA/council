"""Telemetry registry for Selector Layer 2 (action item A2).

Tracks the distinct files opened for reading during a single ``run_query``
call.  The harness is single-threaded: ``run_query`` opens the register at
entry (``begin``) and closes it at exit (``end``), so counters never leak
across calls.

Public API:
    begin() -> None
    record(path) -> None
    end() -> int
    counters(output, audits_written, verified) -> dict
"""

import json
import os

_FILES: set[str] | None = None
"""Множество абсолютных путей, открытых для чтения в текущем вызове."""


def begin() -> None:
    """Открыть регистр чтений для текущего вызова."""
    global _FILES
    _FILES = set()


def record(path: str) -> None:
    """Зафиксировать успешное чтение файла (учитывается один раз на путь)."""
    if _FILES is not None:
        _FILES.add(os.path.abspath(path))


def end() -> int:
    """Закрыть регистр и вернуть число различных прочитанных файлов."""
    global _FILES
    count = len(_FILES) if _FILES is not None else 0
    _FILES = None
    return count


def files_read() -> int:
    """Число различных прочитанных файлов в открытом currently регистре."""
    return len(_FILES) if _FILES is not None else 0


def estimate_tokens(obj: object) -> int:
    """Детерминированная оценка объёма вывода в токенах (~4 символа/токен)."""
    return len(json.dumps(obj, ensure_ascii=False, sort_keys=True)) // 4


def counters(output: dict, audits_written: int, verified: bool) -> dict:
    """Сформировать четыре телеметрия-счётчика для audit-записи (A2).

    Args:
        output: собранный выход вызова — источник оценки tokens_used.
        audits_written: 1, если markdown-аудит был записан на этот вызов.
        verified: True, когда SHA-256 манифеста вычислен и манифест разобран.

    Returns:
        dict с ключами tokens_used, files_read, audits_written,
        manifest_sha256_verified (типы int/int/int/bool).
    """
    return {
        "tokens_used": estimate_tokens(output),
        "files_read": files_read(),
        "audits_written": int(audits_written),
        "manifest_sha256_verified": bool(verified),
    }
