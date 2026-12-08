#!/usr/bin/env python3
"""Core functions for the operator-dialog plugin.

Pure-Python helpers for parsing operator-request markers, building
result blocks, formatting gate-status lines, and durable JSON persistence.
No network, no external tools, no OpenCode imports — called as a library by
the A3 dialog plugin.

Public API (7 names):

* OPERATOR_REQUEST_MARKER — literal marker constant
* parse_marker(final_text) -> bool
* build_result_block(question, findings, decision, source, operator_answer) -> str
* gate_status_line(verdict, reasons=None) -> str
* durable_response_path(responses_dir, response_id) -> str
* write_durable_response(responses_dir, response_id, payload) -> str
* read_durable_response(path) -> dict
"""

import json
import os
import re

# ── Public constants ────────────────────────────────────────────────

OPERATOR_REQUEST_MARKER = "[OP-GATE] требуется действие оператора"

#: Compiled regex for response-id validation.
_RESPONSE_ID_RE = re.compile(r"^[A-Za-z0-9._\-]+$")


# ── p1 — parse_marker ───────────────────────────────────────────────

def parse_marker(final_text):
    """Return True iff *final_text* contains an operator-request marker
    on its own line.

    After splitting *final_text* on newlines and stripping each line
    (leading+trailing whitespace), ``True`` is returned when at least one
    stripped line **equals** ``OPERATOR_REQUEST_MARKER`` *or* starts with
    the prefix ``"[OP-GATE]"``.

    Returns
    -------
    bool
        ``True`` when a standalone marker line is found.

    Raises
    ------
    TypeError
        If *final_text* is not a ``str``.
    """
    if not isinstance(final_text, str):
        raise TypeError("final_text must be str")

    for line in final_text.splitlines():
        stripped = line.strip()
        if stripped == OPERATOR_REQUEST_MARKER:
            return True
        if stripped.startswith("[OP-GATE]"):
            return True
    return False


# ── p2 — build_result_block ─────────────────────────────────────────

def _coerce(value):
    """Return the value's ``str`` representation unless it is falsy
    (empty string or whitespace-only), in which case return ``"\u2014"``
    (EM-dash).  Used for non-operator-answer fields only.
    """
    s = str(value)
    if not s.strip():
        return "\u2014"
    return s


def build_result_block(question, findings, decision, source, operator_answer):
    """Build the canonical result-block string delivered back to the
    main session.

    Parameters
    ----------
    question : str
        Question asked by the operator.
    findings : str
        Investigation results.
    decision : str
        Recommendation / decision text.
    source : str
        Source identifier (e.g. session ID).
    operator_answer : str
        Verbatim operator reply — preserved byte-for-byte.

    Returns
    -------
    str
        The formatted block.

    Raises
    ------
    TypeError
        If any argument is not a ``str``.
    """
    for field_name, value in (
        ("question", question),
        ("findings", findings),
        ("decision", decision),
        ("source", source),
        ("operator_answer", operator_answer),
    ):
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be str, got {type(value).__name__}")

    # Fields that collapse to dash when empty/whitespace-only
    q = _coerce(question)
    f = _coerce(findings)
    d = _coerce(decision)
    s = _coerce(source)
    a = operator_answer  # verbatim — no stripping

    return (
        f"[ПЛАГИН] Результат уточнения\n"
        f"Вопрос: {q}\n"
        f"Выяснено: {f}\n"
        f"Решение: {d}\n"
        f"Источник: {s}\n"
        f"Ответ оператора (дословно):\n"
        f"{a}"
    )


# ── p3 — gate_status_line ───────────────────────────────────────────

def gate_status_line(verdict, reasons=None):
    """Produce the human-readable gate status line.

    Parameters
    ----------
    verdict : str
        One of ``"PASS"``, ``"FAIL"``, ``"NOT_RUN"``.
    reasons : list[str | dict] | None
        List of reason strings (each str or dict-with-``detail`` key)
        for FAIL verdicts.

    Returns
    -------
    str
        Formatted status line.

    Raises
    ------
    ValueError
        If *verdict* is not one of the three recognised values.
    TypeError
        If *reasons* is provided but is neither ``None`` nor a ``list``.
    """

    # Validate reasons type regardless of verdict (must be list or None)
    if reasons is not None and not isinstance(reasons, list):
        raise TypeError("reasons must be a list or None")

    if verdict == "PASS":
        return "Статус гейта: PASS"
    if verdict == "NOT_RUN":
        return "Статус гейта: НЕ ВЫПОЛЯЛСЯ"
    if verdict != "FAIL":
        raise ValueError(f"Unknown verdict: {verdict!r}")

    if reasons is None or len(reasons) == 0:
        return "Статус гейта: FAIL: (причины не указаны)"

    parts = []
    for r in reasons:
        if isinstance(r, dict):
            parts.append(r["detail"])
        else:
            parts.append(str(r))

    return "Статус гейта: FAIL: " + "; ".join(parts)


def durable_response_path(responses_dir, response_id):
    """Return the filesystem path for a durable JSON response file.

    Validates *response_id* against ``^[A-Za-z0-9._-]+$`` to prevent
    path traversal attacks; raises ``ValueError`` otherwise.

    Parameters
    ----------
    responses_dir : str
        Target directory for response files.
    response_id : str
        Unique response identifier.

    Returns
    -------
    str
        Full path ending in ``.json``.

    Raises
    ------
    ValueError
        If *response_id* fails validation.
    """
    if not response_id or not _RESPONSE_ID_RE.match(response_id):
        raise ValueError(
            f"Invalid response_id: {response_id!r} — "
            "must match ^[A-Za-z0-9._-]+$"
        )
    return os.path.join(responses_dir, response_id + ".json")


def write_durable_response(responses_dir, response_id, payload):
    """Atomically write *payload* as JSON to the durable response path.

    Uses the temp-fsync-replace pattern: writes to a temporary file
    ``<path>.tmp-<pid>``, flushes, fsyncs, then replaces the target
    path via ``os.replace``.  Creates *responses_dir* if absent.

    Parameters
    ----------
    responses_dir : str
        Directory (created if missing).
    response_id : str
        Response identifier (validated).
    payload : dict
        Serializable payload dictionary.

    Returns
    -------
    str
        The actual path where the data was written.

    Raises
    ------
    ValueError
        If *response_id* is invalid.
    """
    path = durable_response_path(responses_dir, response_id)
    os.makedirs(responses_dir, exist_ok=True)

    tmp_path = path + f".tmp-{os.getpid()}"
    content = json.dumps(payload, ensure_ascii=False)
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, content.encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)

    os.replace(tmp_path, path)
    return path


def read_durable_response(path):
    """Read and parse a durable JSON response file.

    Parameters
    ----------
    path : str
        Full path to the ``.json`` file.

    Returns
    -------
    dict
        Parsed JSON object.

    Raises
    ------
    FileNotFoundError
        If the file does not exist.
    json.JSONDecodeError
        If the file contains malformed JSON.
    ValueError
        If the JSON root is not an object (list, scalar, etc.).
    """
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    if not isinstance(data, dict):
        raise ValueError(
            f"JSON root is not an object: {type(data).__name__}"
        )
    return data
