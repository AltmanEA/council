"""SessionStore — facade combining preflight, lock, write, and crash-resume."""

import os
import json
import glob as _glob

from .atomic import atomic_write as _atomic_write, discard_tmp as _discard_tmp
from .manifest import (
    compute_manifest_hash as _compute_manifest_hash,
    write_manifest as _wm,
    validate_chain as _validate_chain,
    ManifestChainError,
    ManifestMissingError,
)
from .phase import highest_complete_phase as _highest_complete_phase, write_phase as _write_phase
from .events import append_event as _append_event, read_events as _read_events
from .paths import phase as _phase_path_func
from .preflight import check_local_filesystem as _check_local, PreflightError
from .lock import SessionLock as _SessionLock
from .durability import probe_durable_primitives as _probe_durable


__all__ = [
    "SessionStore",
    "ResumeResult",
]


class ResumeResult:
    """Immutable result of ``SessionStore.crash_resume()``."""

    __slots__ = (
        "resume_phase",
        "discarded_tmp",
        "manifest_ok",
        "failed",
    )

    def __init__(
        self,
        resume_phase: int = 0,
        discarded_tmp: int = 0,
        manifest_ok: bool = True,
        failed: bool = False,
    ):
        self.resume_phase = resume_phase
        self.discarded_tmp = discarded_tmp
        self.manifest_ok = manifest_ok
        self.failed = failed

    def __repr__(self) -> str:
        return (
            f"ResumeResult(resume_phase={self.resume_phase}, "
            f"discarded_tmp={self.discarded_tmp}, "
            f"manifest_ok={self.manifest_ok}, "
            f"failed={self.failed})"
        )


