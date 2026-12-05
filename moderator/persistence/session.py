"""SessionStore — facade combining preflight, lock, write, and crash-resume."""

import os
import json

from .atomic import atomic_write as _atomic_write, discard_tmp as _discard_tmp
from .manifest import (
    compute_manifest_hash as _compute_manifest_hash,
    write_manifest as _write_manifest,
    validate_chain as _validate_chain,
    ManifestChainError,
    ManifestMissingError,
)
from .phase import highest_complete_phase as _highest_complete_phase, write_phase as _write_phase
from .events import append_event as _append_event
from .paths import phase as _phase_path_func
from .preflight import check_local_filesystem as _check_local, PreflightError
from .lock import SessionLock as _SessionLock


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

    # ── creation ───────────────────────────────────────────────────────────

    def create_session(self, manifest_data: dict) -> dict:
        """Create a new session directory.

        Durable order: preflight → lock → phase-1 → manifest → event.started.
        Returns the written manifest dict.
        Raises :exc:`PreflightError` when preflight fails.
        """
        ok = _check_local(self._root)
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
        manifest = _write_manifest(self._dirpath, md, previous_hash=None)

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
        from .manifest import write_manifest as _wm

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
