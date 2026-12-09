#!/usr/bin/env python3
"""Core functions for the operator-dialog plugin.

Pure-Python helpers for parsing operator-request markers, building
result blocks, formatting gate-status lines, durable JSON persistence,
and classifying a finished model turn into one secretary branch.
No network, no external tools, no OpenCode imports — called as a library by
the A3 dialog plugin.

Public API (17 names):

* OPERATOR_REQUEST_MARKER — literal marker constant
* parse_marker(final_text) -> bool
* build_result_block(question, findings, decision, source, operator_answer) -> str
* gate_status_line(verdict, reasons=None) -> str
* durable_response_path(responses_dir, response_id) -> str
* write_durable_response(responses_dir, response_id, payload) -> str
* read_durable_response(path) -> dict
* BRANCH_DIALOG / BRANCH_AUTOCONTINUE / BRANCH_COMPLETION — outcome branches
* RULE_REQUEST_TO_OPERATOR..RULE_FALLBACK — canonical rule numbers 1..6
* classify_stop(facts) -> {"branch", "rule", "signals"} — total outcome table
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


# ── С7 — total outcome classifier (operator-dialog v2 secretary) ─────

#: Branch constants (exact RU strings of the canonical outcome table).
BRANCH_DIALOG = "ДИАЛОГ"
BRANCH_AUTOCONTINUE = "АВТОПРОДОЛЖЕНИЕ"
BRANCH_COMPLETION = "ЗАВЕРШЕНИЕ"

#: Rule numbers (int), for trace/diagnostics.
RULE_REQUEST_TO_OPERATOR = 1
RULE_AWAITING_OR_STOPWORD = 2
RULE_LIVE_WORK = 3
RULE_CAP_EXHAUSTED = 4
RULE_CONFIRMED_COMPLETION = 5
RULE_FALLBACK = 6

#: Integer-typed fact fields (bool NOT accepted; integral floats ok; >= 0).
_CLASSIFY_INT_FIELDS = (
    "pending_permissions",
    "unfinished_tools",
    "autocontinue_count",
    "autocontinue_cap",
    "elapsed_ms",
    "budget_ms",
)

#: Strictly boolean fact fields.
_CLASSIFY_BOOL_FIELDS = ("awaiting", "stop_word", "active_step")


def _validate_classify_int_field(field, value):
    """Raise ``ValueError`` unless *value* is a non-negative int or an
    integral float. ``bool`` is explicitly rejected."""
    if isinstance(value, bool):
        raise ValueError(f"{field} must be int, got bool")
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f"{field} must be >= 0, got {value!r}")
        return
    if isinstance(value, float) and value.is_integer() and value >= 0:
        return
    raise ValueError(
        f"{field} must be a non-negative int (integral float allowed), "
        f"got {value!r}"
    )


def classify_stop(facts):
    """Classify the observable facts of a finished model turn into exactly
    one branch of ``{ДИАЛОГ, АВТОПРОДОЛЖЕНИЕ, ЗАВЕРШЕНИЕ}``.

    Pure signal-to-branch map: rules are evaluated in STRICT literal order
    1→2→3→4→5→6 and the FIRST match wins (rule 6 is a guaranteed fallback).
    Note the deliberate precedence between rules 3 and 4: live-work signals
    are checked BEFORE cap exhaustion, so live work + exhausted cap yields
    АВТОПРОДОЛЖЕНИЕ (rule 3); the policy enforcement (cap re-check under
    lock before sending the continue prompt) belongs to the TS caller, not
    to this pure function.

    Anti-injection consequences of the ordering: a judge verdict of
    ``"АВТОПРОДОЛЖЕНИЕ"`` never selects АВТОПРОДОЛЖЕНИЕ by itself (only
    rule 3's observable live-work fields do, else rule 6 ДИАЛОГ); and
    ``"ЗАВЕРШЕНИЕ"`` alone never selects ЗАВЕРШЕНИЕ (rule 5 requires
    corroboration by ``finish_reason == "stop"``, and rule 4 is checked
    first).

    Parameters
    ----------
    facts : dict
        Mapping of optional fact keys (see target task §Accepted facts
        keys); missing keys use neutral defaults.

    Returns
    -------
    dict
        ``{"branch": str, "rule": int 1..6, "signals": dict}``.

    Raises
    ------
    TypeError
        If *facts* is not a dict.
    ValueError
        If any present field has an invalid type or value (negative or
        non-integral ints; non-bool values in strict-bool fields). All
        provided fields are validated UP FRONT, before any rule runs.
    """
    if not isinstance(facts, dict):
        raise TypeError("facts must be dict")

    # Validate all provided fields up front (before any rule logic).
    for field in _CLASSIFY_INT_FIELDS:
        if field in facts:
            _validate_classify_int_field(field, facts[field])
    for field in _CLASSIFY_BOOL_FIELDS:
        if field in facts and not isinstance(facts[field], bool):
            raise ValueError(
                f"{field} must be bool, got {type(facts[field]).__name__}"
            )
    # judge_verdict / finish_reason: any type allowed, never validated.

    # Read with defaults.
    judge_verdict = facts.get("judge_verdict")
    awaiting = facts.get("awaiting", False)
    stop_word = facts.get("stop_word", False)
    pending_permissions = facts.get("pending_permissions", 0)
    unfinished_tools = facts.get("unfinished_tools", 0)
    active_step = facts.get("active_step", False)
    autocontinue_count = facts.get("autocontinue_count", 0)
    autocontinue_cap = facts.get("autocontinue_cap", 0)
    elapsed_ms = facts.get("elapsed_ms", 0)
    budget_ms = facts.get("budget_ms", 0)
    finish_reason = facts.get("finish_reason")

    # Rule 1 — request-to-operator (judge ДИАЛОГ).
    if judge_verdict == "ДИАЛОГ":
        return {
            "branch": BRANCH_DIALOG,
            "rule": RULE_REQUEST_TO_OPERATOR,
            "signals": {"judge_verdict": "ДИАЛОГ"},
        }

    # Rule 2 — open waiting-window OR operator stop-word.
    if awaiting is True or stop_word is True:
        return {
            "branch": BRANCH_DIALOG,
            "rule": RULE_AWAITING_OR_STOPWORD,
            "signals": {"awaiting": awaiting, "stop_word": stop_word},
        }

    # Rule 3 — observable live-work signals.
    live_work = {}
    if pending_permissions > 0:
        live_work["pending_permissions"] = pending_permissions
    if unfinished_tools > 0:
        live_work["unfinished_tools"] = unfinished_tools
    if active_step is True:
        live_work["active_step"] = active_step
    if live_work:
        return {
            "branch": BRANCH_AUTOCONTINUE,
            "rule": RULE_LIVE_WORK,
            "signals": live_work,
        }

    # Rule 4 — autocontinue cap / budget exhausted.
    # budget_ms==0 disables ONLY the time clause (via the `budget_ms > 0`
    # guard); the count clause `autocontinue_count >= autocontinue_cap`
    # always applies (cap==0 with count 0 → autocontinue disabled → rule 4 fires).
    count_fired = autocontinue_count >= autocontinue_cap
    time_fired = budget_ms > 0 and elapsed_ms >= budget_ms
    if count_fired or time_fired:
        signals = {}
        if count_fired:
            signals["autocontinue_count"] = autocontinue_count
            signals["autocontinue_cap"] = autocontinue_cap
        if time_fired:
            signals["elapsed_ms"] = elapsed_ms
            signals["budget_ms"] = budget_ms
        return {
            "branch": BRANCH_COMPLETION,
            "rule": RULE_CAP_EXHAUSTED,
            "signals": signals,
        }

    # Rule 5 — confirmed completion (both required).
    if judge_verdict == "ЗАВЕРШЕНИЕ" and finish_reason == "stop":
        return {
            "branch": BRANCH_COMPLETION,
            "rule": RULE_CONFIRMED_COMPLETION,
            "signals": {"judge_verdict": "ЗАВЕРШЕНИЕ",
                        "finish_reason": "stop"},
        }

    # Rule 6 — guaranteed fallback.
    return {
        "branch": BRANCH_DIALOG,
        "rule": RULE_FALLBACK,
        "signals": {},
    }
