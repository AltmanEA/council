"""Moderator control plane — deterministic, LLM-free (Layer 1)."""

from .transitions import (
    guard_phase2_ready,
    guard_phase2_blocked,
    guard_phase3_to4,
    guard_phase3_repeat,
    route_phase4,
)
from .escalation import build_escalation_record, open_escalation
from .crash import recover, RecoveryResult
from .projection import project


_DEFAULT_CLOCK_ISO = "2026-01-01T00:00:00+00:00"


class _ResumeResult:
    """Lightweight in-memory ResumeResult for FakeStore.crash_resume()."""

    def __init__(self, resume_phase=0, discarded_tmp=0, manifest_ok=True, failed=False):
        self.resume_phase = resume_phase
        self.discarded_tmp = discarded_tmp
        self.manifest_ok = manifest_ok
        self.failed = failed


class FakeStore:
    """In-memory store double implementing the persistence method surface (no IO)."""

    def __init__(self, manifest_data=None):
        self.manifest = dict(manifest_data) if manifest_data else {}
        self.events = []
        self.escalations = {}
        self.phases = {}

    # creation
    def create_session(self, manifest_data):
        self.manifest = dict(manifest_data)
        return self.manifest

    # manifest
    def read_manifest(self):
        return self.manifest

    def set_manifest(self, **fields):
        self.manifest.update(fields)

    def mark_failed(self):
        self.manifest["phase_state"] = "failed"

    def set_awaiting(self, record):
        self.manifest["phase_state"] = "awaiting-operator"
        self.manifest["pending_operator_action"] = record.get("operator_request")

    # phases
    def write_phase(self, phase_data):
        self.phases[phase_data.get("phase_id")] = dict(phase_data)

    # events
    def emit(self, event_dict):
        self.events.append(dict(event_dict))

    def read_events_list(self):
        return list(self.events)

    # escalations
    def write_escalation(self, record):
        self.escalations[record["escalation_id"]] = dict(record)
        return record

    def read_escalation(self, escalation_id):
        rec = self.escalations.get(escalation_id)
        return dict(rec) if rec else None

    def read_open_escalation(self):
        for rec in self.escalations.values():
            if rec.get("resolution", {}).get("state") == "pending":
                return dict(rec)
        return None

    def update_escalation(self, record):
        self.escalations[record["escalation_id"]] = dict(record)

    # crash-resume
    def crash_resume(self):
        return _ResumeResult(resume_phase=2, discarded_tmp=0, manifest_ok=True, failed=False)


class Moderator:
    def __init__(self, store, *, core_roles, scenario=None, clock=None):
        self.store = store
        self.core_roles = list(core_roles)
        self.scenario = scenario
        self._clock = clock or (lambda: _DEFAULT_CLOCK_ISO)
        self._esc_seq = 0

    def _session_id(self):
        m = self.store.read_manifest() or {}
        return m.get("session_id", "sess-unknown")

    def _next_esc_id(self):
        self._esc_seq += 1
        return f"esc-{self._session_id()}-{self._esc_seq}"

    def advance_after_task(self, role_statuses):
        manifest = self.store.read_manifest() or {}
        active_roles = manifest.get("active_roles") or list(self.core_roles)
        reason = guard_phase2_blocked(active_roles, role_statuses, self.core_roles)
        if reason is not None:
            rec = build_escalation_record(
                session_id=self._session_id(),
                escalation_id=self._next_esc_id(),
                reason=reason,
                resume_phase=2,
                blocker=f"phase-2 guard blocked: {reason}",
                raised_by_system="sys-runtime",
                operator_request="review blocked role output / restore missing core role",
            )
            open_escalation(self.store, rec, phase_id=2)
            return {"to_state": "awaiting-operator", "reason": reason}
        # not blocked → proceed (ready-check is advisory; the guard above owns the blocking paths)
        return {"to_state": 3}

    def check_consensus(self, role_statuses):
        from moderator.layer0.consensus import evaluate_consensus
        manifest = self.store.read_manifest() or {}
        budget = manifest.get("no_consensus_budget", 0)
        verdict = evaluate_consensus(
            role_statuses, core_roles=self.core_roles, computed_at=self._clock()
        )
        decision = route_phase4(verdict.outcome, budget, verdict.escalation_reason)
        if decision.kind == "repeat":
            new_budget = max(0, budget - 1)
            self.store.set_manifest(no_consensus_budget=new_budget)
            return {"to_state": 3, "decremented": True}
        if decision.kind == "advance":
            return {"to_state": decision.to_state, "outcome": verdict.outcome}
        # escalate
        reason = decision.escalate_reason
        rec = build_escalation_record(
            session_id=self._session_id(),
            escalation_id=self._next_esc_id(),
            reason=reason,
            resume_phase=3,
            blocker=f"consensus routed to escalation: {reason}",
            raised_by_system="sys-consensus",
            operator_request="provide missing information to continue",
        )
        open_escalation(self.store, rec, phase_id=4)
        return {"to_state": "awaiting-operator", "reason": reason}

    def status(self, last_event_id=None):
        return project(self.store, last_event_id=last_event_id)

    def recover(self):
        return recover(self.store)

    def escalate(self, *, reason, blocker, resume_phase, operator_request="",
                 raised_by_system="sys-runtime", severity="high"):
        rec = build_escalation_record(
            session_id=self._session_id(),
            escalation_id=self._next_esc_id(),
            reason=reason,
            resume_phase=resume_phase,
            blocker=blocker,
            raised_by_system=raised_by_system,
            operator_request=operator_request,
            severity=severity,
        )
        open_escalation(self.store, rec, phase_id=resume_phase)
        return rec
