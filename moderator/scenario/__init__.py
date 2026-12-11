"""Re-export public API from moderator.scenario submodules."""

from .registry import (
    CORE_ROLES,
    EXTENDED_ROLES,
    ALL_REGISTRY,
    ROLE_DISPLAY,
    MAX_ROLES,
    DEFAULT_FULL_CORE,
    is_core,
    is_registered,
)
from .loader import ScenarioLoader
from .validation import ScenarioError, ScenarioNotFound, validate_scenario

__all__ = [
    "ScenarioLoader",
    "ScenarioError",
    "ScenarioNotFound",
    "validate_scenario",
    "CORE_ROLES",
    "EXTENDED_ROLES",
    "ALL_REGISTRY",
    "ROLE_DISPLAY",
    "MAX_ROLES",
    "DEFAULT_FULL_CORE",
    "is_core",
    "is_registered",
]