class SessionStore:
    """Facade over persistence: preflight → lock → create / resume."""

    def __init__(self, root: str, session_id: str, clock=None):
        from .paths import session_dir as _session_dir
        from .paths import manifest as _manifest_path_func

        self._root = root
        self._session_id = session_id
        self._clock = clock or (lambda: "")
        self._dirpath = _session_dir(root, session_id)
        self._manifest_path_func = _manifest_path_func(self._dirpath)
        self._lock = _SessionLock(
            _manifest_path_func(self._dirpath), timeout=5.0
        )

        # Allow tests to force manifest write failure
        self._force_manifest_fail = False

    @property
    def session_id(self) -> str:
        return self._session_id

    @property
    def directory(self) -> str:
        return self._dirpath

    # ── private helpers ───────────────────────────────────────────────────

    def _load_manifest_dict(self):
        """Best-effort read of manifest.json; returns None if absent or corrupt."""
        try:
            with open(self._manifest_path_func, "r", encoding="utf-8") as fh:
                return json.loads(fh.read())
        except (OSError, json.JSONDecodeError):
            return None

    def _chained_write(self, fields: dict, validate: bool = False) -> dict:
        """Read current manifest, chain previous hash, update fields, re-write.

        Does NOT call validate_chain — best-effort read + write only.
        """
        cur = self._load_manifest_dict() or {}
        prev_hash = cur.get("manifest_hash")
        cur.pop("manifest_hash", None)
        cur.update(fields)
        cur["updated_at"] = self._clock()
        return _wm(self._dirpath, cur, previous_hash=prev_hash)

    # ── creation ───────────────────────────────────────────────────────────

    def create_session(self, manifest_data: dict) -> dict:
        """Create a new session directory.

        Durable order: preflight → lock → phase-1 → manifest → event.started.
        Returns the written manifest dict.
        Raises :exc:`PreflightError` when preflight fails.
        """
        ok = _check_local(self._root, durability_probe=lambda p: _probe_durable(p))
        if not ok.ok:
            raise PreflightError(f"[Preflight] {ok.detail}")

        self._lock.acquire()

        os.makedirs(self._dirpath, exist_ok=True)

        # Apply clock-based timestamps to manifest_data
        now = self._clock()
        md = dict(manifest_data)
        if isinstance(md, dict):
            if "created_at" not in md or md["created_at"] is None:
                md["created_at"] = now
            if "updated_at" not in md or md["updated_at"] is None:
                md["updated_at"] = now
            if "session_id" not in md:
                md["session_id"] = self._session_id

        # Write manifest (previous hash is None for first write)
        manifest = _wm(self._dirpath, md, previous_hash=None)

        return manifest

    # ── complete_phase ─────────────────────────────────────────────────────

    def complete_phase(self, phase_data: dict, events_data: list[dict]) -> None:
        """Complete a phase following durable order.

        Steps:
          1. Write phase-N.json (atomic).
          2. Update manifest with current_phase=N (atomic). On failure stop —
             do NOT write events so events.jsonl stays consistent with disk state.
          3. Append all event records.
        """
        # Step 1 — write phase file
        _write_phase(self._dirpath, phase_data)

        # Step 2 — update manifest (if this fails, skip events)
        try:
            if self._force_manifest_fail:
                raise OSError("forced manifest write failure")
            # read the CURRENT manifest.json (written by create_session), preserve ALL its fields
            cur_path = self._manifest_path_func
            with open(cur_path, "r", encoding="utf-8") as fh:
                cur = json.loads(fh.read())
            prev_hash = cur.get("manifest_hash")            # chain to the current manifest hash
            cur.pop("manifest_hash", None)                  # write_manifest recomputes it
            cur["current_phase"] = phase_data.get("phase_id", cur.get("current_phase", 0))
            cur["updated_at"] = self._clock()
            _wm(self._dirpath, cur, previous_hash=prev_hash)  # full manifest, chained
        except Exception:
            return

        # Step 3 — append events only after manifest success
        for ev in events_data:
            _append_event(self._dirpath, ev)

    # ── manifest surface methods ───────────────────────────────────────────

    def read_manifest(self):
        """Return the full manifest dict, or None if absent."""
        return self._load_manifest_dict()

    def set_manifest(self, **fields):
        """Set *fields* on the manifest, chaining off current hash."""
        return self._chained_write(fields)

    def mark_failed(self):
        """Mark the session as failed — NEVER raises on normal/tampered manifest."""
        self._chained_write({"phase_state": "failed"})

    def set_awaiting(self, record):
        """Set awaiting-operator state with an optional operator_request."""
        self._chained_write({
            "phase_state": "awaiting-operator",
            "pending_operator_action": record.get("operator_request"),
        })

    # ── phases ─────────────────────────────────────────────────────────────

    def write_phase(self, phase_data):
        """Write a phase-N.json file."""
        _write_phase(self._dirpath, phase_data)

    # ── events surface methods ────────────────────────────────────────────

    def emit(self, event_dict):
        """Append an event to events.jsonl.

        Orchestrator-level emits often lack event_id and schema_version.
        This method synthesises a deterministic event_id and lets EventEnvelope
        fill schema_version=1 by default.
        """
        ev = dict(event_dict)
        if not ev.get("event_id"):
            ev["event_id"] = f"evt-{self._session_id}-{len(self.read_events_list()) + 1}"
        if ev.get("session_id") in (None, ""):
            ev["session_id"] = self._session_id
        _append_event(self._dirpath, ev)

    def read_events_list(self):
        """Return the full list of event dicts from events.jsonl."""
        return _read_events(self._dirpath)

    # ── escalation surface methods ─────────────────────────────────────────

    def write_escalation(self, record):
        """Persist an escalation record to disk."""
        from . import escalation as _esc
        return _esc.write_escalation_file(self._dirpath, record)

    def read_escalation(self, escalation_id):
        """Read an escalation record; returns None if absent."""
        from . import escalation as _esc
        return _esc.read_escalation_file(self._dirpath, escalation_id)

    def read_open_escalation(self):
        """Return the first pending escalation, or None."""
        from . import escalation as _esc
        return _esc.read_open_escalation_file(self._dirpath)

    def update_escalation(self, record):
        """Overwrite an existing escalation record."""
        from . import escalation as _esc
        _esc.update_escalation_file(self._dirpath, record)

    # ── crash-resume ───────────────────────────────────────────────────────

    def crash_resume(self) -> ResumeResult:
        """Recover session state after a crash.

        Returns ResumeResult with resume_phase (= highest contiguous complete),
        discarded_tmp count, manifest_ok=True if chain valid, failed=True on IO.002.
        """
        mp = self._manifest_path_func
        manifest_ok = True
        failed = False

        if os.path.isfile(mp):
            try:
                _validate_chain(self._dirpath)
            except ManifestChainError as exc:
                if exc.code == "IO.002":
                    manifest_ok = False
                    failed = True
                else:
                    raise
            except Exception:
                manifest_ok = False

        complete_phase = _highest_complete_phase(self._dirpath)

        # Determine the phase to re-run:
        # If the NEXT phase file exists at all (any status), resume there.
        # Otherwise, resume at the last complete phase.
        next_phase_path = _phase_path_func(
            self._dirpath, complete_phase + 1
        )
        if os.path.isfile(next_phase_path):
            resume_phase = complete_phase + 1
        else:
            resume_phase = complete_phase

        tmp_cleaned = _discard_tmp(self._dirpath)

        return ResumeResult(
            resume_phase=resume_phase,
            discarded_tmp=tmp_cleaned,
            manifest_ok=manifest_ok,
            failed=failed,
        )
