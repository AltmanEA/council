"""Disk-durability probe — verifies core persistence primitives on disk."""

import fcntl
import json
import os
import shutil
import uuid


__all__ = [
    "DurabilityProbe",
    "probe_durable_primitives",
]


class DurabilityProbe:
    """Result of a durability-primitive check run."""

    __slots__ = ("ok", "checks", "detail")

    def __init__(self, ok, checks=None, detail=""):
        self.ok = ok
        self.checks = checks if checks is not None else {}
        self.detail = detail

    def __repr__(self):
        return (
            f"DurabilityProbe(ok={self.ok}, checks={self.checks!r}, "
            f"detail={self.detail!r})"
        )


def _check_atomic_replace(probe_dir):
    """Write JSON to .tmp, fsync, replace atomically, read back."""
    try:
        payload = {"probe": "atomic_replace", "size_check": True}
        tmp_path = os.path.join(probe_dir, ".probe-tmp.json")
        final_path = os.path.join(probe_dir, ".probe-final.json")

        fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        data = [payload]
        while len(json.dumps(data).encode("utf-8")) < 4096:
            data.append({"i": len(data)})
        os.write(fd, json.dumps(data).encode("utf-8"))
        os.fsync(fd)
        os.close(fd)

        os.replace(tmp_path, final_path)

        with open(final_path, "r") as fh:
            read_back = json.load(fh)
        return (
            isinstance(read_back, list)
            and len(read_back) > 0
            and read_back[0] == payload
        )
    except Exception:
        return False


def _check_dir_fsync(probe_dir):
    """Open parent directory read-only, fsync it, close without exception."""
    try:
        fd = os.open(probe_dir, os.O_RDONLY)
        os.fsync(fd)
        os.close(fd)
        return True
    except Exception:
        return False


def _check_flock_exclusive(probe_dir):
    """Shared exclusive lock succeeds; second LOCK_EX|LOCK_NB fails (proves exclusivity)."""
    lock_path = os.path.join(probe_dir, ".probe.lock")
    fd1 = None
    fd2 = None
    try:
        fd1 = os.open(lock_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        fcntl.flock(fd1, fcntl.LOCK_EX | fcntl.LOCK_NB)

        fd2 = os.open(lock_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        try:
            fcntl.flock(fd2, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # Should NOT reach here — second exclusive lock should fail
            return False
        except OSError:
            # Expected: second lock was blocked, proving exclusivity
            return True
    except Exception:
        return False
    finally:
        if fd1 is not None:
            try:
                fcntl.flock(fd1, fcntl.LOCK_UN)
                os.close(fd1)
            except Exception:
                pass
        if fd2 is not None:
            try:
                fcntl.flock(fd2, fcntl.LOCK_UN)
                os.close(fd2)
            except Exception:
                pass


def probe_durable_primitives(path):
    """Run three disk-durability checks under a probe subdirectory.

    Never raises for any *path* (including nonexistent ones). Creates a unique
    probe subdirectory named ``.durability-probe-<uuid>``, runs all three
    checks, then removes the probe directory in a best-effort finally block.

    Args:
        path: Directory root under which to create the probe subdirectory.

    Returns:
        DurabilityProbe with ``ok`` set only when all three checks pass.
    """
    result_checks = {
        "atomic_replace": False,
        "dir_fsync": False,
        "flock_exclusive": False,
    }
    failed_details = []

    # Try to create the probe subdirectory (single-level mkdir so non-existent
    # parent directories fail immediately, matching the test expectation).
    probe_dir = None
    try:
        probe_id = uuid.uuid4().hex[:12]
        probe_dir = os.path.join(path, f".durability-probe-{probe_id}")
        os.mkdir(probe_dir)
    except Exception as exc:
        # Cannot create probe dir — all checks are False
        for name in result_checks:
            failed_details.append(f"{name}:{exc.__class__.__name__}")
        return DurabilityProbe(ok=False, checks=result_checks, detail="; ".join(failed_details))

    try:
        result_checks["atomic_replace"] = _check_atomic_replace(probe_dir)
        result_checks["dir_fsync"] = _check_dir_fsync(probe_dir)
        result_checks["flock_exclusive"] = _check_flock_exclusive(probe_dir)

        ok = all(result_checks.values())
        detail = "" if ok else "; ".join(
            f"{k}:{type(v).__name__}" for k, v in result_checks.items() if not v
        )
        return DurabilityProbe(ok=ok, checks=result_checks, detail=detail)
    finally:
        # Best-effort cleanup: remove the probe subdirectory
        if probe_dir is not None:
            try:
                shutil.rmtree(probe_dir, ignore_errors=True)
            except Exception:
                pass
