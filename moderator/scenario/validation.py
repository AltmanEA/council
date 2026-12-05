"""Validation helpers for scenario data dictionaries."""

from .registry import ALL_REGISTRY, MAX_ROLES, ROLE_DISPLAY


class ScenarioError(Exception):
    """Base error for scenario-loading failures."""

    def __init__(self, message="", code="VAL.001"):
        super().__init__(message)
        self.code = code


class ScenarioNotFound(ScenarioError):
    """Raised when a scenario YAML file does not exist on disk."""

    def __init__(self, message="", code="VAL.003"):
        super().__init__(message, code)


def validate_scenario(data):
    """Validate a scenario data dict.

    Raises ``ScenarioError`` (with an appropriate code) on failure.
    Returns ``None`` on success.
    """

    # 0 – must be a dict
    if not isinstance(data, dict):
        raise ScenarioError("scenario data must be a dict")

    # 1 – scenario_id: present, str, non-empty
    sid = data.get("scenario_id")
    if not isinstance(sid, str) or not sid:
        raise ScenarioError("scenario_id must be a non-empty string")

    # 2 – roles: present, list, non-empty
    roles_raw = data.get("roles")
    if not isinstance(roles_raw, list) or len(roles_raw) == 0:
        raise ScenarioError("roles must be a non-empty list")

    # 3 – too many roles?  (before registration check)
    if len(roles_raw) > MAX_ROLES:
        raise ScenarioError("too many roles", code="VAL.006")

    # 4 – every role must resolve to the registry (by slug or by display name)
    all_valid_values = set(ALL_REGISTRY) | set(ROLE_DISPLAY.values())
    for role in roles_raw:
        if role not in all_valid_values:
            raise ScenarioError(f"unknown role: {role}", code="VAL.002")

    # 5 – no_consensus_budget: int, not bool, >= 0
    ncb = data.get("no_consensus_budget")
    if ncb is None or isinstance(ncb, bool) or not isinstance(ncb, int) or ncb < 0:
        raise ScenarioError("no_consensus_budget must be a non-negative integer")

    # 6 – optional keys that must be dicts if present
    for k in ("role_activation", "protocol", "safety"):
        if k in data and not isinstance(data[k], dict):
            raise ScenarioError(f"{k} must be a dict")

    # 7 – optional keys that must be strings if present
    for k in ("version", "name", "description"):
        if k in data and not isinstance(data[k], str):
            raise ScenarioError(f"{k} must be a string")

    # Unknown top-level keys are permitted — nothing to do here.
    return None
