"""Escalation management for the moderator orchestrator.

Stdlib-only; no IO / subprocess / network / LLM calls.
"""

from __future__ import annotations

from moderator.layer0.types import ESCALATION_REASON_VALUES as _L0_REASONS

VALID_ESCALATION_REASONS = frozenset(_L0_REASONS) | {"infrastructure-error"}


def build_escalation_record(*, session_id, escalation_id, reason, resume_phase, blocker,
        raised_by_role=None, raised_by_system=None, severity="high", positions=None,
        operator_request="", fallback_strategy="continue-default", timeout_at=None):
    """Build and validate an escalation record dict."""

    # --- reason validation ---
    if reason not in VALID_ESCALATION_REASONS:
        raise ValueError(f"invalid escalation reason: {reason!r}")

    # --- blocker validation ---
    if not isinstance(blocker, str) or not (1 <= len(blocker) <= 2000):
        raise ValueError("blocker must be a non-empty string of length 1..2000")

    # --- origin required ---
    if raised_by_role is None and raised_by_system is None:
        raise ValueError("at least one of raised_by_role / raised_by_system must be set")

    # --- severity validation ---
    if severity not in ("low", "medium", "high", "critical"):
        raise ValueError(f"invalid severity: {severity!r}")

    # --- resume_phase validation (reject bools!) ---
    if isinstance(resume_phase, bool) or not isinstance(resume_phase, int) or not (1 <= resume_phase <= 5):
        raise ValueError("resume_phase must be an int in 1..5")

    return {
        "escalation_id": escalation_id,
        "session_id": session_id,
        "raised_by_role": raised_by_role,
        "raised_by_system": raised_by_system,
        "reason": reason,
        "severity": severity,
        "blocker": blocker,
        "positions": positions if positions is not None else [],
        "operator_request": operator_request,
        "fallback_strategy": fallback_strategy,
        "timeout_at": timeout_at,
        "resolution": {
            "state": "pending",
            "note": None,
            "operator_id": None,
            "resolved_at": None,
        },
        "resume_phase": resume_phase,
    }


# ---------------------------------------------------------------------------
# Durable persist → manifest → event sequence
# ---------------------------------------------------------------------------

def open_escalation(store, record, *, phase_id):
    """Open an escalation: persist, set awaiting, emit event."""
    store.write_escalation(record)
    store.set_awaiting(record)
    store.emit({
        "event_type": "escalation.opened",
        "session_id": record["session_id"],
        "phase_id": phase_id,
        "actor": {"kind": "service", "id": "moderator"},
        "severity": record["severity"],
        "payload": {
            "escalation_id": record["escalation_id"],
            "reason": record["reason"],
        },
    })


# ---------------------------------------------------------------------------
# Timeout check
# ---------------------------------------------------------------------------

def check_timeout(record, now_iso):
    """Return True when the record's timeout has passed *and* it is still pending."""
    ta = record.get("timeout_at")
    if ta is None:
        return False
    if record["resolution"]["state"] != "pending":
        return False
    return now_iso > ta


# ---------------------------------------------------------------------------
# Fallback strategy resolution
# ---------------------------------------------------------------------------

_FALLBACK_MAP = {
    "none": "halt",
    "continue-default": "proceed-default",
    "abort": "abort",
}


def apply_fallback_strategy(record):
    """Map the record's fallback_strategy to an action verb."""
    fs = record.get("fallback_strategy")
    return _FALLBACK_MAP.get(fs, "halt")


# ---------------------------------------------------------------------------
# Operator resolution
# ---------------------------------------------------------------------------

def resolve_escalation(store, *, escalation_id, resolution, operator_id, now_iso):
    """Resolve an existing escalation. Returns resume_phase on accepted, else None."""
    if not isinstance(operator_id, str) or not operator_id:
        raise ValueError("operator_id must be a non-empty string")

    record = store.read_escalation(escalation_id)
    if record is None:
        return None

    record["resolution"] = {
        "state": resolution,
        "note": None,
        "operator_id": operator_id,
        "resolved_at": now_iso,
    }
    store.update_escalation(record)

    store.emit({
        "event_type": "escalation.resolved",
        "session_id": record["session_id"],
        "phase_id": None,
        "actor": {"kind": "operator", "id": operator_id},
        "severity": "low",
        "payload": {
            "escalation_id": escalation_id,
            "state": resolution,
        },
    })

    if resolution == "accepted":
        return record["resume_phase"]
    return None
