"""Module 1 — Transition guards and Phase-4 decision routing."""


ACTIVE_PHASES = frozenset({1, 2, 3, 4, 5})
TERMINAL_STATES = frozenset({"awaiting-operator", "resolved", "failed"})
PHASE_STATES = frozenset({"active", "awaiting-operator", "resolved", "failed"})


def guard_phase2_ready(active_roles, role_statuses):
    """True iff every slug in active_roles has extraction==parsed in statuses."""
    _map = {}
    for entry in role_statuses:
        sid = entry.get("role_id")
        if sid is not None:
            _map[sid] = entry
    for slug in active_roles:
        status_entry = _map.get(slug)
        if status_entry is None or status_entry.get("extraction") != "parsed":
            return False
    return True


def guard_phase2_blocked(active_roles, role_statuses, core_roles):
    """Return first-blocker string or None."""
    # Priority: invalid-format trumps everything.
    for entry in role_statuses:
        if entry.get("extraction") == "invalid-format":
            return "information-gap"
    # Missing core role.
    present_ids = {entry.get("role_id") for entry in role_statuses}
    for core_slug in core_roles:
        if core_slug not in present_ids:
            return "risk-threshold-breach"
    return None


def guard_phase3_to4(round_limit_reached, new_blocked_in_scope):
    """Return bool(round_limit_reached or (not new_blocked_in_scope))."""
    return bool(round_limit_reached or (not new_blocked_in_scope))


def guard_phase3_repeat(blocked_in_scope_present, targeted_budget_remaining):
    """Return bool(blocked_in_scope_present and targeted_budget_remaining > 0)."""
    return bool(blocked_in_scope_present and targeted_budget_remaining > 0)


class Phase4Decision:
    __slots__ = ("to_state", "kind", "escalate_reason", "decrement")

    def __init__(self, to_state, kind, escalate_reason=None, decrement=False):
        self.to_state = to_state
        self.kind = kind
        self.escalate_reason = escalate_reason
        self.decrement = bool(decrement)


def route_phase4(outcome, no_consensus_budget, escalation_reason=None):
    """Route a Phase-4 outcome to a Phase4Decision."""
    from moderator.layer0.types import ESCALATION_REASON_VALUES

    if outcome == "consensus":
        return Phase4Decision(5, "advance", None, False)
    if outcome == "conditional":
        return Phase4Decision(5, "advance", None, False)
    if outcome == "no-consensus":
        if no_consensus_budget > 0:
            return Phase4Decision(3, "repeat", None, True)
        return Phase4Decision("awaiting-operator", "escalate", "information-gap", False)
    if outcome == "blocked-escalation":
        reason = (
            escalation_reason
            if escalation_reason in ESCALATION_REASON_VALUES
            else "information-gap"
        )
        return Phase4Decision("awaiting-operator", "escalate", reason, False)
    # Unknown outcome → fail-safe escalate.
    return Phase4Decision("awaiting-operator", "escalate", "information-gap", False)
