"""Crash-recovery entry-point — §Module 3."""


class RecoveryResult:
    __slots__ = ("resume_phase", "discarded_tmp", "manifest_ok", "failed")

    def __init__(
        self,
        resume_phase=0,
        discarded_tmp=0,
        manifest_ok=True,
        failed=False,
    ):
        self.resume_phase = resume_phase
        self.discarded_tmp = discarded_tmp
        self.manifest_ok = manifest_ok
        self.failed = failed


def recover(store):
    """Return a RecoveryResult derived from ``store.crash_resume()``.

    If the persisted manifest reports *failed*, the session store is marked
    as failed via ``store.mark_failed()`` and the returned object carries
    ``failed=True`` (operator must start a new session).

    Never raises on an invalid/broken manifest (§IO.002 surface → failed, not
    exception).
    """
    result = store.crash_resume()

    rr = RecoveryResult(
        resume_phase=result.resume_phase,
        discarded_tmp=result.discarded_tmp,
        manifest_ok=result.manifest_ok,
        failed=result.failed,
    )

    if getattr(result, "failed", False):
        store.mark_failed()
        rr.failed = True

    return rr
