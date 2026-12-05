"""EventEnvelope — JSONL event log."""

import json
import os
import time

from .paths import events as _events_path


__all__ = [
    "EventEnvelope",
    "append_event",
    "read_events",
]

_VALID_EVENT_TYPES = frozenset({
    # session lifecycle
    "session.phase-changed",
    "session.started",
    "session.completed",
    "session.failed",
    # consensus
    "consensus.reached",
    "consensus.fallback",
    "consensus.computed",
    # escalation
    "escalation.opened",
    "escalation.resolved",
    # documenter
    "documenter.issue",
    "documenter.approval",
    "documenter.override_gate",
    # notices
    "notice.simplification-applied",
    "notice.fallback-deferred",
    "notice.contradiction_unresolved",
    # questionnaire
    "questionnaire.answers-received",
    "questionnaire.clarification-complete",
    # role
    "role.review-completed",
    # precheck
    "precheck.running",
    "precheck.passed",
    "precheck.failed",
    "precheck.overridden",
    "precheck.unavailable",
    # operator
    "operator.notification",
    "artifact.recorded",
})


class EventEnvelope:
    """Immutable event record for the persistent journal."""

    __slots__ = (
        "schema_version",
        "event_id",
        "event_type",
        "emitted_at",
        "session_id",
        "phase_id",
        "actor",
        "severity",
        "payload",
        "causation_id",
        "correlation_id",
    )

    def __init__(
        self,
        schema_version: int = 1,
        event_id: str = "",
        event_type: str = "",
        emitted_at: str = "",
        session_id: str = "",
        phase_id: int = 0,
        actor: dict | None = None,
        severity: str = "",
        payload: dict | None = None,
        causation_id: str = "",
        correlation_id: str = "",
    ):
        self.schema_version = schema_version
        self.event_id = event_id
        self.event_type = event_type
        self.emitted_at = emitted_at
        self.session_id = session_id
        self.phase_id = phase_id
        self.actor = actor or {}
        self.severity = severity
        self.payload = payload or {}
        self.causation_id = causation_id
        self.correlation_id = correlation_id

    @classmethod
    def from_dict(cls, d: dict) -> "EventEnvelope":
        """Create an EventEnvelope from a plain dict."""
        return cls(
            schema_version=d.get("schema_version", 1),
            event_id=d["event_id"],
            event_type=d["event_type"],
            emitted_at=d.get("emitted_at", ""),
            session_id=d.get("session_id", ""),
            phase_id=d.get("phase_id", 0),
            actor=d.get("actor"),
            severity=d.get("severity", ""),
            payload=d.get("payload"),
            causation_id=d.get("causation_id", ""),
            correlation_id=d.get("correlation_id", ""),
        )

    def to_dict(self) -> dict:
        """Return a plain dict suitable for JSON serialisation."""
        return {
            "schema_version": self.schema_version,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "emitted_at": self.emitted_at,
            "session_id": self.session_id,
            "phase_id": self.phase_id,
            "actor": self.actor,
            "severity": self.severity,
            "payload": self.payload,
            "causation_id": self.causation_id,
            "correlation_id": self.correlation_id,
        }

    def validate(self) -> None:
        """Raise ValueError if required fields are missing / invalid."""
        if not self.event_id:
            raise ValueError("event_id is required")
        if self.event_type not in _VALID_EVENT_TYPES:
            raise ValueError(f"Invalid event_type: {self.event_type!r}")
        if not isinstance(self.actor, dict):
            raise ValueError("actor must be a dict")
        if "kind" not in self.actor or "id" not in self.actor:
            raise ValueError("actor must have 'kind' and 'id' keys")


def append_event(directory: str, data: dict) -> None:
    """Append *data* (dict) as one line to ``events.jsonl`` with fsync."""
    env = EventEnvelope.from_dict(data) if isinstance(data, dict) else data
    env.validate()
    path = _events_path(directory)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(env.to_dict(), sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def read_events(directory: str) -> list[dict]:
    """Read all lines from ``events.jsonl`` and return list of dicts."""
    path = _events_path(directory)
    results = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    results.append(json.loads(line))
    except OSError:
        pass
    return results
