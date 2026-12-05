"""moderator.persistence — stdlib-only persistent storage for the Moderator MVP."""

from .atomic import atomic_write, discard_tmp
from .manifest import (
    SessionManifest,
    compute_manifest_hash,
    write_manifest,
    validate_chain,
    ManifestChainError,
    ManifestMissingError,
)
from .phase import PhaseFile, write_phase, read_phase, highest_complete_phase
from .events import EventEnvelope, append_event, read_events
from .lock import AcquireResult, LockHeldError, SessionLock, build_lock_escalation
from .preflight import PreFlight, PreflightError, check_local_filesystem
from .durability import DurabilityProbe, probe_durable_primitives
from .session import SessionStore, ResumeResult
from .paths import (
    session_dir,
    manifest as manifest_path,
    events as events_path,
    phase as phase_path,
    task as task_path,
)


__all__ = [
    # atomic
    "atomic_write",
    "discard_tmp",
    # manifest
    "SessionManifest",
    "compute_manifest_hash",
    "write_manifest",
    "validate_chain",
    "ManifestChainError",
    "ManifestMissingError",
    # phase
    "PhaseFile",
    "write_phase",
    "read_phase",
    "highest_complete_phase",
    # events
    "EventEnvelope",
    "append_event",
    "read_events",
    # lock
    "AcquireResult",
    "LockHeldError",
    "SessionLock",
    "build_lock_escalation",
    # preflight
    "PreFlight",
    "PreflightError",
    "check_local_filesystem",
    # durability
    "DurabilityProbe",
    "probe_durable_primitives",
    # session
    "SessionStore",
    "ResumeResult",
    # paths
    "session_dir",
    "manifest_path",
    "events_path",
    "phase_path",
    "task_path",
]
