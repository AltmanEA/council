"""moderator.orchestrator — deterministic Layer 1 control plane (Moderator MVP)."""

from .transitions import (
    ACTIVE_PHASES,
    TERMINAL_STATES,
    PHASE_STATES,
    guard_phase2_ready,
    guard_phase2_blocked,
    guard_phase3_to4,
    guard_phase3_repeat,
    Phase4Decision,
    route_phase4,
)
from .escalation import (
    build_escalation_record,
    open_escalation,
    check_timeout,
    apply_fallback_strategy,
    resolve_escalation,
)
from .crash import RecoveryResult, recover
from .projection import project
from .runtime import Moderator, FakeStore

__all__ = [
    "ACTIVE_PHASES",
    "TERMINAL_STATES",
    "PHASE_STATES",
    "guard_phase2_ready",
    "guard_phase2_blocked",
    "guard_phase3_to4",
    "guard_phase3_repeat",
    "Phase4Decision",
    "route_phase4",
    "build_escalation_record",
    "open_escalation",
    "check_timeout",
    "apply_fallback_strategy",
    "resolve_escalation",
    "RecoveryResult",
    "recover",
    "project",
    "Moderator",
    "FakeStore",
]
