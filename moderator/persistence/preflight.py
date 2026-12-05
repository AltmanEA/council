"""Filesystem pre-flight check — local vs remote detection."""

import os


__all__ = [
    "PreFlight",
    "PreflightError",
    "check_local_filesystem",
]

_LOCAL_FSTYPES = frozenset({"ext4", "xfs", "btrfs", "zfs"})

_REMOTE_FSTYPES = frozenset({"nfs", "nfs4", "cifs", "overlay"})
_CONDITIONAL_FSTYPES = frozenset({"v9fs", "9p", "virtiofs"})
_FUSE_PREFIX = "fuse."

# Platform errno values (Linux)
_EREMOTE_ERRNO = 75  # EREMOTE on Linux
_EXDEV_ERRNO = 18   # EXDEV on Linux


class PreFlight:
    """Result of ``check_local_filesystem``."""

    __slots__ = ("ok", "fstype", "remote_flag", "detail")

    def __init__(
        self,
        ok: bool,
        fstype: str | None = None,
        remote_flag: bool = False,
        detail: str = "",
    ):
        self.ok = ok
        self.fstype = fstype
        self.remote_flag = remote_flag
        self.detail = detail

    def __repr__(self) -> str:
        return (
            f"PreFlight(ok={self.ok}, fstype={self.fstype!r}, "
            f"remote_flag={self.remote_flag}, detail={self.detail!r})"
        )


class PreflightError(RuntimeError):
    """Raised when preflight fails (not a local filesystem)."""

    pass


def _parse_proc_mounts(proc_mounts_source: str) -> list[tuple[str, str, str]]:
    """Parse fake /proc/mounts content into [(mountpoint, fstype, device)]."""
    entries = []
    for line in proc_mounts_source.splitlines():
        parts = line.split()
        if len(parts) >= 3:
            entries.append((parts[1], parts[2], parts[0]))
    return entries


def _find_mount(
    path: str, mounts: list[tuple[str, str, str]]
) -> tuple[str | None, str]:
    """Longest-prefix match mount entry for *path*. Returns (fstype, device)."""
    matched_fstype = None
    matched_device = ""
    best_len = -1
    for mp, fstype, device in mounts:
        norm_mp = mp.rstrip("/")
        if norm_mp == "" or path.startswith(norm_mp + "/") or path == norm_mp:
            if len(norm_mp) > best_len:
                best_len = len(norm_mp)
                matched_fstype = fstype
                matched_device = device
    return matched_fstype, matched_device


def check_local_filesystem(
    path: str,
    proc_mounts_source: str | None = None,
    simulated_errno: int | None = None,
    durability_probe=None,
) -> PreFlight:
    """Check whether *path* is on an accepted local filesystem.

    Args:
        path: Path to the session root or any file within the session directory.
        proc_mounts_source: Optional override for /proc/mounts parsing (tests).
            When None (default) reads /proc/mounts from disk.
        simulated_errno: For tests — force a statvfs-like errno value.
        durability_probe: Optional for conditional fstypes (v9fs, 9p, virtiofs);
            when given, its value determines acceptance — True admits,
            False rejects, a callable is invoked with (path) and its .ok is read,
            None is rejected as unprobed. Local fstypes ignore this arg.

    Returns:
        PreFlight with ok=True only when fstype in {ext4, xfs, btrfs, zfs}
        and no remote flags are detected. Conditional fstypes may also pass
        when a passing durability probe is provided.
    """
    effective_errno = simulated_errno

    # Parse mounts (longest-prefix match against the path)
    if proc_mounts_source is not None:
        mounts = _parse_proc_mounts(proc_mounts_source)
    else:
        try:
            with open("/proc/mounts", "r") as fh:
                mounts = _parse_proc_mounts(fh.read())
        except OSError:
            mounts = []

    # Longest-prefix match
    matched_fstype, matched_device = _find_mount(path, mounts)

    # Determine remote flag based on fstype
    remote_flag = False
    if matched_fstype is not None:
        if matched_fstype in _REMOTE_FSTYPES:
            remote_flag = True
        elif matched_fstype.startswith(_FUSE_PREFIX):
            remote_flag = True

    # Check statvfs for EREMOTE/EXDEV (real or simulated)
    actual_errno = effective_errno
    if actual_errno is None:
        try:
            os.statvfs(path)
        except OSError as exc:
            actual_errno = exc.errno

    if actual_errno in (_EREMOTE_ERRNO, _EXDEV_ERRNO):
        remote_flag = True

    # Final decision
    if matched_fstype is None:
        # No mount found -- default to remote/suspicious
        return PreFlight(
            ok=False,
            fstype=None,
            remote_flag=True,
            detail="No matching mount entry found",
        )

    ok = matched_fstype in _LOCAL_FSTYPES and not remote_flag

    # Handle conditional fstypes when not yet decided by local whitelist
    _conditional_detail_hint = None  # carries specific rejection text if needed
    if not ok and matched_fstype in _CONDITIONAL_FSTYPES and not remote_flag:
        if durability_probe is True:
            ok = True
        elif durability_probe is False:
            ok = False
            _conditional_detail_hint = f"durability probe failed ({matched_fstype})"
        elif callable(durability_probe):
            try:
                result = durability_probe(path)
                ok = bool(getattr(result, "ok", False))
            except Exception:
                ok = False
        else:
            # durability_probe is None (or any truthy-but-not-callable
            # that isn't explicitly True — default to rejected unprobed)
            _conditional_detail_hint = (
                f"unprobed conditional fstype {matched_fstype}"
            )
            # ok stays False

    detail_parts = []
    if remote_flag:
        if actual_errno == _EREMOTE_ERRNO:
            detail_parts.append("EREMOTE")
        elif actual_errno == _EXDEV_ERRNO:
            detail_parts.append("EXDEV")
        elif matched_fstype in _REMOTE_FSTYPES:
            detail_parts.append(f"Remote fs type: {matched_fstype}")
        elif matched_fstype.startswith(_FUSE_PREFIX):
            detail_parts.append(f"FUSE remote fs type: {matched_fstype}")
        else:
            detail_parts.append(
                f"Not a local block-device device: {matched_device}"
            )

    # Only add generic "not in whitelist" for truly unknown fstypes
    if not ok and matched_fstype not in _LOCAL_FSTYPES \
       and matched_fstype not in _CONDITIONAL_FSTYPES:
        detail_parts.append(
            f"fstype {matched_fstype} not in whitelist {_LOCAL_FSTYPES}"
        )

    # Inject conditional-fstype-specific detail if we didn't already add via remote_flag path
    if _conditional_detail_hint and not remote_flag:
        detail_parts.append(_conditional_detail_hint)

    detail = "; ".join(detail_parts) if detail_parts else ""

    return PreFlight(
        ok=ok, fstype=matched_fstype, remote_flag=remote_flag, detail=detail
    )
