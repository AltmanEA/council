"""CA-2 locked-core precheck predicate and override accounting."""


class PreCheckResult:
    """Immutable-ish result of a pre-check gate evaluation."""

    __slots__ = ("passed", "code", "events", "summary", "fallback_core")

    def __init__(
        self,
        passed=False,
        code=None,
        events=None,
        summary="",
        fallback_core=False,
    ):
        if events is None:
            events = []
        self.passed = passed
        self.code = code
        self.events = events
        self.summary = summary
        self.fallback_core = fallback_core


class OverrideState:
    """Track per-session override usage against a cap."""

    def __init__(self, max_overrides_per_session=1):
        self.max_overrides_per_session = max_overrides_per_session
        self.overrides = 0
        self.passes = 0
        self.last_override = None

    @property
    def override_count(self):
        return self.overrides

    def try_override(self, reason, operator_id):
        if self.overrides >= self.max_overrides_per_session:
            return False
        self.overrides += 1
        self.last_override = {
            "reason": reason,
            "operator_id": operator_id,
            "override_count": self.overrides,
        }
        return True

    def record_precheck_pass(self):
        self.passes += 1


def check_ca2_locked_core(core_locked, registry=None, cores=None):
    """Validate that the core roles are present in *core_locked*.

    Parameters
    ----------
    core_locked : list/tuple/set of slug strings, or None
    registry : frozenset of all registered role slugs (default ALL_REGISTRY)
    cores : tuple of required core slugs (default CORE_ROLES)

    Returns
    -------
    PreCheckResult
    """
    if registry is None:
        from ..scenario.registry import ALL_REGISTRY as _reg
        registry = _reg
    if cores is None:
        from ..scenario.registry import CORE_ROLES as _cores
        cores = _cores

    # (a) core_locked is None → fail PROT.GATE.001, fallback=True
    if core_locked is None:
        return PreCheckResult(
            passed=False,
            code="PROT.GATE.001",
            events=["precheck.failed"],
            summary=f"core locked is None; all core roles missing: {', '.join(sorted(cores))}",
            fallback_core=True,
        )

    # (б) type check BEFORE anything else — prevent str iteration etc.
    if not isinstance(core_locked, (list, tuple, set)):
        return PreCheckResult(
            passed=False,
            code="PROT.008",
            events=[],
            summary=f"core_locked must be a list/tuple/set, got {type(core_locked).__name__}",
            fallback_core=False,
        )

    locked_set = set(str(r) for r in core_locked)

    # Missing core roles
    actual_missing = set(cores) - locked_set
    has_unauthorized = bool(locked_set - set(registry))

    if actual_missing or has_unauthorized:
        parts = []
        if actual_missing:
            parts.append(f"missing cores: {', '.join(sorted(actual_missing))}")
        if has_unauthorized:
            unauthorized = locked_set - set(registry)
            parts.append(f"unauthorized roles: {', '.join(sorted(unauthorized))}")
        return PreCheckResult(
            passed=False,
            code="PROT.GATE.001",
            events=["precheck.failed"],
            summary="; ".join(parts),
            fallback_core=True,
        )

    # All good
    return PreCheckResult(
        passed=True,
        code=None,
        events=["precheck.passed"],
        summary=f"CA-2 role composition validated: {len(cores)}/{len(cores)} core roles present, 0 unauthorized roles detected",
        fallback_core=False,
    )
