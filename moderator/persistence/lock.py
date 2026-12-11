"""SessionLock — flock-only lock contract."""

import os
import fcntl
import time
import json
import subprocess


__all__ = [
    "AcquireResult",
    "LockHeldError",
    "SessionLock",
    "build_lock_escalation",
]


class AcquireResult:
    """Immutable result of ``SessionLock.acquire()``."""

    __slots__ = ("acquired", "fd", "timeout", "holder_pid")

    def __init__(
        self,
        acquired: bool = False,
        fd=None,
        timeout: bool = False,
        holder_pid=None,
    ):
        self.acquired = acquired
        self.fd = fd
        self.timeout = timeout
        self.holder_pid = holder_pid

    def __repr__(self) -> str:
        parts = [f"acquired={self.acquired}"]
        if self.timeout:
            parts.append("timeout=True")
        if self.holder_pid is not None:
            parts.append(f"holder_pid={self.holder_pid}")
        return f"AcquireResult({', '.join(parts)})"


class LockHeldError(RuntimeError):
    """Raised when the session lock cannot be acquired within timeout."""
    pass


def _try_fuser(lock_path: str) -> int | None:
    """Best-effort PID lookup via fuser(1). Returns None on any failure."""
    try:
        result = subprocess.run(
            ["fuser", lock_path],
            capture_output=True, text=True,
            timeout=2,
        )
        output = result.stdout.strip()
        if output:
            for token in output.split():
                if token.isdigit():
                    return int(token)
    except Exception:
        pass
    return None


def build_lock_escalation(lock_path: str, session_id: str) -> dict:
    """Return escalation record fields."""
    pid = _try_fuser(lock_path)

    if pid is not None:
        msg = (
            f"Lock '{lock_path}' is held by another process (PID {pid}). "
            "Verify the PID belongs to the code-moderator; "
            "if no such process exists restart, if a second live copy exists stop it."
        )
    else:
        msg = (
            f"Lock '{lock_path}' could not be acquired within the timeout "
            "and the holder could not be identified (fuser unavailable). "
            "Do not start a second copy; check for a live code-moderator and stop it, then retry."
        )

    return {
        "session_id": session_id,
        "lock_file": lock_path,
        "holder_pid": pid,
        "blocker": msg,
        "operator_request": "manual-unlock required",
        "resolution": {"state": "pending"},
        "reason": "infrastructure-error",
        "severity": "high",
        "fallback_strategy": "none",
        "timeout_at": None,
        "raised_by_system": "sys-lock-timeout",
    }


class SessionLock:
    """flock-based session lock — no PID-marker file."""

    def __init__(self, lock_path: str, timeout: float = 5.0):
        self.lock_path = lock_path
        self.timeout = timeout
        self._fd = None

    def acquire(self) -> AcquireResult:
        """Try to LOCK_EX|LOCK_NB. Wait up to *timeout* seconds.

        Creates the lock file if it does not exist; its content is never
        read or written — only the inode anchor matters.
        """
        deadline = time.monotonic() + self.timeout
        fd = None

        while True:
            try:
                fd = os.open(self.lock_path, os.O_CREAT | os.O_RDWR, 0o644)
            except OSError:
                fd = None

            if fd is not None:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    # Hold the fd on success
                    old_fd = self._fd
                    self._fd = fd
                    return AcquireResult(acquired=True, fd=fd, timeout=False, holder_pid=None)
                except (OSError, BlockingIOError):
                    os.close(fd)
                    fd = None

            if time.monotonic() >= deadline:
                if fd is not None:
                    os.close(fd)
                esc = build_lock_escalation(self.lock_path, "")
                return AcquireResult(
                    acquired=False,
                    fd=None,
                    timeout=True,
                    holder_pid=esc.get("holder_pid"),
                )

            time.sleep(0.05)

    def release(self) -> None:
        """Release previously acquired lock. Idempotent."""
        if self._fd is not None:
            try:
                fcntl.flock(self._fd, fcntl.LOCK_UN)
                os.close(self._fd)
            except OSError:
                pass
            finally:
                self._fd = None
